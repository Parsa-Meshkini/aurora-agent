import json
import logging
from datetime import UTC, datetime

from django.conf import settings
from django.core.cache import cache
from django.http import StreamingHttpResponse
from google import genai
from google.genai import types
from rest_framework import serializers, status
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from .persona import SYSTEM_INSTRUCTION

logger = logging.getLogger(__name__)

MAX_MESSAGE_CHARS = 2000
MAX_TURN_CHARS = 4000
MAX_HISTORY_TURNS = 12
MAX_HISTORY_CHARS = 12000
FALLBACK_REPLY = "Sorry, I don't have an answer for that one."

_client = None


def get_client():
    global _client
    if _client is None:
        _client = genai.Client(
            api_key=settings.GEMINI_API_KEY,
            http_options=types.HttpOptions(timeout=settings.GEMINI_TIMEOUT_SECONDS * 1000),
        )
    return _client


def consume_global_budget():
    """Count one Gemini call against the site-wide daily cap; False once it's spent.

    Done in the view (not as a DRF throttle) so requests already rejected by the
    per-IP throttles don't eat into everyone else's budget.
    """
    key = f"chat:global:{datetime.now(UTC).date().isoformat()}"
    cache.add(key, 0, timeout=26 * 3600)
    try:
        used = cache.incr(key)
    except ValueError:  # expired between add() and incr()
        cache.set(key, 1, timeout=26 * 3600)
        used = 1
    return used <= settings.CHAT_GLOBAL_DAILY_LIMIT


def trim_history(history):
    """Keep the most recent turns that fit the character budget."""
    kept, total = [], 0
    for turn in reversed(history[-MAX_HISTORY_TURNS:]):
        total += len(turn["content"])
        if total > MAX_HISTORY_CHARS:
            break
        kept.append(turn)
    return kept[::-1]


class BurstThrottle(AnonRateThrottle):
    scope = "chat_burst"


class DailyThrottle(AnonRateThrottle):
    scope = "chat_daily"


class TurnSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=["user", "assistant"])
    content = serializers.CharField(max_length=MAX_TURN_CHARS, trim_whitespace=True)


class AskSerializer(serializers.Serializer):
    message = serializers.CharField(max_length=MAX_MESSAGE_CHARS, trim_whitespace=True)
    history = TurnSerializer(many=True, required=False, default=list, max_length=50)


class ChatError(Exception):
    """A failure the visitor should see, as a JSON body or a stream event."""

    def __init__(self, error, detail, http_status):
        super().__init__(error)
        self.error = error
        self.detail = detail
        self.http_status = http_status

    def as_dict(self):
        return {"error": self.error, "detail": self.detail}

    def as_response(self):
        return Response(self.as_dict(), status=self.http_status)


def upstream_error(exc):
    """Map a failed Gemini call to what the visitor should see."""
    if getattr(exc, "code", None) == 429:
        logger.warning("Gemini quota exceeded")
        return ChatError(
            "busy",
            "Aurora is busy right now. Try again in a minute.",
            status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    logger.exception("Gemini request failed")
    return ChatError(
        "upstream_error",
        "Aurora couldn't reach its model. Try again.",
        status.HTTP_502_BAD_GATEWAY,
    )


def prepare_chat(request):
    """Validate the request and spend one unit of budget; returns Gemini contents.

    Raises ChatError when the request can't go to the model.
    """
    payload = AskSerializer(data=request.data)
    if not payload.is_valid():
        raise ChatError("invalid_request", payload.errors, status.HTTP_400_BAD_REQUEST)

    if not settings.GEMINI_API_KEY:
        logger.error("GEMINI_API_KEY is not configured")
        raise ChatError(
            "unavailable", "Aurora isn't configured yet.", status.HTTP_503_SERVICE_UNAVAILABLE
        )

    if not consume_global_budget():
        logger.warning("Global daily Gemini budget exhausted")
        raise ChatError(
            "busy",
            "Aurora has hit today's message limit. Please come back tomorrow.",
            status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    history = trim_history(payload.validated_data["history"])
    contents = [
        types.Content(
            role="model" if turn["role"] == "assistant" else "user",
            parts=[types.Part(text=turn["content"])],
        )
        for turn in history
    ]
    contents.append(
        types.Content(role="user", parts=[types.Part(text=payload.validated_data["message"])])
    )
    return contents


def generation_config():
    return types.GenerateContentConfig(
        system_instruction=SYSTEM_INSTRUCTION,
        temperature=0.7,
        max_output_tokens=800,
    )


@api_view(["GET"])
def health(request):
    return Response({"status": "ok", "model_configured": bool(settings.GEMINI_API_KEY)})


@api_view(["POST"])
@throttle_classes([BurstThrottle, DailyThrottle])
def ask(request):
    try:
        contents = prepare_chat(request)
    except ChatError as exc:
        return exc.as_response()

    try:
        response = get_client().models.generate_content(
            model=settings.GEMINI_MODEL, contents=contents, config=generation_config()
        )
        reply = (response.text or "").strip()
    except Exception as exc:
        return upstream_error(exc).as_response()

    return Response({"reply": reply or FALLBACK_REPLY})


def sse(event, data):
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


def stream_reply(contents):
    """Yield the reply as Server-Sent Events: delta*, then done or error."""
    produced = False
    try:
        chunks = get_client().models.generate_content_stream(
            model=settings.GEMINI_MODEL, contents=contents, config=generation_config()
        )
        for chunk in chunks:
            if chunk.text:
                produced = True
                yield sse("delta", {"text": chunk.text})
    except Exception as exc:
        yield sse("error", upstream_error(exc).as_dict())
        return

    if not produced:
        yield sse("delta", {"text": FALLBACK_REPLY})
    yield sse("done", {})


@api_view(["POST"])
@throttle_classes([BurstThrottle, DailyThrottle])
def ask_stream(request):
    """Same contract as ask(), but the reply arrives as an event stream.

    Problems found before the model is called come back as ordinary JSON with an
    HTTP error status; a failure mid-reply arrives as an `error` event.
    """
    try:
        contents = prepare_chat(request)
    except ChatError as exc:
        return exc.as_response()

    response = StreamingHttpResponse(stream_reply(contents), content_type="text/event-stream")
    # Tell nginx not to buffer, so tokens reach the browser as they arrive.
    response["X-Accel-Buffering"] = "no"
    return response

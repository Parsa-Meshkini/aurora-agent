import logging
from datetime import UTC, datetime

from django.conf import settings
from django.core.cache import cache
from google import genai
from google.genai import errors as genai_errors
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


@api_view(["GET"])
def health(request):
    return Response({"status": "ok", "model_configured": bool(settings.GEMINI_API_KEY)})


@api_view(["POST"])
@throttle_classes([BurstThrottle, DailyThrottle])
def ask(request):
    payload = AskSerializer(data=request.data)
    if not payload.is_valid():
        return Response(
            {"error": "invalid_request", "detail": payload.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if not settings.GEMINI_API_KEY:
        logger.error("GEMINI_API_KEY is not configured")
        return Response(
            {"error": "unavailable", "detail": "Aurora isn't configured yet."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    if not consume_global_budget():
        logger.warning("Global daily Gemini budget exhausted")
        return Response(
            {
                "error": "busy",
                "detail": "Aurora has hit today's message limit. Please come back tomorrow.",
            },
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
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

    try:
        response = get_client().models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                temperature=0.7,
                max_output_tokens=800,
            ),
        )
        reply = (response.text or "").strip()
    except genai_errors.APIError as exc:
        if exc.code == 429:
            logger.warning("Gemini quota exceeded")
            return Response(
                {
                    "error": "busy",
                    "detail": "Aurora is busy right now. Try again in a minute.",
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        logger.exception("Gemini API error")
        return Response(
            {"error": "upstream_error", "detail": "Aurora couldn't reach its model. Try again."},
            status=status.HTTP_502_BAD_GATEWAY,
        )
    except Exception:
        logger.exception("Gemini request failed")
        return Response(
            {"error": "upstream_error", "detail": "Aurora couldn't reach its model. Try again."},
            status=status.HTTP_502_BAD_GATEWAY,
        )

    if not reply:
        reply = "Sorry, I don't have an answer for that one."
    return Response({"reply": reply})

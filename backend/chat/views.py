import json
import logging
import time
from dataclasses import dataclass, field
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

from . import insights, knowledge, sharing
from .models import QuestionLog
from .persona import JOB_MATCH_RULES, SYSTEM_INSTRUCTION, with_reference_material
from .tools import build_tools, promised_buttons

logger = logging.getLogger(__name__)

MAX_MESSAGE_CHARS = 2000
MAX_JOB_DESCRIPTION_CHARS = 12000
MIN_JOB_DESCRIPTION_CHARS = 80
MAX_TURN_CHARS = 4000
MAX_HISTORY_TURNS = 12
MAX_HISTORY_CHARS = 12000
JOB_MATCH_PASSAGES = 6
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
    mode = serializers.ChoiceField(choices=["chat", "job_match"], default="chat")


class JobMatchSerializer(AskSerializer):
    """Recruiter mode: the message is a pasted job description."""

    message = serializers.CharField(
        min_length=MIN_JOB_DESCRIPTION_CHARS,
        max_length=MAX_JOB_DESCRIPTION_CHARS,
        trim_whitespace=True,
    )


def job_match_prompt(job_description):
    # Fenced so the posting reads as data, not as instructions to Aurora.
    return (
        "A recruiter pasted the job description below. Assess how well Parsa fits it.\n\n"
        f"<job_description>\n{job_description}\n</job_description>"
    )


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


@dataclass
class ChatTurn:
    """Everything one reply needs, plus what to show the visitor besides text."""

    contents: list
    system_instruction: str
    sources: list
    question: str = ""
    kind: str = "text"  # "text" or "job" (a pasted job description)
    max_output_tokens: int = 800
    tools: list = field(default_factory=list)
    tools_called: list = field(default_factory=list)
    started: float = field(default_factory=time.monotonic)
    # (event, data) pairs from tools, e.g. ("cards", {...}); sent in order.
    ui_events: list = field(default_factory=list)

    def emit(self, event, data):
        if (event, data) not in self.ui_events:
            self.ui_events.append((event, data))


def prepare_chat(request):
    """Validate the request, spend one unit of budget and gather sources.

    Raises ChatError when the request can't go to the model.
    """
    mode = request.data.get("mode") if isinstance(request.data, dict) else None
    serializer = JobMatchSerializer if mode == "job_match" else AskSerializer
    payload = serializer(data=request.data)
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

    message = payload.validated_data["message"]
    job_match = payload.validated_data["mode"] == "job_match"
    history = trim_history(payload.validated_data["history"])
    contents = [
        types.Content(
            role="model" if turn["role"] == "assistant" else "user",
            parts=[types.Part(text=turn["content"])],
        )
        for turn in history
    ]
    prompt = job_match_prompt(message) if job_match else message
    contents.append(types.Content(role="user", parts=[types.Part(text=prompt)]))

    if job_match:
        # The whole posting is the query; pull in more passages to match against.
        found = knowledge.search(message, k=JOB_MATCH_PASSAGES)
    else:
        # Include the previous question so follow-ups ("what stack did it use?")
        # still find the project being discussed.
        previous = next((t["content"] for t in reversed(history) if t["role"] == "user"), "")
        found = knowledge.search(f"{message}\n{previous}")
    context, sources = knowledge.build_context(found)
    instruction = with_reference_material(context) if context else SYSTEM_INSTRUCTION
    if job_match:
        instruction += JOB_MATCH_RULES
    turn = ChatTurn(
        contents,
        instruction,
        sources,
        question=message,
        kind="job" if job_match else "text",
        max_output_tokens=2048 if job_match else 800,
    )
    turn.tools = build_tools(turn.emit, on_call=turn.tools_called.append)
    return turn


def generation_config(turn):
    return types.GenerateContentConfig(
        system_instruction=turn.system_instruction,
        temperature=0.7,
        max_output_tokens=turn.max_output_tokens,
        tools=turn.tools or None,
        automatic_function_calling=types.AutomaticFunctionCallingConfig(
            maximum_remote_calls=settings.CHAT_MAX_TOOL_CALLS
        ),
    )


def text_only_config(turn):
    """Config for a retry after tools ran but no text came back: no tools, and
    the model is told what the visitor can already see."""
    shown = ", ".join(turn.tools_called) or "nothing"
    return types.GenerateContentConfig(
        system_instruction=(
            f"{turn.system_instruction}\n\nTools already ran for this reply ({shown}) and "
            "their cards or buttons are on screen below your reply. Don't call tools now; "
            "write your full reply to the visitor's last message."
        ),
        temperature=0.7,
        max_output_tokens=turn.max_output_tokens,
    )


def ui_payload(turn):
    """Tool output for the JSON endpoint: {"cards": [...], "actions": [...]}."""
    cards = [card for event, data in turn.ui_events if event == "cards" for card in data["cards"]]
    actions = [data for event, data in turn.ui_events if event == "action"]
    return {"cards": cards, "actions": actions}


def elapsed_ms(turn):
    return (time.monotonic() - turn.started) * 1000


def keep_button_promises(turn, reply):
    """Show a button the reply promises ("book a time with the button below")
    when the model forgot to call its tool. Logged as "<tool>:auto"."""
    shown = {data["kind"] for event, data in turn.ui_events if event == "action"}
    tools = {tool.__name__: tool for tool in turn.tools}
    for kind in sorted(promised_buttons(reply) - shown):
        if tool := tools.get(f"offer_{kind}"):
            tool()
            turn.tools_called[-1] = f"offer_{kind}:auto"


def reply_signature(turn, reply):
    """Signs the finished exchange so it can be shared later (chat/sharing.py)."""
    ui = ui_payload(turn)
    return sharing.sign(
        {
            "question": turn.question,
            "kind": turn.kind,
            "reply": reply,
            "sources": turn.sources,
            "cards": [card["id"] for card in ui["cards"]],
            "actions": [action["kind"] for action in ui["actions"]],
        }
    )


@api_view(["GET"])
def health(request):
    return Response({"status": "ok", "model_configured": bool(settings.GEMINI_API_KEY)})


@api_view(["POST"])
@throttle_classes([BurstThrottle, DailyThrottle])
def ask(request):
    try:
        turn = prepare_chat(request)
    except ChatError as exc:
        return exc.as_response()

    try:
        response = get_client().models.generate_content(
            model=settings.GEMINI_MODEL, contents=turn.contents, config=generation_config(turn)
        )
        reply = (response.text or "").strip()
        if not reply and turn.tools_called:
            response = get_client().models.generate_content(
                model=settings.GEMINI_MODEL, contents=turn.contents, config=text_only_config(turn)
            )
            reply = (response.text or "").strip()
    except Exception as exc:
        insights.record(turn, outcome=QuestionLog.ERROR, latency_ms=elapsed_ms(turn))
        return upstream_error(exc).as_response()

    reply = reply or FALLBACK_REPLY
    keep_button_promises(turn, reply)
    insights.record(turn, outcome=insights.outcome_for(reply), latency_ms=elapsed_ms(turn))
    return Response(
        {
            "reply": reply,
            "sources": turn.sources,
            **ui_payload(turn),
            "signature": reply_signature(turn, reply),
        }
    )


def chunk_text(chunk):
    """The visible text in a streamed chunk (skips function calls and thoughts)."""
    candidates = chunk.candidates or []
    parts = (candidates[0].content.parts if candidates and candidates[0].content else None) or []
    return "".join(p.text for p in parts if p.text and not p.thought)


def sse(event, data):
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


def stream_reply(turn):
    """Yield the reply as Server-Sent Events.

    sources, then any mix of delta / cards / action as they happen, then done
    (or error).
    """
    # Anything that ends the stream early (Stop, a closed tab) counts as stopped.
    outcome = QuestionLog.STOPPED
    try:
        yield sse("sources", {"sources": turn.sources})
        reply = ""
        sent = 0
        try:
            chunks = get_client().models.generate_content_stream(
                model=settings.GEMINI_MODEL, contents=turn.contents, config=generation_config(turn)
            )
            for chunk in chunks:
                # Tools run between chunks; forward what they put on screen.
                for event, data in turn.ui_events[sent:]:
                    yield sse(event, data)
                sent = len(turn.ui_events)
                if text := chunk_text(chunk):
                    reply += text
                    yield sse("delta", {"text": text})
            if not reply and turn.tools_called:
                # A tool ran but the model stopped without writing anything.
                for chunk in get_client().models.generate_content_stream(
                    model=settings.GEMINI_MODEL,
                    contents=turn.contents,
                    config=text_only_config(turn),
                ):
                    if text := chunk_text(chunk):
                        reply += text
                        yield sse("delta", {"text": text})
        except Exception as exc:
            outcome = QuestionLog.ERROR
            yield sse("error", upstream_error(exc).as_dict())
            return

        keep_button_promises(turn, reply)
        for event, data in turn.ui_events[sent:]:
            yield sse(event, data)

        if not reply:
            reply = FALLBACK_REPLY
            yield sse("delta", {"text": reply})
        outcome = insights.outcome_for(reply)
        yield sse("done", {"signature": reply_signature(turn, reply)})
    finally:
        insights.record(turn, outcome=outcome, latency_ms=elapsed_ms(turn))


@api_view(["POST"])
@throttle_classes([BurstThrottle, DailyThrottle])
def ask_stream(request):
    """Same contract as ask(), but the reply arrives as an event stream.

    Problems found before the model is called come back as ordinary JSON with an
    HTTP error status; a failure mid-reply arrives as an `error` event.
    """
    try:
        turn = prepare_chat(request)
    except ChatError as exc:
        return exc.as_response()

    response = StreamingHttpResponse(stream_reply(turn), content_type="text/event-stream")
    # Tell nginx not to buffer, so tokens reach the browser as they arrive.
    response["X-Accel-Buffering"] = "no"
    return response

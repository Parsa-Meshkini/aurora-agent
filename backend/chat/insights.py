"""Anonymous question log and the private /insights dashboard data.

Shows what visitors ask most and what Aurora couldn't answer, so the persona
and knowledge base can be filled in. Protected by INSIGHTS_TOKEN; without it
the endpoint doesn't exist.
"""

import logging
import re
from collections import Counter
from datetime import timedelta

from django.conf import settings
from django.db.models import Avg, Count
from django.db.models.functions import TruncDate
from django.http import Http404
from django.utils import timezone
from django.utils.crypto import constant_time_compare
from rest_framework import status
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from .models import QuestionLog

logger = logging.getLogger(__name__)

# Phrases Aurora uses when the profile and sources don't cover a question.
UNANSWERED = re.compile(
    r"\b(i\s+don'?t\s+(have|know)|i'?m\s+not\s+sure|(isn'?t|wasn'?t|not)\s+(covered|mentioned|"
    r"listed|included|available)|no\s+(information|details)\s+(on|about)|"
    r"(reach\s+out|contact)\s+(to\s+)?(him|parsa)\s+directly)",
    re.I,
)
TOP_QUESTIONS = 10
RECENT_UNANSWERED = 20
DAYS = 30


def outcome_for(reply):
    return QuestionLog.UNANSWERED if UNANSWERED.search(reply) else QuestionLog.ANSWERED


def record(turn, *, outcome, latency_ms):
    """Log one question. Never lets a logging problem break the reply."""
    if turn.kind == "job":
        first_line = next((ln for ln in turn.question.splitlines() if ln.strip()), "")
        question = f"[Job match] {first_line[:200]}"
    else:
        question = turn.question[:500]
    try:
        QuestionLog.objects.create(
            question=question,
            mode="job_match" if turn.kind == "job" else "chat",
            outcome=outcome,
            sources=len(turn.sources),
            tools=sorted(set(turn.tools_called)),
            latency_ms=min(int(latency_ms), 2**31 - 1),
        )
    except Exception:
        logger.exception("Couldn't record question")


def normalize(question):
    return re.sub(r"[^\w\s]", "", question.lower()).strip()


def best_phrasing(counts):
    """The most used wording; on a tie, the tidiest ("Who is Parsa?" over "who is parsa")."""
    return max(counts, key=lambda q: (counts[q], q[:1].isupper(), q.rstrip().endswith("?")))


class InsightsThrottle(AnonRateThrottle):
    scope = "insights"


@api_view(["GET"])
@throttle_classes([InsightsThrottle])
def insights(request):
    expected = settings.INSIGHTS_TOKEN
    if not expected:
        raise Http404
    supplied = request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
    if not constant_time_compare(supplied, expected):
        return Response({"error": "unauthorized"}, status=status.HTTP_401_UNAUTHORIZED)

    now = timezone.now()
    QuestionLog.objects.filter(
        created_at__lt=now - timedelta(days=settings.INSIGHTS_RETENTION_DAYS)
    ).delete()

    window = QuestionLog.objects.filter(created_at__gte=now - timedelta(days=DAYS))
    per_day = {
        row["day"]: row["count"]
        for row in window.annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(count=Count("id"))
    }
    today = now.date()
    daily = [
        {"date": (d := today - timedelta(days=i)).isoformat(), "count": per_day.get(d, 0)}
        for i in range(DAYS - 1, -1, -1)
    ]

    outcomes = Counter(dict(window.values_list("outcome").annotate(Count("id"))))
    total = sum(outcomes.values())

    # Group near-identical questions ("Who is Parsa?" / "who is parsa").
    groups, phrasings = Counter(), {}
    for question in window.filter(mode="chat").values_list("question", flat=True)[:5000]:
        key = normalize(question)
        if key:
            groups[key] += 1
            phrasings.setdefault(key, Counter())[question] += 1

    tools = Counter(tool for row in window.values_list("tools", flat=True) for tool in row)

    return Response(
        {
            "days": DAYS,
            "total": total,
            "last_7_days": sum(day["count"] for day in daily[-7:]),
            "answered_rate": round(outcomes[QuestionLog.ANSWERED] / total, 3) if total else None,
            "outcomes": dict(outcomes),
            "avg_latency_ms": round(
                window.filter(outcome=QuestionLog.ANSWERED).aggregate(v=Avg("latency_ms"))["v"] or 0
            ),
            "job_matches": window.filter(mode="job_match").count(),
            "daily": daily,
            "top_questions": [
                {"question": best_phrasing(phrasings[key]), "count": count}
                for key, count in groups.most_common(TOP_QUESTIONS)
            ],
            "unanswered": [
                {"question": q, "at": at.isoformat()}
                for q, at in window.filter(outcome=QuestionLog.UNANSWERED).values_list(
                    "question", "created_at"
                )[:RECENT_UNANSWERED]
            ],
            "tools": dict(tools.most_common()),
            "retention_days": settings.INSIGHTS_RETENTION_DAYS,
        }
    )

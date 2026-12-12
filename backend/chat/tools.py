"""Tools Gemini can call while it answers (automatic function calling).

Each tool either fetches facts for the model (GitHub activity) or puts
something in the chat for the visitor (project cards, booking and résumé
buttons). UI items are collected through `emit` and streamed to the browser
as their own events. Links only ever come from settings or projects.json, so
the model can't make Aurora show an arbitrary URL.
"""

import json
import logging
import re
import urllib.error
import urllib.request
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path

from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)

GITHUB_API = "https://api.github.com"
ACTIVITY_CACHE_SECONDS = 600
MAX_CARDS = 4
# Returned to the model after a tool puts something on screen. Without it Gemini
# sometimes treats the tool call as the whole answer and writes nothing.
SHOWN = "Shown to the visitor below your reply. Now write your full reply."

# Replies that tell the visitor a button is there ("use the booking button below").
PROMISES = {
    "booking": re.compile(
        r"\b(book\w*|schedul\w*|calendar)\b[^.\n]{0,60}\bbutton|\bbutton\b[^.\n]{0,60}\b(book|schedul|calendar)",
        re.I,
    ),
    "resume": re.compile(
        r"(r[ée]sum[ée]|\bcv\b)[^.\n]{0,60}\bbutton|\bbutton\b[^.\n]{0,60}(r[ée]sum[ée]|\bcv\b)",
        re.I,
    ),
}


def promised_buttons(reply):
    """Button kinds the reply mentions, e.g. {"booking"}."""
    return {kind for kind, pattern in PROMISES.items() if pattern.search(reply)}


@lru_cache(maxsize=1)
def load_projects():
    path = Path(settings.KNOWLEDGE_DIR) / "projects.json"
    if not path.exists():
        return {}
    projects = json.loads(path.read_text(encoding="utf-8"))
    return {p["id"]: p for p in projects}


def github_get(path):
    headers = {"Accept": "application/vnd.github+json"}
    if settings.GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {settings.GITHUB_TOKEN}"
    # Always https://api.github.com/..., never a model-supplied URL.
    request = urllib.request.Request(f"{GITHUB_API}{path}", headers=headers)  # noqa: S310
    with urllib.request.urlopen(request, timeout=8) as response:  # noqa: S310
        return json.loads(response.read().decode("utf-8"))


def days_ago(timestamp):
    then = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    days = (datetime.now(UTC) - then).days
    return "today" if days == 0 else "yesterday" if days == 1 else f"{days} days ago"


def github_activity():
    """Recently pushed public repos with their newest commits, cached for 10 minutes."""
    key = "tools:github-activity"
    if (cached := cache.get(key)) is not None:
        return cached
    user = settings.GITHUB_USERNAME
    repos = github_get(f"/users/{user}/repos?sort=pushed&per_page=6&type=owner")
    activity = []
    for repo in [r for r in repos if not r["fork"] and not r["private"]][:3]:
        commits = github_get(f"/repos/{user}/{repo['name']}/commits?per_page=5")
        activity.append(
            {
                "repo": repo["name"],
                "url": repo["html_url"],
                "description": repo.get("description") or "",
                "last_push": days_ago(repo["pushed_at"]),
                "recent_commits": [
                    {
                        "message": c["commit"]["message"].splitlines()[0][:120],
                        "when": days_ago(c["commit"]["author"]["date"]),
                    }
                    for c in commits
                ],
            }
        )
    result = {"as_of": datetime.now(UTC).strftime("%Y-%m-%d"), "repositories": activity}
    cache.set(key, result, ACTIVITY_CACHE_SECONDS)
    return result


def build_tools(emit, on_call=lambda name: None):
    """The callables to hand Gemini for one reply.

    `emit(event, data)` feeds the UI; `on_call(name)` records which tools ran.
    """
    projects = load_projects()

    def get_github_activity() -> dict:
        on_call("get_github_activity")
        try:
            return github_activity()
        except (urllib.error.URLError, TimeoutError, ValueError, KeyError):
            logger.warning("GitHub activity lookup failed", exc_info=True)
            return {"error": "GitHub can't be reached right now."}

    get_github_activity.__doc__ = (
        "Look up Parsa's latest public GitHub activity: his most recently updated "
        "repositories and their newest commit messages. Use it for questions like "
        "'what is he working on lately?' or 'is he active on GitHub?'."
    )

    def show_projects(project_ids: list[str]) -> dict:
        on_call("show_projects")
        cards = [projects[i] for i in dict.fromkeys(project_ids) if i in projects][:MAX_CARDS]
        if not cards:
            return {"error": "Unknown project ids.", "valid_ids": list(projects)}
        emit("cards", {"cards": cards})
        return {"shown": [c["name"] for c in cards], "next": SHOWN}

    show_projects.__doc__ = (
        "Show visual cards (summary, tech stack, links) for up to "
        f"{MAX_CARDS} of Parsa's projects in the chat. Use it when the visitor "
        "asks what he has built, wants to see his work, or asks about a specific "
        f"project. Valid project_ids: {', '.join(projects)}."
    )

    tools = [get_github_activity]
    if projects:
        tools.append(show_projects)

    booking_url, resume_url = settings.BOOKING_URL, settings.RESUME_URL
    if booking_url:

        def offer_booking() -> dict:
            """Show a button the visitor can use to book a call with Parsa. Use it
            when someone wants to talk to, meet, interview or hire him."""
            on_call("offer_booking")
            emit("action", {"kind": "booking", "label": "Book a call", "url": booking_url})
            return {"shown": "booking button", "next": SHOWN}

        tools.append(offer_booking)

    if resume_url:

        def offer_resume() -> dict:
            """Show a button to open or download Parsa's résumé. Use it when the
            visitor asks for his résumé or CV."""
            on_call("offer_resume")
            emit("action", {"kind": "resume", "label": "View résumé", "url": resume_url})
            return {"shown": "résumé button", "next": SHOWN}

        tools.append(offer_resume)

    return tools

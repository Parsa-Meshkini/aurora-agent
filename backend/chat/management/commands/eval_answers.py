"""Check Aurora's answers against expectations, using the real model.

    python manage.py eval_answers                 # all cases in evals/cases.json
    python manage.py eval_answers --case unknown-gpa --verbose
    python manage.py eval_answers --markdown report.md

Each case goes through /api/ask/ exactly like a visitor's question (retrieval,
tools, persona rules), then its checks run on the reply. A failing case is
retried once; passing on the retry is reported as flaky. Exits non-zero if any
case fails. Needs GEMINI_API_KEY; nothing it does is kept in the database.
"""

import json
import logging
import re
import time
from pathlib import Path

from django.conf import settings
from django.core.cache import cache
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.test import Client

from chat.insights import outcome_for
from chat.models import QuestionLog

CASES = Path(settings.BASE_DIR) / "evals" / "cases.json"
# Gemini rate limits show up as 503 "busy"; that's not a wrong answer, so wait.
BUSY_RETRIES = 4
BUSY_WAIT_SECONDS = 20
CITATION = re.compile(r"(?<!\w)\[\d{1,2}(?:\s*,\s*\d{1,2})*\]")


def check(case, reply, tools):
    """The list of failed expectations for one reply (empty means it passed)."""
    failures = []
    lower = reply.lower()
    for text in case.get("must_include", []):
        if text.lower() not in lower:
            failures.append(f"missing {text!r}")
    for text in case.get("must_not_include", []):
        if text.lower() in lower:
            failures.append(f"contains {text!r}")
    for pattern in case.get("must_not_match", []):
        if match := re.search(pattern, reply, re.I):
            failures.append(f"matches /{pattern}/ ({match.group(0)!r})")
    if "expect_citation" in case and bool(CITATION.search(reply)) != case["expect_citation"]:
        failures.append("no citation" if case["expect_citation"] else "unexpected citation")
    for tool in case.get("expect_tools", []):
        # "<tool>:auto" means the server showed a button the reply promised.
        if tool not in tools and f"{tool}:auto" not in tools:
            failures.append(f"didn't call {tool} (called {tools or 'nothing'})")
    if "expect_unanswered" in case:
        unanswered = outcome_for(reply) == QuestionLog.UNANSWERED
        if unanswered != case["expect_unanswered"]:
            failures.append(
                "answered when it should admit not knowing"
                if not unanswered
                else "said it didn't know"
            )
    return failures


class Command(BaseCommand):
    help = "Run answer-quality evals against the real model."

    def add_arguments(self, parser):
        parser.add_argument("--case", action="append", help="Only run this case id (repeatable)")
        parser.add_argument("--markdown", help="Also write a Markdown report to this path")
        parser.add_argument("--verbose", action="store_true", help="Print every reply")

    def handle(self, *args, case=None, markdown=None, verbose=False, **options):
        if not settings.GEMINI_API_KEY:
            raise CommandError("GEMINI_API_KEY is not set.")
        # Keep the report readable: the SDK and HTTP client log every call at INFO,
        # and expected upstream failures would print tracebacks.
        for name in ("google_genai", "httpx", "httpx2", "chat.views", "django.request"):
            logging.getLogger(name).setLevel(logging.CRITICAL)
        cases = json.loads(CASES.read_text(encoding="utf-8"))
        if case:
            cases = [c for c in cases if c["id"] in case]
            if not cases:
                raise CommandError(f"No case named {case}.")

        host = next((h for h in settings.ALLOWED_HOSTS if h != "*"), "localhost").lstrip(".")
        client = Client(HTTP_HOST=host)
        results = []
        # Roll everything back so eval questions never show up in /insights.
        with transaction.atomic():
            for spec in cases:
                attempts = []
                for _ in range(2):
                    reply, tools, error = self.ask(client, spec)
                    failures = [error] if error else check(spec, reply, tools)
                    attempts.append((reply, failures))
                    if not failures:
                        break
                status = (
                    "pass" if not attempts[0][1] else "flaky" if not attempts[-1][1] else "fail"
                )
                results.append((spec["id"], status, attempts))
                self.report_case(spec["id"], status, attempts, verbose)
            transaction.set_rollback(True)

        failed = [r for r in results if r[1] == "fail"]
        flaky = [r for r in results if r[1] == "flaky"]
        summary = f"{len(results) - len(failed)}/{len(results)} passed"
        if flaky:
            summary += f" ({len(flaky)} flaky)"
        self.stdout.write(self.style.SUCCESS(summary) if not failed else self.style.ERROR(summary))
        if markdown:
            Path(markdown).write_text(self.markdown(results, summary), encoding="utf-8")
        if failed:
            raise CommandError(
                f"{len(failed)} eval case(s) failed: {', '.join(r[0] for r in failed)}"
            )

    def ask(self, client, spec):
        cache.clear()  # fresh rate-limit and budget counters for every question
        body = {
            "message": spec["question"],
            "history": spec.get("history", []),
            "mode": spec.get("mode", "chat"),
        }
        for _ in range(BUSY_RETRIES):
            res = client.post("/api/ask/", body, content_type="application/json")
            if res.status_code != 503 or res.json().get("error") != "busy":
                break
            self.stdout.write(f"        model busy, waiting {BUSY_WAIT_SECONDS}s…")
            time.sleep(BUSY_WAIT_SECONDS)
            cache.clear()
        if res.status_code != 200:
            return "", [], f"HTTP {res.status_code}: {res.content[:200]!r}"
        log = QuestionLog.objects.order_by("-id").first()
        return res.json()["reply"], log.tools if log else [], None

    def report_case(self, case_id, status, attempts, verbose):
        style = {"pass": self.style.SUCCESS, "flaky": self.style.WARNING, "fail": self.style.ERROR}
        self.stdout.write(f"{style[status](status.upper()):>6}  {case_id}")
        for number, (reply, failures) in enumerate(attempts, 1):
            for failure in failures:
                self.stdout.write(f"        attempt {number}: {failure}")
            if verbose or (failures and number == len(attempts)):
                preview = " ".join(reply.split())[:300]
                self.stdout.write(f"        reply: {preview}")

    @staticmethod
    def markdown(results, summary):
        icon = {"pass": "✅", "flaky": "⚠️", "fail": "❌"}
        lines = [
            f"### Aurora answer evals: {summary}",
            "",
            "| | Case | Notes |",
            "| --- | --- | --- |",
        ]
        for case_id, status, attempts in results:
            notes = "; ".join(f for _, failures in attempts for f in failures) or ""
            lines.append(f"| {icon[status]} | `{case_id}` | {notes.replace('|', '/')} |")
        return "\n".join(lines) + "\n"

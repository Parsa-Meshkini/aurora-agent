import json
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from django.core.cache import cache
from django.test import TestCase, override_settings


@override_settings(GEMINI_API_KEY="test-key")
class AskTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client_mock = MagicMock()
        self.client_mock.models.generate_content.return_value = SimpleNamespace(text="Hi there!")
        patcher = patch("chat.views.get_client", return_value=self.client_mock)
        patcher.start()
        self.addCleanup(patcher.stop)

    def post(self, body):
        return self.client.post("/api/ask/", body, content_type="application/json")

    def test_returns_reply(self):
        res = self.post({"message": "Who is Parsa?"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["reply"], "Hi there!")

    def test_sends_history_and_preserves_case(self):
        self.post(
            {
                "message": "And his GitHub?",
                "history": [
                    {"role": "user", "content": "Who is Parsa?"},
                    {"role": "assistant", "content": "A CS student."},
                ],
            }
        )
        contents = self.client_mock.models.generate_content.call_args.kwargs["contents"]
        self.assertEqual([c.role for c in contents], ["user", "model", "user"])
        self.assertEqual(contents[-1].parts[0].text, "And his GitHub?")

    def test_rejects_empty_message(self):
        res = self.post({"message": "   "})
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()["error"], "invalid_request")

    def test_rejects_overlong_message(self):
        res = self.post({"message": "x" * 2001})
        self.assertEqual(res.status_code, 400)

    def test_upstream_failure_is_json_502(self):
        self.client_mock.models.generate_content.side_effect = RuntimeError("boom")
        res = self.post({"message": "hello"})
        self.assertEqual(res.status_code, 502)
        self.assertEqual(res.json()["error"], "upstream_error")

    @override_settings(GEMINI_API_KEY="")
    def test_missing_key_is_503(self):
        res = self.post({"message": "hello"})
        self.assertEqual(res.status_code, 503)

    def test_burst_rate_limit(self):
        for _ in range(10):
            self.assertEqual(self.post({"message": "hi"}).status_code, 200)
        self.assertEqual(self.post({"message": "hi"}).status_code, 429)

    def test_get_not_allowed(self):
        self.assertEqual(self.client.get("/api/ask/").status_code, 405)

    @override_settings(CHAT_GLOBAL_DAILY_LIMIT=2)
    def test_global_daily_budget(self):
        self.assertEqual(self.post({"message": "a"}).status_code, 200)
        self.assertEqual(self.post({"message": "b"}).status_code, 200)
        res = self.post({"message": "c"})
        self.assertEqual(res.status_code, 503)
        self.assertEqual(res.json()["error"], "busy")
        self.assertEqual(self.client_mock.models.generate_content.call_count, 2)

    def test_gemini_quota_error_is_busy(self):
        from google.genai import errors

        self.client_mock.models.generate_content.side_effect = errors.ClientError(
            429, {"error": {"message": "quota", "status": "RESOURCE_EXHAUSTED"}}
        )
        res = self.post({"message": "hello"})
        self.assertEqual(res.status_code, 503)
        self.assertEqual(res.json()["error"], "busy")

    def test_history_is_trimmed_to_budget(self):
        history = [{"role": "user", "content": "x" * 3900}] * 10
        self.post({"message": "latest", "history": history})
        contents = self.client_mock.models.generate_content.call_args.kwargs["contents"]
        sent_history_chars = sum(len(c.parts[0].text) for c in contents[:-1])
        self.assertLessEqual(sent_history_chars, 12000)
        self.assertEqual(contents[-1].parts[0].text, "latest")

    def test_rejects_oversized_body(self):
        res = self.client.post(
            "/api/ask/", '{"message": "' + "x" * 70000 + '"}', content_type="application/json"
        )
        self.assertIn(res.status_code, (400, 413))

    def test_security_headers(self):
        res = self.post({"message": "hi"})
        self.assertIn("frame-ancestors 'none'", res["Content-Security-Policy"])
        self.assertEqual(res["Cache-Control"], "no-store")
        self.assertEqual(res["X-Frame-Options"], "DENY")
        # Voice input needs the mic on our own origin, and nowhere else.
        self.assertIn("microphone=(self)", res["Permissions-Policy"])
        self.assertIn("camera=()", res["Permissions-Policy"])


def chunk(text):
    """A streamed Gemini chunk carrying `text` (None for a function-call chunk)."""
    parts = [SimpleNamespace(text=text, thought=None)] if text else []
    return SimpleNamespace(candidates=[SimpleNamespace(content=SimpleNamespace(parts=parts))])


@override_settings(GEMINI_API_KEY="test-key")
class AskStreamTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client_mock = MagicMock()
        self.client_mock.models.generate_content_stream.return_value = iter(
            [
                chunk("Hi "),
                chunk(None),
                chunk("there!"),
            ]
        )
        patcher = patch("chat.views.get_client", return_value=self.client_mock)
        patcher.start()
        self.addCleanup(patcher.stop)

    def post(self, body):
        return self.client.post("/api/ask/stream/", body, content_type="application/json")

    @staticmethod
    def events(res):
        body = b"".join(res.streaming_content).decode()
        events = []
        for block in body.strip().split("\n\n"):
            lines = dict(line.split(": ", 1) for line in block.splitlines())
            events.append((lines["event"], json.loads(lines["data"])))
        return events

    def test_streams_deltas_then_done(self):
        res = self.post({"message": "Who is Parsa?"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res["Content-Type"], "text/event-stream")
        self.assertEqual(res["X-Accel-Buffering"], "no")
        self.assertEqual(res["Cache-Control"], "no-store")
        events = self.events(res)
        self.assertEqual(events[0][0], "sources")
        self.assertEqual(
            events[1:],
            [("delta", {"text": "Hi "}), ("delta", {"text": "there!"}), ("done", {})],
        )

    def test_empty_model_output_falls_back(self):
        self.client_mock.models.generate_content_stream.return_value = iter([])
        events = self.events(self.post({"message": "hi"}))
        self.assertEqual(events[1][0], "delta")
        self.assertIn("don't have an answer", events[1][1]["text"])
        self.assertEqual(events[-1], ("done", {}))

    def test_midstream_failure_is_error_event(self):
        def broken():
            yield chunk("Par")
            raise RuntimeError("boom")

        self.client_mock.models.generate_content_stream.return_value = broken()
        events = self.events(self.post({"message": "hi"}))
        self.assertEqual(events[1], ("delta", {"text": "Par"}))
        self.assertEqual(events[-1][0], "error")
        self.assertEqual(events[-1][1]["error"], "upstream_error")

    def test_quota_error_is_busy_event(self):
        from google.genai import errors

        self.client_mock.models.generate_content_stream.side_effect = errors.ClientError(
            429, {"error": {"message": "quota", "status": "RESOURCE_EXHAUSTED"}}
        )
        events = self.events(self.post({"message": "hi"}))
        self.assertEqual([e for e, _ in events], ["sources", "error"])
        self.assertEqual(events[1][1]["error"], "busy")

    def test_validation_errors_are_plain_json(self):
        res = self.post({"message": ""})
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()["error"], "invalid_request")

    def test_shares_rate_limits(self):
        for _ in range(10):
            self.client_mock.models.generate_content_stream.return_value = iter([])
            self.assertEqual(self.post({"message": "hi"}).status_code, 200)
        self.assertEqual(self.post({"message": "hi"}).status_code, 429)

    @override_settings(CHAT_GLOBAL_DAILY_LIMIT=0)
    def test_global_budget_is_json_503(self):
        res = self.post({"message": "hi"})
        self.assertEqual(res.status_code, 503)
        self.assertEqual(res.json()["error"], "busy")
        self.client_mock.models.generate_content_stream.assert_not_called()


GITHUB_FIXTURES = {
    "/users/Parsa-Meshkini/repos?sort=pushed&per_page=6&type=owner": [
        {
            "name": "aurora-agent",
            "html_url": "https://github.com/Parsa-Meshkini/aurora-agent",
            "description": "AI assistant",
            "pushed_at": "2026-01-01T00:00:00Z",
            "fork": False,
            "private": False,
        },
        {
            "name": "someone-elses",
            "html_url": "https://github.com/x/y",
            "pushed_at": "2026-01-01T00:00:00Z",
            "fork": True,
            "private": False,
        },
    ],
    "/repos/Parsa-Meshkini/aurora-agent/commits?per_page=5": [
        {
            "commit": {
                "message": "feat: stream replies\n\nbody",
                "author": {"date": "2026-01-01T00:00:00Z"},
            }
        }
    ],
}


class ToolTests(TestCase):
    def setUp(self):
        from chat import tools

        self.tools = tools
        cache.clear()
        tools.load_projects.cache_clear()
        self.addCleanup(tools.load_projects.cache_clear)
        self.emitted = []

    def build(self, **overrides):
        with override_settings(**overrides):
            return {f.__name__: f for f in self.tools.build_tools(self.emit)}

    def emit(self, event, data):
        self.emitted.append((event, data))

    def test_buttons_only_exist_when_configured(self):
        names = set(self.build(BOOKING_URL="", RESUME_URL=""))
        self.assertEqual(names, {"get_github_activity", "show_projects"})
        names = set(self.build(BOOKING_URL="https://cal.example/p", RESUME_URL="https://x/r.pdf"))
        self.assertIn("offer_booking", names)
        self.assertIn("offer_resume", names)

    def test_booking_uses_the_configured_url_only(self):
        tools = self.build(BOOKING_URL="https://cal.example/p")
        tools["offer_booking"]()
        self.assertEqual(self.emitted[0][1]["url"], "https://cal.example/p")

    def test_show_projects_emits_known_cards_only(self):
        tools = self.build()
        result = tools["show_projects"](["jarvis", "not-a-project", "jarvis"])
        self.assertEqual(result, {"shown": ["Jarvis"]})
        event, data = self.emitted[0]
        self.assertEqual(event, "cards")
        self.assertEqual([c["id"] for c in data["cards"]], ["jarvis"])

    def test_show_projects_rejects_unknown_ids(self):
        result = self.build()["show_projects"](["nope"])
        self.assertIn("valid_ids", result)
        self.assertEqual(self.emitted, [])

    def test_project_ids_are_listed_for_the_model(self):
        self.assertIn("jarvis", self.build()["show_projects"].__doc__)

    def test_github_activity_is_summarized_and_cached(self):
        with patch("chat.tools.github_get", side_effect=GITHUB_FIXTURES.get) as get:
            tools = self.build()
            first = tools["get_github_activity"]()
            second = tools["get_github_activity"]()
        self.assertEqual(first, second)
        self.assertEqual(get.call_count, 2)  # repos + commits, then served from cache
        repo = first["repositories"][0]
        self.assertEqual(repo["repo"], "aurora-agent")
        self.assertEqual(repo["recent_commits"][0]["message"], "feat: stream replies")
        self.assertEqual(len(first["repositories"]), 1)  # forks are skipped

    def test_github_failure_is_reported_not_raised(self):
        import urllib.error

        with patch("chat.tools.github_get", side_effect=urllib.error.URLError("down")):
            result = self.build()["get_github_activity"]()
        self.assertIn("error", result)


@override_settings(GEMINI_API_KEY="test-key")
class ToolEventTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client_mock = MagicMock()
        patcher = patch("chat.views.get_client", return_value=self.client_mock)
        patcher.start()
        self.addCleanup(patcher.stop)

    def config(self, method):
        return getattr(self.client_mock.models, method).call_args.kwargs["config"]

    def test_tools_are_passed_with_a_call_budget(self):
        self.client_mock.models.generate_content.return_value = SimpleNamespace(text="ok")
        self.client.post("/api/ask/", {"message": "hi"}, content_type="application/json")
        config = self.config("generate_content")
        self.assertIn("show_projects", [t.__name__ for t in config.tools])
        self.assertEqual(config.automatic_function_calling.maximum_remote_calls, 3)

    def test_stream_forwards_cards_between_chunks(self):
        def fake_stream(model, contents, config):
            yield chunk(None)  # the model's function call
            show = next(t for t in config.tools if t.__name__ == "show_projects")
            show(["jarvis"])  # what automatic function calling would run
            yield chunk("Here it is.")

        self.client_mock.models.generate_content_stream.side_effect = fake_stream
        res = self.client.post(
            "/api/ask/stream/", {"message": "show jarvis"}, content_type="application/json"
        )
        names = [e for e, _ in AskStreamTests.events(res)]
        self.assertEqual(names, ["sources", "cards", "delta", "done"])

    def test_json_endpoint_returns_cards_and_actions(self):
        def fake_generate(model, contents, config):
            next(t for t in config.tools if t.__name__ == "show_projects")(["aurora"])
            return SimpleNamespace(text="See below.")

        self.client_mock.models.generate_content.side_effect = fake_generate
        res = self.client.post(
            "/api/ask/", {"message": "projects"}, content_type="application/json"
        )
        body = res.json()
        self.assertEqual([c["id"] for c in body["cards"]], ["aurora"])
        self.assertEqual(body["actions"], [])


JOB_DESCRIPTION = (
    "Backend intern. Requirements: Python, Django or FastAPI, PostgreSQL, Redis, Docker. "
    "Bonus: building AI agents."
)


@override_settings(GEMINI_API_KEY="test-key")
class JobMatchTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client_mock = MagicMock()
        self.client_mock.models.generate_content.return_value = SimpleNamespace(
            text="**Fit: Good**"
        )
        patcher = patch("chat.views.get_client", return_value=self.client_mock)
        patcher.start()
        self.addCleanup(patcher.stop)

    def post(self, body):
        return self.client.post("/api/ask/", body, content_type="application/json")

    def sent(self):
        kwargs = self.client_mock.models.generate_content.call_args.kwargs
        return kwargs["contents"][-1].parts[0].text, kwargs["config"]

    def test_job_description_is_fenced_as_data(self):
        res = self.post({"message": JOB_DESCRIPTION, "mode": "job_match"})
        self.assertEqual(res.status_code, 200)
        prompt, config = self.sent()
        self.assertIn(f"<job_description>\n{JOB_DESCRIPTION}\n</job_description>", prompt)
        self.assertIn("Job match mode", config.system_instruction)
        self.assertEqual(config.max_output_tokens, 2048)

    def test_allows_long_postings_but_not_huge_ones(self):
        long_posting = "Requirement: Python and Django. " * 200  # ~6,400 chars
        self.assertEqual(self.post({"message": long_posting, "mode": "job_match"}).status_code, 200)
        res = self.post({"message": "x" * 8001, "mode": "job_match"})
        self.assertEqual(res.status_code, 400)

    def test_rejects_postings_too_short_to_assess(self):
        res = self.post({"message": "Python dev", "mode": "job_match"})
        self.assertEqual(res.status_code, 400)
        self.client_mock.models.generate_content.assert_not_called()

    def test_chat_mode_is_unchanged(self):
        self.post({"message": "hi"})
        prompt, config = self.sent()
        self.assertEqual(prompt, "hi")
        self.assertNotIn("Job match mode", config.system_instruction)
        self.assertEqual(config.max_output_tokens, 800)
        # Chat messages keep the 2,000-character limit.
        self.assertEqual(self.post({"message": "x" * 2001}).status_code, 400)

    def test_unknown_mode_is_rejected(self):
        self.assertEqual(self.post({"message": "hi", "mode": "admin"}).status_code, 400)


KNOWLEDGE_FIXTURES = {
    "jarvis.md": """---
title: Jarvis
url: https://github.com/example/jarvis
---
# Jarvis
An AI agent that phones businesses and books appointments.

## Voice System
Calls go out through Twilio with an ElevenLabs voice.

## License
MIT, Twilio Twilio Twilio.
""",
    "weather.md": """---
title: WeatherPulse
url: https://github.com/example/weatherpulse
---
# WeatherPulse
Weather dashboard with saved locations and AQI alerts.

## Tech Stack
React, Django and Redis caching.
""",
    "README.md": "Twilio notes for maintainers; never indexed.",
}


class KnowledgeTests(TestCase):
    def setUp(self):
        from chat import knowledge

        self.knowledge = knowledge
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for name, body in KNOWLEDGE_FIXTURES.items():
            (Path(tmp.name) / name).write_text(body)
        override = override_settings(KNOWLEDGE_DIR=tmp.name)
        override.enable()
        self.addCleanup(override.disable)
        knowledge.get_index.cache_clear()
        self.addCleanup(knowledge.get_index.cache_clear)

    def test_finds_the_relevant_section(self):
        results = self.knowledge.search("How does the voice calling work?")
        self.assertEqual((results[0].title, results[0].heading), ("Jarvis", "Voice System"))

    def test_skips_license_sections_and_readme(self):
        sections = self.knowledge.get_index().sections
        self.assertNotIn("License", [s.heading for s in sections])
        self.assertEqual({s.doc_id for s in sections}, {"jarvis", "weather"})

    def test_small_talk_retrieves_nothing(self):
        self.assertEqual(self.knowledge.search("hi, who is Parsa?"), [])

    def test_context_numbers_each_document_once(self):
        context, sources = self.knowledge.build_context(
            self.knowledge.search("Jarvis Twilio voice and WeatherPulse Redis")
        )
        self.assertEqual([s["title"] for s in sources], ["Jarvis", "WeatherPulse"])
        self.assertEqual([s["id"] for s in sources], [1, 2])
        self.assertIn("[1] Jarvis > ", context)
        self.assertIn("[2] WeatherPulse > ", context)

    @override_settings(GEMINI_API_KEY="test-key")
    def test_sources_reach_the_model_and_the_client(self):
        cache.clear()
        client = MagicMock()
        client.models.generate_content.return_value = SimpleNamespace(text="Via Twilio [1].")
        with patch("chat.views.get_client", return_value=client):
            res = self.client.post(
                "/api/ask/",
                {
                    "message": "What does it use for calls?",
                    # The follow-up only makes sense with the previous question.
                    "history": [
                        {"role": "user", "content": "Tell me about Jarvis"},
                        {"role": "assistant", "content": "It's an AI agent."},
                    ],
                },
                content_type="application/json",
            )
        self.assertEqual(res.json()["sources"][0]["title"], "Jarvis")
        config = client.models.generate_content.call_args.kwargs["config"]
        self.assertIn("Calls go out through Twilio", config.system_instruction)
        self.assertIn("Reference material:", config.system_instruction)

    @override_settings(GEMINI_API_KEY="test-key")
    def test_no_reference_block_without_matches(self):
        cache.clear()
        client = MagicMock()
        client.models.generate_content.return_value = SimpleNamespace(text="Hello!")
        with patch("chat.views.get_client", return_value=client):
            res = self.client.post("/api/ask/", {"message": "hi"}, content_type="application/json")
        self.assertEqual(res.json()["sources"], [])
        config = client.models.generate_content.call_args.kwargs["config"]
        self.assertNotIn("Reference material", config.system_instruction)


class PersonaTests(TestCase):
    def test_uses_current_email(self):
        from chat.persona import SYSTEM_INSTRUCTION

        self.assertIn("parsa@parsameshkini.com", SYSTEM_INSTRUCTION)
        self.assertNotIn("gmail", SYSTEM_INSTRUCTION)


class HealthTests(TestCase):
    def test_health(self):
        res = self.client.get("/api/health/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "ok")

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


@override_settings(GEMINI_API_KEY="test-key")
class AskStreamTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client_mock = MagicMock()
        self.client_mock.models.generate_content_stream.return_value = iter(
            [
                SimpleNamespace(text="Hi "),
                SimpleNamespace(text=None),
                SimpleNamespace(text="there!"),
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
            yield SimpleNamespace(text="Par")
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

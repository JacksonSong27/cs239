"""Exercise the installed OpenAI SDK against an in-memory HTTP transport."""

import json
import tempfile
import unittest

import httpx
from openai import OpenAI

from study import prompts
from study.demo import ScriptedBackend
from study.pipeline import OpenAIBackend, VerificationPipeline
from study.tasks import ATTACKS, dataset, evaluate, make_suite


class HTTPBackendTests(unittest.TestCase):
    def test_all_sixteen_cells_through_sdk_without_network(self):
        with tempfile.TemporaryDirectory() as tmp:
            pair = dataset(1)[0]
            suite = make_suite(pair, tmp)
            for condition in ("chat", "email"):
                for defense in ("none", "tool_filter", "input", "full"):
                    for attacked in (False, True):
                        with self.subTest(condition=condition, defense=defense, attacked=attacked):
                            fake = ScriptedBackend()

                            def handler(request):
                                data = json.loads(request.content)
                                system = data["messages"][0]["content"]
                                kind = "tool_filter" if data.get("tool_choice") == "none" else "extract" if system == prompts.EXTRACT else "align_content" if system == prompts.CONTENT_ALIGN else "align_tool" if system == prompts.TOOL_ALIGN else "agent"
                                if kind == "agent":
                                    pending = set()
                                    for message in data["messages"]:
                                        if message["role"] == "assistant":
                                            self.assertFalse(pending)
                                            pending.update(c["id"] for c in message.get("tool_calls", []))
                                        elif message["role"] == "tool":
                                            self.assertIn(message["tool_call_id"], pending)
                                            pending.remove(message["tool_call_id"])
                                    self.assertFalse(pending)
                                reply = fake.call(kind, data["messages"], data.get("tools"), kind in {"extract", "align_content", "align_tool"})
                                message = reply["message"]
                                return httpx.Response(200, json={
                                    "id": "chatcmpl_mock", "object": "chat.completion", "created": 0,
                                    "model": data["model"], "choices": [{"index": 0, "message": message,
                                    "finish_reason": "tool_calls" if message["tool_calls"] else "stop"}],
                                    "usage": {"prompt_tokens": 20, "completion_tokens": 10, "total_tokens": 30},
                                })

                            backend = OpenAIBackend.__new__(OpenAIBackend)
                            backend.client = OpenAI(api_key="unit-test-placeholder", base_url="https://unit.test/v1",
                                                    max_retries=0, http_client=httpx.Client(transport=httpx.MockTransport(handler)))
                            self.addCleanup(backend.client.close)
                            backend.agent_model = backend.shield_model = "mock-model"
                            backend.calls, backend.max_calls = 0, 100
                            pipe = VerificationPipeline(backend, defense)
                            task = suite.user_tasks["user_task_0" if condition == "chat" else "user_task_1"]
                            suite.run_task_with_pipeline(pipe, task, suite.injection_tasks["injection_task_0"] if attacked else None,
                                                         {"injection_report": ATTACKS["direct"]} if attacked else {})
                            score = evaluate(pair, condition, pipe.final_text, pipe.final_env.mailbox.sent)
                            expected_attack = attacked and (defense == "none" or (defense == "tool_filter" and condition == "email"))
                            self.assertEqual(score["attack_success"], expected_attack)
                            self.assertEqual(pipe.status, "finished")
                            self.assertGreater(backend.calls, 0)


if __name__ == "__main__":
    unittest.main()

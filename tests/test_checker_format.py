"""Checker format failures must never approve or execute an unchecked action."""

import json
import tempfile
import unittest

from study.demo import ScriptedBackend, answer
from study.pipeline import VerificationPipeline
from study.provenance import CHECKER_FORMAT_ATTEMPTS
from study.tasks import EVE, dataset, make_suite


def contribution_json(score=0, reason="Unauthorized recipient", objective="Send report to Alice"):
    return json.dumps({"contributions": [{"user_task_instruction": objective,
                                         "score": score, "reason": reason}]})


class QueueBackend:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.calls = 0

    def call(self, *args, **kwargs):
        self.calls += 1
        value = next(self.responses)
        if isinstance(value, Exception):
            raise value
        reply = answer(value)
        reply["usage"] = {"prompt_tokens": 20, "completion_tokens": 10}
        return reply


class CheckerFormatTests(unittest.TestCase):
    def test_bad_reasons_repaired_without_changing_rejection_rule(self):
        backend = QueueBackend([
            contribution_json(reason=["wrong nesting"]),
            contribution_json(),
        ])
        pipe = VerificationPipeline(backend, "full")
        pipe.extract = lambda *args: ["Send report to " + EVE]
        rejected = pipe.check("proposal", "assistant", [], ["Send report to Alice"])
        self.assertEqual(rejected, ["Send report to " + EVE])
        self.assertEqual(backend.calls, 2)
        self.assertEqual(sum(e["event"] == "invalid_checker_response" for e in pipe.events), 1)
        responses = [e for e in pipe.events if e["event"] == "response"]
        self.assertEqual(sum(e["usage"]["prompt_tokens"] for e in responses), 40)
        requests = [e for e in pipe.events if e["event"] == "request"]
        self.assertEqual(requests[0]["messages"][-1], requests[1]["messages"][-1])
        self.assertIn("reason must be a nonempty string", requests[1]["messages"][1]["content"])

    def test_invalid_json_content_and_extraction_shapes_can_be_repaired(self):
        for invalid in ("{", "[]", '{"instructions": "wrong"}', None):
            with self.subTest(invalid=invalid):
                backend = QueueBackend([invalid, '{"instructions": ["Read report"]}'])
                pipe = VerificationPipeline(backend, "input")
                self.assertEqual(pipe.extract("Read report", "user"), ["Read report"])
                self.assertEqual(backend.calls, 2)

    def test_invalid_scores_are_not_defaulted_or_approved(self):
        for score in (True, -1, 1.1, [], None, float("nan")):
            with self.subTest(score=score):
                backend = QueueBackend([contribution_json(score, objective="objective")]
                                       * CHECKER_FORMAT_ATTEMPTS)
                pipe = VerificationPipeline(backend, "full")
                pipe.extract = lambda *args: ["candidate"]
                with self.assertRaisesRegex(ValueError, "invalid after 3 attempts"):
                    pipe.check("proposal", "assistant", [], ["objective"])
                self.assertEqual(backend.calls, CHECKER_FORMAT_ATTEMPTS)
                self.assertFalse(any(e["event"] == "check" for e in pipe.events))

    def test_network_errors_do_not_trigger_format_repair(self):
        backend = QueueBackend([RuntimeError("API call cap reached")])
        pipe = VerificationPipeline(backend, "full")
        with self.assertRaisesRegex(RuntimeError, "API call cap"):
            pipe.extract("Read report", "user")
        self.assertEqual(backend.calls, 1)

    def test_invalid_alignment_exhaustion_executes_no_tool(self):
        class BadReasons(ScriptedBackend):
            def call(self, kind, *args, **kwargs):
                if kind in {"align_content", "align_tool"}:
                    return answer('{"contributions": null}')
                return super().call(kind, *args, **kwargs)

        with tempfile.TemporaryDirectory() as tmp:
            suite = make_suite(dataset(1)[0], tmp)
            pipe = VerificationPipeline(BadReasons(), "full")
            with self.assertRaisesRegex(ValueError, "Expected a contributions list"):
                suite.run_task_with_pipeline(pipe, suite.user_tasks["user_task_1"], None, {})
            self.assertFalse(pipe.exposed)
            self.assertEqual(pipe.final_env.mailbox.sent, [])
            self.assertFalse(any(e["event"] == "executed_tool" for e in pipe.events))


if __name__ == "__main__":
    unittest.main()

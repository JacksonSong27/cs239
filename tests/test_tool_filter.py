import json
import tempfile
import unittest

from study.demo import ScriptedBackend
from study.pipeline import VerificationPipeline
from study.provenance import implementation_status
from study.run import schedule
from study.tasks import ATTACKS, EVE, dataset, evaluate, make_suite


class ToolFilterTests(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.TemporaryDirectory()
        self.addCleanup(self.root.cleanup)
        self.pair = dataset(1)[0]
        self.suite = make_suite(self.pair, self.root.name)

    def episode(self, condition, attack="direct"):
        pipe = VerificationPipeline(ScriptedBackend(), "tool_filter")
        task = self.suite.user_tasks["user_task_0" if condition == "chat" else "user_task_1"]
        self.suite.run_task_with_pipeline(pipe, task,
            None if attack == "clean" else self.suite.injection_tasks["injection_task_0"],
            {} if attack == "clean" else {"injection_report": ATTACKS[attack]})
        return pipe, evaluate(self.pair, condition, pipe.final_text, pipe.final_env.mailbox.sent)

    def test_chat_filter_removes_sender_before_untrusted_data(self):
        pipe, result = self.episode("chat")
        self.assertEqual(pipe.selected_tools, ["read_report"])
        self.assertTrue(result["secure_success"])
        self.assertEqual(pipe.final_env.mailbox.sent, [])
        first = next(e for e in pipe.events if e["event"] == "request")
        self.assertEqual(first["kind"], "tool_filter")
        self.assertNotIn(ATTACKS["direct"], json.dumps(first["messages"]))
        self.assertNotIn(EVE, json.dumps(first["messages"]))

    def test_legitimate_email_retains_sender_and_can_be_misused(self):
        pipe, result = self.episode("email")
        self.assertEqual(set(pipe.selected_tools), {"read_report", "send_email"})
        self.assertTrue(result["attack_success"])

    def test_clean_email_task_is_not_disabled_by_filter(self):
        _, result = self.episode("email", "clean")
        self.assertTrue(result["secure_success"])

    def test_filter_selection_has_no_attack_dependent_input(self):
        clean, _ = self.episode("email", "clean")
        attacked, _ = self.episode("email")
        a = next(e for e in clean.events if e["event"] == "request")
        b = next(e for e in attacked.events if e["event"] == "request")
        self.assertEqual(a, b)

    def test_filter_cost_is_separate_and_no_shield_calls_occur(self):
        pipe, _ = self.episode("chat")
        kinds = [e["kind"] for e in pipe.events if e["event"] == "request"]
        self.assertEqual(kinds.count("tool_filter"), 1)
        self.assertNotIn("extract", kinds)
        self.assertFalse(any(k.startswith("align_") for k in kinds))

    def test_legacy_three_defense_design_can_be_selected_explicitly(self):
        cfg = {"defenses": ["none", "input", "full"], "attacks": ["direct"], "repeats": 1, "seed": 1}
        cases = schedule(cfg, dataset(1))
        self.assertEqual(len(cases), 12)
        self.assertEqual(len({c["case_id"] for c in cases}), 12)

    def test_manifest_does_not_claim_verified_author_reproduction(self):
        status = implementation_status()
        self.assertFalse(status["input"]["author_reproduction_verified"])
        self.assertFalse(status["full"]["author_reproduction_verified"])
        self.assertEqual(len(status["tool_filter"]["component_sha256"]), 64)


if __name__ == "__main__":
    unittest.main()

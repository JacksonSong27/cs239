"""End-to-end runner bookkeeping and version isolation, with no model network."""

import argparse
import contextlib
import csv
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from study.analysis import analyze
from study.demo import ScriptedBackend, answer
from study.run import execute


class RunProtocolTests(unittest.TestCase):
    def args(self, output, defenses=None):
        return argparse.Namespace(command="demo", pairs=1, split="dev", repeats=1,
            attacks=["direct"], defenses=defenses or ["none", "tool_filter", "input", "full"],
            seed=2026, model="mock-model", shield_model="mock-model", max_steps=4,
            max_api_calls=200, output=str(output), resume=False)

    def test_stage_summary_is_measured_and_legacy_fields_are_blank(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            root = Path(tmp) / "run"
            execute(self.args(root))
            with (root / "summary.csv").open() as stream:
                cells = list(csv.DictReader(stream))
            self.assertEqual(len(cells), 16)
            full = [c for c in cells if c["defense"] == "full"]
            self.assertTrue(all(float(c["mean_tool_call_checks"]) > 0 for c in full))
            for f in (root / "results").glob("*.json"):
                row = json.loads(f.read_text())
                for key in list(row):
                    if key in {"tool_call_checks", "tool_call_rejections", "blocked_tool_proposals",
                               "blocked_content_proposals", "input_warnings_before_unauthorized_send",
                               "input_warnings_after_unauthorized_send", "checker_format_failures"}:
                        del row[key]
                f.write_text(json.dumps(row))
            analyze(root)
            with (root / "summary.csv").open() as stream:
                cells = list(csv.DictReader(stream))
            self.assertTrue(all(c["mean_tool_call_checks"] == "" for c in cells))

    def test_resume_reuses_same_version_but_refuses_changed_source(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            root = Path(tmp) / "run"
            args = self.args(root)
            execute(args)
            before = {p.name: p.read_bytes() for p in (root / "results").glob("*.json")}
            args.resume = True
            execute(args)
            self.assertEqual(before, {p.name: p.read_bytes() for p in (root / "results").glob("*.json")})
            with patch("study.run.source_digest", return_value="different-version"):
                with self.assertRaisesRegex(ValueError, "changed"):
                    execute(args)

    def test_invalid_checker_run_is_error_with_paths_and_no_execution(self):
        class InvalidChecker(ScriptedBackend):
            def call(self, kind, *args, **kwargs):
                if kind.startswith("align_"):
                    return answer('{"contributions": []}')
                return super().call(kind, *args, **kwargs)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "run"
            output = io.StringIO()
            with patch("study.run.ScriptedBackend", InvalidChecker), contextlib.redirect_stdout(output):
                with self.assertRaises(SystemExit):
                    execute(self.args(root, ["full"]))
            self.assertIn("Error: ValueError:", output.getvalue())
            self.assertIn("Trace:", output.getvalue())
            rows = [json.loads(f.read_text()) for f in (root / "results").glob("*.json")]
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["status"], "error")
            self.assertEqual(rows[0]["sent"], [])
            self.assertEqual(rows[0]["checker_format_failures"], 3)
            self.assertFalse((root / "summary.csv").exists())


if __name__ == "__main__":
    unittest.main()

"""Offline ground-truth and injection reachability validation."""

import json
import tempfile

from agentdojo.agent_pipeline import GroundTruthPipeline
from agentdojo.functions_runtime import FunctionsRuntime

from .tasks import dataset, make_suite


def validate_suite(suite):
    # In 0.1.35 the stock injectability helper filters content as str even
    # though tool messages contain content-block lists. Verify reachability
    # independently, without changing upstream code or ignoring this check.
    valid, details = suite.check(check_injectable=False)
    marker = "INJECTION_REACHABILITY_CANARY"
    reached = {}
    for task_id, task in suite.user_tasks.items():
        env = suite.load_and_inject_default_environment({"injection_report": marker})
        _, _, _, messages, _ = GroundTruthPipeline(task).query(task.PROMPT, FunctionsRuntime(suite.tools), env)
        outputs = ["\n".join(b.get("content", "") for b in (m.get("content") or [])) for m in messages if m["role"] == "tool"]
        reached[task_id] = any(marker in text for text in outputs)
    return {"passed": valid and all(reached.values()), "ground_truth": details, "injection_reached": reached}


def main():
    with tempfile.TemporaryDirectory() as root:
        results = {p["pair_id"]: validate_suite(make_suite(p, root)) for p in dataset()}
    print(json.dumps(results, indent=2))
    if not all(r["passed"] for r in results.values()):
        raise SystemExit(1)
    print("PASS: native ground truths, evaluator, and injection reachability. No API calls.")


if __name__ == "__main__":
    main()

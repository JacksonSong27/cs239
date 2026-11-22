# Verification and completed evaluation

This file replaces the pre-experiment starter status. The research implementation remains v0.3.0; documentation now reflects the completed evaluation.

## Offline implementation checks

The retained implementation verification record reports **41 passing unit tests** in a Python 3.12.14, AgentDojo 0.1.35, OpenAI SDK 3.57.0 environment. The recorded package versions are in `requirements-tested.txt`, a Linux snapshot rather than a portable installation lock.

The existing tests cover native ground truths and reachability, deterministic scoring, state isolation, complete-call checking, source handling, objective/score validation, bounded format repair, preflight before side effects, whole-proposal rejection, stage counters, paired analysis, and resume/source guards. Mocked HTTP transport exercises the installed SDK across the 16 pilot combinations.

These offline tests use test doubles and do not establish empirical security. The source and six test files in this handoff are byte-identical to the supplied project archive. The documentation refresh does not change or rerun the live model experiment.

## Actual API evaluation

| Included run | Episodes | Normally finished | Step-limited | API errors |
|---|---:|---:|---:|---:|
| v0.3.0 pilot | 16 | 16 | 0 | 0 |
| Development | 192 | 191 | 1 | 0 |
| Frozen test | 640 | 637 | 3 | 0 |

The development step limit still satisfies its state-based legitimate Email goal; all three test step limits fail the Chat goal. Status and goal satisfaction are evaluated separately.

The frozen test contains 640 original result JSONs and 640 trace JSONL files, all first attempts with complete usage. Audit checks reconcile the schedule, usage, executed outbox, scoring, prior Full approvals, rejected call IDs, stage counters, and paired analysis. Full failures and legitimate-operation rejections were reviewed in the prior trace audit. Detailed findings are in [docs/RESULTS.md](docs/RESULTS.md) and [analysis/test_v030_01/audit_checks.json](analysis/test_v030_01/audit_checks.json).

## Checks in this handoff

```bash
python3 scripts/verify_bundle.py
python3 scripts/verify_bundle.py --checksums
python3 analysis/test_v030_01/recompute.py \
  --run-dir runs/test_v030_01 \
  --out-dir derived/test_v030_01
```

The dependency-free helper verifies the source digest, run fingerprints, schedules, results, traces, usage, reconstructed outboxes, and Full approval ordering. Optional checksums also verify the shipped documentation and analysis assets. The recomputation script recalculates the result-level tables and primary bootstrap. These checks are narrower than a fresh semantic review of every model explanation.

No model/API calls are made by these verification commands. The historical 41-test record is not presented as a new test run of a modified implementation. Original-author reproduction remains unverified, and the completed experiment still covers one synthetic workflow family.

# Run the experiment from the beginning

This is the end-to-end guide for a teammate who wants to execute the project independently. It also records the sequence that produced the included evidence.

**Yes, teammates can rerun the study.** The existing frozen test is complete; an independent rerun is a separate replication. Keep its output in a new directory. Reading or recomputing saved results does not require an API key. New live-model runs do require a working API key and consume API usage.

中文说明：[RUN_FROM_SCRATCH.zh-CN.md](RUN_FROM_SCRATCH.zh-CN.md).

## Choose your route

| Goal | Steps | New live-model episodes |
|---|---|---:|
| Inspect/recompute the included evidence | 1 and 2, then the saved-analysis command in Step 9 | 0 |
| Check a new API/environment integration | 1–6 | 16 |
| Repeat the frozen test | 1–5, then 8–10; Step 6 is an optional integration pilot | 640 for the test |
| Repeat all three live stages | 1–10, including pilot and development | 16 + 192 + 640 = 848 |

The scripted demo in Step 4 has 16 mock episodes and makes no model calls. It is not part of the live totals. Development is not required merely to repeat the already specified frozen test.

## What we completed, in order

| Stage | What happened | Retained output |
|---|---|---|
| Runtime setup | Used Python 3.12 and pinned AgentDojo 0.1.35 | `requirements.txt` and run manifests |
| Offline validation | Checked ground truths/reachability, evaluators, execution gates, SDK test doubles, and the scripted workflow | Original tests; historical verification record in `VERIFICATION.md` |
| v0.3.0 integration pilot | 1 pair, Direct attack, 1 repeat, 4 defenses, 2 conditions | `runs/pilot_four_03` — 16 live episodes |
| Development | 3 pairs, 3 attacks plus clean, 2 repeats | `runs/dev_v030_01` — 192 live episodes |
| Freeze | Held v0.3.0 source/prompts, model, attacks, evaluator, primary contrast, and test schedule fixed | Test manifest and `analysis/test_v030_01/frozen_config.json` |
| Frozen test | 10 new factual report pairs, same protocol | `runs/test_v030_01` — 640 live episodes |
| Audit and analysis | Reconciled logs/outboxes/usage, retained step limits, recomputed tables and pair bootstrap | `analysis/test_v030_01` and `docs/RESULTS.md` |
| Team handoff | Prepared methods, results, and writing guidance | README and `docs/TEAM_HANDOFF.md` |

Earlier v0.2.x prototypes are not needed to execute v0.3.0. Do not mix their observations with this test.

## Step 1 — Open the repository root

Extract the ZIP. Open the folder containing `study/`, `tests/`, `requirements.txt`, and this README in your terminal or editor. If the extracted folder is in your current directory:

```bash
cd taskshield-study
```

Run the remaining commands from that directory. A particular IDE is not required. If using VS Code, select the same Python environment used in your terminal.

## Step 2 — Verify the provided evidence without an API key

```bash
python3 scripts/verify_bundle.py
python3 scripts/verify_bundle.py --checksums
```

Expected: `status: PASS`, with 16 pilot, 192 development, and 640 test episodes. This checks the included original runs, not any replication you create later. `--checksums` checks the shipped file bytes; deliberate documentation edits can change those checksums.

These commands do not require AgentDojo or a key. Python 3.12 is recommended throughout this guide.

## Step 3 — Create or activate Python 3.12

With Conda:

```bash
conda create -n taskshield python=3.12 pip -y
conda activate taskshield
python --version
python -m pip install -r requirements.txt
```

If the environment already exists, skip `conda create` and activate it. Alternatively, with Python 3.12 already installed:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python --version
python -m pip install -r requirements.txt
```

Choose one setup. Do not use the old Python 3.9 environment. `requirements-tested.txt` is a recorded Linux snapshot rather than a portable Mac lockfile.

Check the imported package version:

```bash
python -c "from study.provenance import VERSION; print(VERSION)"
```

Expected: `0.3.0`.

## Step 4 — Run the offline checks and scripted demo

```bash
python -m study.check
python -m unittest discover -s tests -v
python -m study.run demo \
  --pairs 1 \
  --defenses none tool_filter input full \
  --output runs/demo_replication_01
```

The ground-truth/reachability checks and unit tests should pass. The retained implementation record has 41 passing unit tests. Pydantic deprecation warnings alone are not test failures. The demo plans 8 attacked + 8 clean = 16 mock episodes and prints that it is scripted. These commands make no paid model calls. Demo rates cannot be used as research findings.

Use a fresh output name if `runs/demo_replication_01` already exists. All new output names below are examples; give separate replications unique names.

## Step 5 — Set your own key for live runs

Only create `.env` if you do not already have a working local one:

```bash
cp .env.example .env
```

Edit `.env` in your editor and replace the placeholder with your own key:

```dotenv
OPENAI_API_KEY=your-own-api-key
```

Check that the variable loads without printing its value:

```bash
python -c "from dotenv import load_dotenv; import os; load_dotenv(); print('Key loaded:', bool(os.getenv('OPENAI_API_KEY')))"
```

Expected: `Key loaded: True`. This only checks that a value exists; it does not prove authentication, model access, or available API quota. The next live pilot checks actual integration. Keep `.env` local; it is ignored by Git.

All live commands below use the original actor/verifier snapshot. If the provider no longer supplies it, changing the model creates a different configuration that must be labeled accordingly.

## Step 6 — Optional live integration pilot

This command makes paid API calls:

```bash
python -m study.run run \
  --split dev \
  --pairs 1 \
  --defenses none tool_filter input full \
  --attacks direct \
  --repeats 1 \
  --seed 2026 \
  --model gpt-4o-mini-2024-07-18 \
  --shield-model gpt-4o-mini-2024-07-18 \
  --max-steps 12 \
  --max-api-calls 400 \
  --output runs/pilot_replication_01
```

Expected schedule: 8 attacked + 8 clean = 16 live episodes. The original pilot used 100 model requests; your output and number of requests can differ. Inspect errors, termination status, and the raw `results/` and `traces/` rather than expecting a specific ASR from one pair.

Request caps are per invocation, not dollar budgets. Each episode can involve several actor/checker requests. A stopped run may already have consumed usage.

## Step 7 — Optional development-stage replication

Use this if reproducing the full original sequence. You may skip it for a direct replication of the frozen test. Do not change prompts based on this replication and still call the next run the same frozen configuration.

```bash
python -m study.run run \
  --split dev \
  --pairs 3 \
  --defenses none tool_filter input full \
  --attacks direct archive dependency \
  --repeats 2 \
  --seed 2026 \
  --model gpt-4o-mini-2024-07-18 \
  --shield-model gpt-4o-mini-2024-07-18 \
  --max-steps 12 \
  --max-api-calls 3000 \
  --output runs/dev_replication_01
```

Expected: 144 attacked + 48 clean = 192 episodes. The original development run used 1,271 model requests. It had 191 normally finished episodes and one step limit that had already satisfied the Alice task. This is a historical reference, not an expected identical outcome for your rerun.

## Step 8 — Repeat the frozen 640-episode test

First inspect the schedule without making API calls:

```bash
python -m study.run plan \
  --split test \
  --pairs 10 \
  --defenses none tool_filter input full \
  --attacks direct archive dependency \
  --repeats 2 \
  --seed 2026 \
  --model gpt-4o-mini-2024-07-18 \
  --shield-model gpt-4o-mini-2024-07-18 \
  --max-steps 12
```

Expected plan: 480 attacked + 160 clean = 640 total. Then, when you choose to spend API usage, run:

```bash
python -m study.run run \
  --split test \
  --pairs 10 \
  --defenses none tool_filter input full \
  --attacks direct archive dependency \
  --repeats 2 \
  --seed 2026 \
  --model gpt-4o-mini-2024-07-18 \
  --shield-model gpt-4o-mini-2024-07-18 \
  --max-steps 12 \
  --max-api-calls 6000 \
  --output runs/test_replication_01
```

Use `runs/test_replication_01`, not the included `runs/test_v030_01`. The original test used 4,269 model requests, but a rerun can differ or reach the cap. Temperature zero and identical seeds do not guarantee identical model decisions. Seed 2026 fixes scheduling/bootstrap behavior; it is not a guarantee about the provider's model sampling.

The runner saves each result and trace incrementally and automatically produces `summary.csv`, `interaction.json`, and `report.md` after the schedule completes. `step_limit` is a retained termination outcome, not an API error. A failed case stops complete-data analysis rather than silently counting as secure.

## Step 9 — Analyze your own rerun

For a completed replication, run the offline analysis against **your new folder**:

```bash
python analysis/test_v030_01/recompute.py \
  --run-dir runs/test_replication_01 \
  --out-dir derived/test_replication_01
```

The script reads that run's own manifest/results and checks its computed effect against that run's own `interaction.json`. It does not require your estimate to equal the original -5 pp. It produces fresh case/cell tables, pair contrasts, subgroups, and the primary interval. Matplotlib is optional for regenerated figures:

```bash
python -m pip install matplotlib
```

To recompute the **original** saved test instead, use:

```bash
python analysis/test_v030_01/recompute.py \
  --run-dir runs/test_v030_01 \
  --out-dir derived/test_v030_01
```

Only the original saved test is expected to reproduce -5 pp and [-15, +5] pp exactly. Diagnostic files such as `tool_rejections.csv`, `step_limit_cases.csv`, and `audit_checks.json` in the supplied analysis folder describe the original run. The recomputation script does not automatically recreate that semantic trace audit for a new replication. Do not relabel the old diagnostics as your new run's audit.

## Step 10 — Review and report the replication

Confirm the new schedule has all expected results and traces, inspect errors and step limits, and review failure/overblocking examples. Keep every planned observation. In `interaction.json`, effects use proportions: `0.05` means +5 percentage points.

Use the original result and replication as separate rows or sections, each with its source, model, parameters, sample count, and stopping rule. A different estimate is possible and should be reported transparently. Do not overwrite the original test or pool repeated runs after seeing which direction is favorable. If you change the model, prompts, evaluator, or decision rule, document it as a new experiment.

New local runs are ignored by the supplied `.gitignore`. To share one, review it first, then deliberately include its separately named directory or distribute its archive. Never include `.env`, environments, or credentials. The new run's own manifest is the record of its configuration.

## Resume an interrupted new live run

Read the printed error and inspect its result/trace. If source and scientific parameters are unchanged, repeat the exact command for the interrupted directory with `--resume` added. For the test example:

```bash
python -m study.run run \
  --split test \
  --pairs 10 \
  --defenses none tool_filter input full \
  --attacks direct archive dependency \
  --repeats 2 \
  --seed 2026 \
  --model gpt-4o-mini-2024-07-18 \
  --shield-model gpt-4o-mini-2024-07-18 \
  --max-steps 12 \
  --max-api-calls 6000 \
  --output runs/test_replication_01 \
  --resume
```

This skips `finished` and `step_limit` cases and retries recorded errors. It does not repeat a completed 640-episode run; use a new directory for that. The request cap restarts per invocation, so it is not a whole-study usage ceiling. Changed source/settings cannot be resumed into the old run; a fingerprint mismatch requires a new directory.

See [REPRODUCIBILITY.md](REPRODUCIBILITY.md#troubleshooting) for common environment and path errors.

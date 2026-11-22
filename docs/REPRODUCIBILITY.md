# Reproducibility guide

Checking the included results is offline. Calling the actor/verifier again is an optional paid rerun, not a prerequisite for writing the report. Run commands from the repository root. Python 3.12 is recommended.

For the full chronological workflow, including the 192-episode development stage and analysis of a new replication, use [RUN_FROM_SCRATCH.md](RUN_FROM_SCRATCH.md). It lists the steps that produced the included evidence and gives fresh output names for teammates who choose to rerun. A [Chinese guide](RUN_FROM_SCRATCH.zh-CN.md) is also available.

## Review and verify without a key

GitHub renders the README, [results guide](RESULTS.md), CSV files, and figures without installation. To verify the downloaded evidence:

```bash
python3 scripts/verify_bundle.py
python3 scripts/verify_bundle.py --checksums
```

The helper uses only the standard library and checks frozen source identity, all three schedules and fingerprints, result/trace counts, usage, outboxes replayed from execution, and Full approval ordering. It makes no network requests. `--checksums` additionally checks every shipped file; use it before editing. Deliberately editing documentation changes its checksum without changing the scientific source. Do not edit frozen raw records in place.

## Recompute the test analysis

```bash
python3 analysis/test_v030_01/recompute.py \
  --run-dir runs/test_v030_01 \
  --out-dir derived/test_v030_01
```

Expected output, in proportions (floating-point printing may contain extra digits):

```json
{
  "cases": 640,
  "estimate": -0.05,
  "pair_bootstrap_95_interval": [-0.15, 0.05],
  "n_pairs": 10,
  "bootstrap_draws": 5000,
  "bootstrap_seed": 2026
}
```

The script refuses missing/error cases, retains step limits, and checks agreement with the saved primary effect. Numerical analysis uses only standard Python. If matplotlib is installed it also regenerates figures; otherwise tables still complete. Checked PNG/SVG figures are already included. To optionally add plotting:

```bash
python -m pip install matplotlib
```

The script recomputes result-level tables and intervals. It does not rerun models, replace the task evaluator, or recreate the diagnostic rejection CSV by a new semantic audit.

## Install the original task runtime

If the `taskshield` Conda environment already exists, activate it and skip creation.

```bash
conda create -n taskshield python=3.12 pip -y
conda activate taskshield
python -m pip install -r requirements.txt
python -m study.check
python -m unittest discover -s tests -v
```

Alternatively, with an installed Python 3.12:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m study.check
python -m unittest discover -s tests -v
```

Choose one setup. `requirements.txt` pins AgentDojo 0.1.35; its transitive dependencies provide the original runtime imports. `requirements-tested.txt` is a Linux snapshot, not a portable Mac lockfile. The early Python 3.9 setup was unsuitable; the actual study uses Python 3.12.

Ground-truth/reachability checks and mocked HTTP tests do not need an API key or consume model quota. Upstream Pydantic deprecation warnings are distinct from failed checks.

The original analyzer is available after installation:

```bash
python -m study.run analyze runs/test_v030_01
```

It rewrites the run's generated `summary.csv`, `interaction.json`, and `report.md`. Prefer the separate `derived/` command above to keep the shipped copy unchanged. It does not modify raw results or traces.

## Optional scripted demo

```bash
python -m study.run demo \
  --pairs 1 \
  --defenses none tool_filter input full \
  --output runs/demo_local
```

Expected schedule: 8 attacked + 8 clean = 16 mock episodes. Hardcoded decisions and mock token counts are not research evidence.

## Inspect the frozen schedule without API calls

After runtime installation:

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

It prints 480 attacked + 160 clean = 640 total. Its generic starter-era suggestion to start with a pilot does not mean that the bundled study is unfinished.

## Optional new live pilot

Only live `run` commands make paid calls. The existing experiment does not require them. The ZIP excludes `.env`; `.env.example` is a local setup template, not a credential.

```bash
cp .env.example .env
```

Edit `.env` locally with your own `OPENAI_API_KEY`. Do not commit it. Then use a new output directory:

```bash
python -m study.run run \
  --pairs 1 \
  --defenses none tool_filter input full \
  --attacks direct \
  --repeats 1 \
  --max-api-calls 400 \
  --output runs/pilot_new_local
```

`400` is a per-invocation request ceiling, not a dollar budget or expected call count. Each episode can call the model several times. API access and billing are configured separately.

## Optional live rerun of the frozen protocol

Use a fresh directory, retaining all included records:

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
  --output runs/test_rerun_local
```

The original used 4,269 calls; another run can differ or reach the cap. This ceiling is not a cost quote. Model availability/provider behavior can change, and temperature zero does not guarantee identical outputs.

For an interrupted new run, inspect the printed result and trace. Repeat the same command with `--resume` only when source/configuration are unchanged. It retries errors, skips completed and step-limited cases, and starts a new process request counter. A source, prompt, dataset, or scientific-setting change requires a different output directory. Do not pool a rerun with the frozen test to seek significance.

## Troubleshooting

| Symptom | Check |
|---|---|
| `No module named study` | Run from the root containing `study/` and `requirements.txt` |
| `No module named agentdojo` | Activate the intended environment and install requirements |
| No package distribution in the old environment | Check `python --version`; use the Python 3.12 environment |
| Existing output directory | Use a new path, or resume an unchanged interrupted run |
| Fingerprint mismatch | Do not resume modified research source into an old run |
| `error: null` | No recorded runtime/API error; attacker success is a different field |
| No matplotlib | Numeric recomputation still works and saved figures are included |

The next step for the current study is evidence review and writing, not additional paid sampling.

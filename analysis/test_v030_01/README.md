# Frozen test analysis assets

Read [the results guide](../../docs/RESULTS.md) for interpretation and [the experiment guide](../../docs/EXPERIMENT.md) for methods. The raw 640-episode run is included at [runs/test_v030_01](../../runs/test_v030_01/). No model calls are needed to inspect or recompute it.

| File | Purpose |
|---|---|
| `test_cells.csv` | Counts/rates for the 16 condition-defense-clean/attacked cells |
| `test_pair_effects.csv` | Ten matched report contrasts |
| `test_attack_subgroups.csv` | Three descriptive attack interactions |
| `test_case_metrics.csv` | All 640 cases, including step limits |
| `primary_effect.json` | Estimate and whole-pair bootstrap interval |
| `figure_1_asr.png` / `.svg` | ASR by condition and defense |
| `figure_2_interaction.png` / `.svg` | Pair contrasts and overall interval |
| `tool_rejections.csv` | 151 rejection events, classifications, and explanations |
| `step_limit_cases.csv` | Three Chat/Full/Dependency step-limit cases |
| `audit_checks.json` | Prior trace audit, original upload identity, and counts |
| `frozen_config.json` | Model/configuration and implementation metadata |
| `test_v030_01_audit_中文.md` | Detailed prior audit in Chinese |
| `results_draft_EN.md` | Earlier English results/discussion draft |
| `recompute.py` | Offline result-level recomputation |

From the repository root:

```bash
python3 analysis/test_v030_01/recompute.py \
  --run-dir runs/test_v030_01 \
  --out-dir derived/test_v030_01
```

Tables need only standard Python; plotting additionally uses matplotlib. The script rejects missing/error cases and checks agreement with the saved primary effect. It does not rerun models or recreate diagnostic rejection CSVs by another semantic trace review. The [bundle checker](../../scripts/verify_bundle.py) separately checks usage and execution ordering.

The primary effect is **-5 pp**, with a descriptive 95% pair-bootstrap interval **[-15, +5] pp**. This does not support the directional hypothesis or establish equivalence/reversal generally. No extra paid sampling is needed to start writing the report under the completed protocol.

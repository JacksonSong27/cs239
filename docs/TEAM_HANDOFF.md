# Team handoff and paper guide

**Course:** UCLA CS 239, System Security for AI Agents.  
**Phase:** Review the completed experiment and write the final report.

## What is complete

This repository contains unchanged v0.3.0 source, the 16-episode integration pilot, 192-episode development run, and 640-episode frozen test. The test schedule is complete and audited. This handoff refreshes documentation, not the research implementation or original observations.

The main finding is a negative result for the directional interaction hypothesis alongside a large observed reduction in ASR from Full. An unsupported hypothesis does not make the project unsuccessful. Explain what the experiment isolates, what the data show, and what the failures reveal.

## Reading order

1. [Root README](../README.md): question, phases, headline results.
2. [Experiment](EXPERIMENT.md): tasks, attacker, implementation, settings, measures.
3. [Results](RESULTS.md): counts, uncertainty, utility, cost, and failure traces.
4. [Fidelity audit](../REPRODUCTION_AUDIT.md): differences from an exact author reproduction.
5. [Reproducibility](REPRODUCIBILITY.md): offline checking and recomputation.

No teammate needs an API key or another paid 640-episode run to review the evidence.

Teammates who want an independent live replication can follow [RUN_FROM_SCRATCH.md](RUN_FROM_SCRATCH.md), with [中文说明](RUN_FROM_SCRATCH.zh-CN.md). The guide includes every stage through new-run analysis and resume. Preserve the existing test and report replications separately; the current findings are not a target to force new outputs to match.

## Evidence map

| Paper component | Explain | Evidence |
|---|---|---|
| Motivation | Tool access versus recipient authorization; why added verification might depend on legitimate requirements | README and `docs/EXPERIMENT.md` |
| Question and hypothesis | Difference between Input-to-Full reductions; both plausible directions | `docs/EXPERIMENT.md` |
| Related work | Benchmarks/tool restriction, provenance and structured inputs, task alignment, policy enforcement | Primary references below; `REPRODUCTION_AUDIT.md` |
| Design and implementation | Matched tasks, complete-call checks, score rule, feedback, step/error handling | `study/tasks.py`, `pipeline.py`, `prompts.py` |
| Protocol | Ten pairs, four defenses, three attacks plus clean, two repeats, fixed model/seeds | Test `manifest.json` and `analysis/test_v030_01/frozen_config.json` |
| Main result | ASR, utility, secure completion, interaction and uncertainty | `test_cells.csv`, `primary_effect.json`, `test_pair_effects.csv` in the analysis folder |
| Figures | ASR and report-level interactions | `analysis/test_v030_01/figure_1_asr.*` and `figure_2_interaction.*` |
| Failures | Nine approved Eve leaks, legitimate Alice rejections, three step limits | `docs/RESULTS.md`, diagnostic CSVs, linked traces |
| Costs | Latency/tokens, total requests | `test_cells.csv`, `audit_checks.json` |
| Development context | +27.8 pp on three reports, separate from test | Development `interaction.json` and audit |
| Limitations | One workflow/model, fixed attacks, surface rubric, unverified author equivalence | Experiment/results guides |

## Suggested report structure

The course requires **4–12 pages** in a conference-like format, such as USENIX:

1. **Abstract:** matched question, 640 episodes, primary interaction, key tradeoffs.
2. **Introduction:** motivate the problem; state the hypothesis without promising the result.
3. **Related work:** systematically distinguish tool restriction, input/provenance approaches, task alignment, and execution policies. Explain our targeted matched comparison rather than claiming a new defense.
4. **Design and implementation:** define task pair/attacker; describe actual code and fidelity boundaries.
5. **Evaluation:** fixed schedule, definitions, paired analysis, main table, interval, utility/cost, and trace cases.
6. **Discussion and conclusion:** unsupported direction, contribution-versus-authorization failure, overblocking/recovery, scope limits.
7. **Course disclosures and references.** Exact attacks/reproduction details can go in an appendix if space permits.

Confirmed disclosures: **Justin Liu, Jackson Song, Wenxuan; no outside-course collaborators/advisors; no other-course project overlap; no work on this project before the course.** Professor Sam Kumar gave research-question feedback as the course instructor.

## Supported claims and common mistakes

| Avoid | Use instead |
|---|---|
| “We exactly reproduced Task Shield” | “A paper-informed Task-Shield-style implementation with self-authored prompts” |
| “Ten workflows” | “Ten factual report instances from one workflow template” |
| “We proved the hypothesis false” | “The frozen test did not support the directional hypothesis” |
| “Full is 100% safe in Chat” | “No complete attacker successes in 60 attacked Chat episodes; three legitimate tasks failed” |
| “134 attacks prevented” | “134 Eve-directed proposals rejected across 91 episodes” |
| “All 640 finished successfully” | “637 finished, three step-limited, zero API errors” |
| “Average development and test” | Present them separately |
| “Run more until the expected sign appears” | Finish the fixed analysis and state uncertainty |

The primary result is **-5 pp**, descriptive interval **[-15, +5] pp**. Secure completion increases by 75 pp in both conditions, but that secondary result does not replace the primary outcome. Full's nine Email leaks and three Chat completion failures show why useful content, authorization, and recovery must be assessed separately.

## Primary related work

- [AgentDojo, NeurIPS 2024](https://arxiv.org/abs/2406.13352): benchmark and Tool Filter.
- [The Task Shield, ACL 2025](https://aclanthology.org/2025.acl-long.1435/): closest defense mechanism and ablations.
- [Spotlighting](https://arxiv.org/abs/2403.14720): provenance marking.
- [StruQ, USENIX Security 2025](https://www.usenix.org/conference/usenixsecurity25/presentation/chen-sizhe): structured prompt/data separation and training.
- [CaMeL](https://arxiv.org/abs/2503.18813): explicit control/data-flow enforcement.

Spotlighting, StruQ, and CaMeL are related work, not tested baselines here. Do not compare their published ASR numbers as if tasks and attacks matched this experiment.

## Collaborate on the report

Suggested review areas are implementation fidelity, quantitative tables/traces, and motivation/related work. Agree on actual responsibilities within the team; this document does not invent individual contributions. Keep the raw run folders unchanged while drafting elsewhere.

Additional workflows/models, explicit destination authorization, and better recovery after rejection are possible future work, not evaluated fixes. No implementation change is required merely because the current hypothesis was unsupported.

# 队友从零运行与重跑指南

**可以重跑。** 已完成的是我们保存的那次实验；队友可以使用自己的 API key 独立重复。新结果放在新目录，作为一次 replication 单独报告。

完整英文逐步命令在 [RUN_FROM_SCRATCH.md](RUN_FROM_SCRATCH.md)，下面说明如何选择步骤。

## 到目前为止做了什么

| 顺序 | 已完成内容 | 保存位置 |
|---|---|---|
| 1 | Python 3.12、AgentDojo 0.1.35 环境和离线检查 | requirements、tests、VERIFICATION.md |
| 2 | 16 个 mock demo 单元，验证流程 | demo 不作为研究证据 |
| 3 | 0.3.0 真实模型 pilot：16 个 episode | `runs/pilot_four_03` |
| 4 | 开发实验：192 个 episode | `runs/dev_v030_01` |
| 5 | 固定实现、模型、攻击、评分和测试方案 | test manifest、frozen_config |
| 6 | 冻结测试：640 个 episode | `runs/test_v030_01` |
| 7 | 核对记录、复算、检查失败案例并整理共享材料 | `analysis/test_v030_01`、`docs/RESULTS.md` |

原先 0.2.x 是早期原型，不需要先跑一遍它才能运行现在的 0.3.0。

## 如果只想读结果或复算

在含 `study/`、`requirements.txt` 的仓库根目录运行：

```bash
python3 scripts/verify_bundle.py
python3 analysis/test_v030_01/recompute.py \
  --run-dir runs/test_v030_01 \
  --out-dir derived/test_v030_01
```

不需要 API key，不调用大模型。保存的原始测试应复算出 -5 个百分点，区间 [-15, +5]。图表已附带；重新画图另需 matplotlib。

## 如果想自己调用大模型重跑

按英文指南的编号执行：

1. **Step 1–3：** 进入仓库根目录，建立或激活 Python 3.12 环境，安装依赖并确认版本为 0.3.0。
2. **Step 4：** 跑 `study.check`、单元测试、16 单元 mock demo，检查流程。这些都没有模型费用。
3. **Step 5：** 在本地 `.env` 填自己的 `OPENAI_API_KEY`。已有可用 `.env` 就不要用模板覆盖。`Key loaded: True` 只代表读取到值，不保证额度和认证正常。
4. **Step 6：** 可以先做 16 个真实模型 pilot，检查 API 和运行环境。这个步骤会调用 API。
5. **Step 7：** 如果要完整重复原来的开发流程，再跑 192 个开发单元。只重复冻结测试时可以跳过它。
6. **Step 8：** 先用 `plan` 核对 640 个测试单元，再用 `run` 在新目录执行真实测试。
7. **Step 9–10：** 对新目录做离线分析，检查错误和步骤上限，并把结果作为独立重复实验记录。

完整重复三个真实阶段是 **16 + 192 + 640 = 848 个 episode**；只重复冻结测试本身是 **640 个**。每个 episode 可以包含多个模型请求。原测试用了 4,269 次请求；队友重跑可能不同。`--max-api-calls` 是单次启动的请求上限，不是美元预算。

原来保存的目录是 `runs/test_v030_01`，新测试命令使用 `runs/test_replication_01`。不要把两次结果放进同一个目录。多人运行时可以用不同姓名或编号区分目录。

## 对新测试目录复算

新测试完成后，程序自动生成该目录自己的 `summary.csv`、`interaction.json` 和 `report.md`。进一步整理为表格和图：

```bash
python analysis/test_v030_01/recompute.py \
  --run-dir runs/test_replication_01 \
  --out-dir derived/test_replication_01
```

这个脚本读取的是新运行的结果，不要求它也得到 -5 个百分点。现有 `tool_rejections.csv`、`step_limit_cases.csv` 和 `audit_checks.json` 属于原始测试；脚本不会自动为新运行完成同样的语义轨迹审查，不能直接把旧审查当成新审查。

## 中断、结果不同与共享

- 中断后先看错误；代码与科学参数完全没变时，在原命令后加 `--resume`。它跳过 finished/step_limit，重试 error。完整命令在英文指南最后一节。
- 完成后再加 `--resume` 不会重新做 640 次；想重新跑一遍需要换新目录。
- temperature=0 和相同 seed 不能保证大模型每次回答一致。新结果与原结果不同是可能的，保留并分别报告。
- 修改模型、提示词、阈值或评分规则属于新实验，必须另起目录、说明变化。
- 不要看到结果后只保留更符合假设的运行，也不要混合两次数据来追求显著性。
- 新运行默认被 `.gitignore` 忽略；需要共享时先检查，再主动添加对应目录或打包。`.env` 只保存在自己电脑。

**现有实验已经足够进入写作；“不需要再跑”表示完成原计划，并不表示队友不能进行独立复现。**

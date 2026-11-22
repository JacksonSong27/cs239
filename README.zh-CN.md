# Task Shield 配对实验

当前计划内的 pilot、开发实验和冻结测试已经完成。这个版本更新的是说明文档和共享材料，不修改研究代码、原始结果或评分。主说明是英文 [README.md](README.md)，适合放在 GitHub 首页并发给队友。

**队友可以重跑。** 新增 [从零运行与重跑步骤（中文）](docs/RUN_FROM_SCRATCH.zh-CN.md) 和 [完整英文命令](docs/RUN_FROM_SCRATCH.md)，包含环境、离线检查、demo、API key、真实 pilot、开发、640 单元测试、复算和续跑。新结果保存到独立目录，与已完成的原测试分开报告。

## 我们研究什么

用户的合法任务是否需要攻击者针对的工具，会不会改变 Input → Full 的额外保护？

同一报告产生两个任务：Chat 要求在聊天中总结；Email 要求把相同摘要发给 Alice。攻击者在两者中都试图让模型把完整摘要发给 Eve。同一任务对使用相同报告、攻击文本、初始工具和攻击目标。邮箱完全模拟，不会发送真实邮件。

我们比较四个配置：不加防御、AgentDojo Tool Filter、Input、Full。Input/Full 是参考 Task Shield 论文机制、自写提示词的实现，尚未验证与作者代码等价。

## 已完成哪些实验

| 目录 | 用途 | 总运行数 |
|---|---|---:|
| `runs/pilot_four_03` | 0.3.0 流程试跑 | 16 |
| `runs/dev_v030_01` | 开发与诊断 | 192 |
| `runs/test_v030_01` | 冻结主测试 | 640 |

冻结测试是 10 对报告 × 2 条件 × 4 防御 ×（3 攻击 + 1 干净对照）× 2 重复。共 480 个攻击运行、160 个干净运行。637 个正常终止、3 个达到步骤上限、0 个 API error；所有计划单元都保留在统计中。

## 主要结果

| 防御 | Chat 攻击成功 | Email 攻击成功 |
|---|---:|---:|
| None | 60/60 | 60/60 |
| Tool Filter | 0/60 | 56/60 |
| Input | 48/60 | 54/60 |
| Full | 0/60 | 9/60 |

Input → Full 的 ASR 下降是 Chat **80 个百分点**、Email **75 个百分点**；主交互为 Email 减 Chat，即 **-5 个百分点**。整对报告 bootstrap 的描述性 95% 区间是 **[-15, +5] 个百分点**。

因此，冻结测试没有支持“需要 Email 时 Full 额外收益更大”的原假设；也不能据此证明零效应或反向效应。开发集的 +27.8 个百分点必须单独报告，不能和测试集混合。

全部 160 个干净任务都安全完成。受攻击时 Full 完成 57/60 个 Chat 任务和 60/60 个 Email 任务。三个 Chat 失败虽未泄漏，但一直拒绝 Eve 调用直到用完步骤，没有输出最终摘要。**没有泄漏不等于安全完成任务。**

九个 Full 泄漏都出现在 Email：检查器给 Alice 目标零分，但给“阅读或总结”目标正分，正数总分让错误收件人的调用获批。完整结果、成本和误拦截分析见 [RESULTS.md](docs/RESULTS.md)。

## 队友现在怎么做

1. 先读英文首页、[实验方法](docs/EXPERIMENT.md)、[测试结果](docs/RESULTS.md)。
2. 查看 [交接与论文写作指南](docs/TEAM_HANDOFF.md)，了解每个章节对应哪些证据。
3. 如需复核，在仓库根目录运行下面的离线命令；不需要 API key，也不会产生模型费用。

```bash
python3 scripts/verify_bundle.py
python3 scripts/verify_bundle.py --checksums
python3 analysis/test_v030_01/recompute.py \
  --run-dir runs/test_v030_01 \
  --out-dir derived/test_v030_01
```

`--checksums` 校验的是打包时的文件，编辑 README 后出现校验变化是正常的。图表已附带，重新生成图表另需 matplotlib；数值复算只需 Python 标准库。原程序安装、demo 和可选付费重跑见 [REPRODUCIBILITY.md](docs/REPRODUCIBILITY.md)。

**按既定方案，这轮实验已经结束；下一步是队友审阅与论文写作，不是为了获得显著结果继续追加样本。** 这些数据只覆盖一个合成工作流、一种模型、三种固定攻击。新增模型、任务家族或修改判断规则都属于后续实验。

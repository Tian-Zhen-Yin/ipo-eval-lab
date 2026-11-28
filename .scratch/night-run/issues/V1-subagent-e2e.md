# V1：子代理执行通道端到端验证（分支 night-run/subagent-dispatch 专用）

- blockers：无
- 性质：一次性验证单，不属于常规夜单序列；只在分支 `night-run/subagent-dispatch` 上执行，完成即弃。验证对象就是你自己——「执行窗口是战略窗口派出的子代理」这条新通道能否无人值守地走完 HANDOFF §5 全部六步。

## 本单特例（优先级高于 HANDOFF 默认值）

1. **工作分支是 `night-run/subagent-dispatch`**（不是 `night/2026-11-28`）。HANDOFF §2 的推送目标、§3 第 9 条的分支自检，都按本分支执行：`git push origin night-run/subagent-dispatch`。
2. `STATE.md` 的「工单队列」表归 `night/2026-11-28` 上在途的窗口所有，**一个字都不改**。本单的开工/收工状态记在 `STATE.md` 文件**末尾**新建的小节「## 分支验证工单（night-run/subagent-dispatch）」里，格式照抄队列表（工单号 V1 / 名称 / 状态 / 开始 / 完成 / 备注）。
3. 其余全部按 HANDOFF §5 的六步原样执行——包括开工/收工各一个提交、提交带路径、push。

## 任务

1. §5 开工：STATE.md 末尾小节记 `active` + 开始时间，提交（`chore(night-run): V1 开工`），push。
2. 跑 `.venv/bin/python scripts/verify_repo.py`，把完整输出记录下来。
3. 写 `reports/V1.md`：六步每步实际执行的命令与关键输出；`verify_repo` 完整输出；如实回答——过程中是否出现过任何需要人工批准/确认的情况（预期：零；有就原样记录，不要美化）。
4. §5 收工：小节记 `done-awaiting-review` + 完成时间，提交（`chore(night-run): V1 收工`），push。

## 验收（由战略窗口做，不归巡检）

- 分支上出现「V1 开工」「V1 收工」两个提交且已推送（`git log origin/night-run/subagent-dispatch`）。
- `verify_repo` 10/10；`reports/V1.md` 齐备；STATE.md 队列表未被触碰（`git diff origin/night/2026-11-28...HEAD -- .scratch/night-run/STATE.md` 里队列表区域无改动）。
- 全程零 `needs_attention`（战略窗口侧核实）。

## 允许改动

`.scratch/night-run/STATE.md`（仅末尾新增小节）、`.scratch/night-run/reports/V1.md`。

## 出界

不碰工单队列表；不碰代码、测试、HANDOFF、其他工单文件；不建定时任务；不读 `enterprises/`、`.scratch/ingest*/`、`.scratch/ui-runs/`。

## 不确定时

任何一步卡住：把已完成部分按 §5 的 blocked 流程如实记录（小节记 `blocked` + 原因），提交 push，结束。这就是有效的验证数据，不要绕。

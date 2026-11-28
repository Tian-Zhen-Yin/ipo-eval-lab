# 夜间无人值守协作协议（night-run）

> 适用：2026-11-28 周末窗口起。**任何新窗口上线，先读完本文件、`STATE.md`、当前工单三份再开工**；项目背景查仓库根目录的 `CONTEXT.md`。在另一台机器上启动整套流水线，看 `PLAYBOOK.md`。
> 由来：用户 2026-11-28 拍板五项——执行窗口模型钉死 start-plan 的 GLM-5.3-Flash；`.gitignore` 补企业数据落点；装 `pymupdf`；夜间只允许在 `night/2026-11-28` 上 commit / push；N1~N4 启动，W1 进周末但夜里只出草稿。

## 1. 角色

| 角色 | 是谁 | 只做这些事 |
|---|---|---|
| 战略窗口 | 与用户对话的会话 | 写工单、开执行窗口、建巡检、向用户汇报 |
| 执行窗口 | 一次只接一张工单的会话（GLM-5.3-Flash） | 读三份文档 → 实现 → 自验 → commit / push → 更新 STATE → 即停 |
| 巡检 | 定时任务，每 90 分钟一轮 | 只认仓库事实：验收、续派、止损、接棒 |

用户整夜离线。**任何角色都不得提问、不得等待答复**；需要拍板的事写进 `STATE.md` 的「待拍板」。

## 2. 分支与提交

- 工作分支 `night/2026-11-28`，自 `master` 的 `6153023` 切出。`master` 只读。
- 提交信息以工单号开头，例如 `feat(night-run): N1 verify_repo 一键门禁`；开工、收工各一个提交（见 §5）。
- **提交一律带路径**：`git add <路径…> && git commit -m "…" -- <路径…>`。禁止 `git add -A`、`git add .`、`git commit -a`——执行窗口与巡检共用同一个工作树和暂存区，无路径提交会把对方改到一半的文件卷进去。
- 遇到 `index.lock` 报错：等 10 秒重试，最多 3 次；**不要删 lock 文件**。
- 推送：`git push origin night/2026-11-28`。
- 不 rebase、不 amend 已推送的提交、不 force push、不改写历史。

## 3. 红线

触碰任何一条即停：在 `STATE.md` 记下事实，然后结束，不自行补救。

1. 不 commit / merge / push 到 `master`。
2. 不改 `rulebook/` 下任何文件、`calibration/signoff-records.jsonl`、`calibration/golden/`——规则变更只能走校准管线与人工签核（ADR-0009 / AR1）。**不要不带 `--check` 运行会写 `rulebook/` 的生成脚本**（`scripts/cut_positioning_sources.py`、`scripts/build_legal_library.py`）。
3. 不读、不写、不删 `enterprises/`、`.scratch/ingest/`、`.scratch/ingest-uploads/`、`.scratch/ui-runs/`——企业真实数据（ADR-0013）。
4. 不新增运行时依赖、不 `pip install`、不 `pip uninstall`；不读写密钥、`.env`、凭据。
5. 不部署、不发布、不开 PR、不把任何内容发到外部服务。
6. 不创建、不修改定时任务。
7. 不用 `git reset --hard`、`git checkout -- .`、`git clean`、`git stash` 丢弃改动。
8. 工单「出界」一节列的事不做。
9. 发现当前分支不是 `night/2026-11-28`，或工作树里有不是自己造成的未提交改动：停。

## 4. 工单生命周期

`queued` → `dispatched`（巡检已开执行窗口）→ `active`（执行窗口开工）→ `done-awaiting-review`（执行窗口收工）→ `accepted` / `rejected`（巡检验收）；任一阶段可转 `blocked`（做不下去）。

- 巡检只派发 `queued` 且 blockers 都已 `accepted` 的工单，**一次只派一张**。
- 单张工单上限 2 小时（从 `active` 提交的时间算）。超时按 §6 处理。
- 工单之间不共享会话：每张工单开一个新的执行窗口。

> **本夜修订（2026-11-29 00:21 用户拍板，仅限 2026-11-28/29 周末窗口有效）**：因新会话首操作必停人工审批（本夜 N2/N3 及源机 N1 三窗三现，`CreateSession` 创建者无权代批，属宿主安全设计），剩余工单不再新开执行窗口，由已解卡的 N3 执行窗口**条件续跑**：上一张收工时若下一张仍 `queued` 且无在途工单，将上一张「收工」与下一张「开工」合并为同一提交（本修订允许）连续完成，不留「有 queued 且无在途」的空档（防巡检重复派单）；若届时该工单已被其他窗口接走，本窗口直接结束。巡检验收、2 小时单工单上限与止损规则不变。下一夜起恢复一窗一单。

## 5. 执行窗口流程

1. 读本文件、`STATE.md`、工单三份。
2. 在 `STATE.md` 把本工单改成 `active` 并填开始时间，提交（`chore(night-run): <工单号> 开工`），push。
3. 按工单的 TDD 一节实现。每完成一个可验证的小步就提交一次（带路径）。
4. 自验：跑工单「验收」一节的每一条，把**命令和关键输出**写进 `.scratch/night-run/reports/<工单号>.md`。
5. 把 `STATE.md` 的本工单改成 `done-awaiting-review`，填完成时间，提交（`chore(night-run): <工单号> 收工`），push。
6. **做完即停。** 不要开始下一张工单，不要「顺手」改别的文件。（本夜例外：条件续跑见 §4「本夜修订」。）

做不下去时：把已完成部分提交，`STATE.md` 记 `blocked` 并写清卡在哪一条、试过什么，然后结束。

## 6. 巡检流程

每轮按顺序执行，事实以本轮亲自运行的命令输出为准。

1. 若存在 `.scratch/night-run/HALT`：不派发。`STATE.md` 事件日志记「用户叫停」，提交后调用 `CronPauseSelf`，结束。
2. 确认当前分支是 `night/2026-11-28`。不是：什么都不做，结束。
3. 取事实：`git status --porcelain`、`git log --oneline master..HEAD`、读 `STATE.md`。
4. **红线检查**：`git diff --name-only master...HEAD` 里出现 `rulebook/`、`calibration/signoff-records.jsonl`、`calibration/golden/`、`enterprises/` 任一路径 → 在 `STATE.md` 记「红线违规」并列出提交号，调用 `CronPauseSelf`，结束。
5. **验收**：对每张 `done-awaiting-review` 的工单按 §7 验收，改 `accepted` 或 `rejected`（逐条写明未过条目）。
6. **在途工单**（状态为 `dispatched` 或 `active`）：
   - `dispatched` 未满 30 分钟，或 `active` 未满 2 小时：不动它，本轮跳到第 9 步。
   - `dispatched` 超 30 分钟仍未变 `active`（执行窗口没起来）：备注含 `awaiting-user`、或 `git status --porcelain` 非空、或已重派过 → `STATE.md` 记 `needs-user`，调用 `CronPauseSelf`，结束；否则重派一次（备注记 `retried`，同一工单最多重派 1 次）。
   - `active` 超 2 小时：用 `ListProjects` 找到本项目，再用 `ListSessions` 按标题「夜间执行窗口」找到它的会话，发一句「立即停止，不要再改任何文件」；`STATE.md` 记 `blocked`。若此时 `git status --porcelain` 非空：不清理、不暂存，`STATE.md` 记 `needs-user: 工作树有未提交改动`，调用 `CronPauseSelf`，结束。
7. **续派**：没有在途工单（`dispatched` / `active`）、且有 `queued` 且 blockers 都已 `accepted` 的工单 → **先**在 `STATE.md` 把它改成 `dispatched` 并提交、push（避免和执行窗口的开工提交抢同一行），**再**按 §8 开新的执行窗口。创建失败就改回 `queued`；连续两次失败 → `STATE.md` 记 `needs-user: 无法创建执行窗口`，调用 `CronPauseSelf`。
8. **收尾**：既无 `queued` 也无在途工单 → `STATE.md` 事件日志记「队列结束」，调用 `CronPauseSelf`。
9. 每轮结束：`STATE.md` 事件日志加一行（时间、本轮各工单状态变化、`verify_repo` 结果），提交（`chore(night-run): 巡检 <时间>`），push。

巡检不修改工单的代码，只改 `STATE.md`。

## 7. 验收口径

通用条目（每张工单都要过）：

1. 该工单的提交只碰工单「允许改动」列出的路径。
2. `.venv/bin/python scripts/verify_repo.py` 退出码 0（N1 验收之前改用：`.venv/bin/python -m pytest -q` 全绿）。
3. `STATE.md` 里该工单为 `done-awaiting-review`，`reports/<工单号>.md` 存在且每条验收都附了命令与输出。
4. 工单文件「验收」一节的专属条目，巡检亲自复跑。

`rejected` 的工单不再重派；写清未过条目，留给用户白天处理。

## 8. 开执行窗口

`CreateSession`：项目用 `ListProjects` 查标题「ipo」（2026-11-28 异机核实：本机承载本仓库工作区的 app 项目标题为「ipo」，非源机器的「IPO-eva-lab」），`model` 必须是 `account:bigmodel-start-plan/GLM-5.3-Flash`。创建后把标题改成「夜间执行窗口 · <工单号> · <工单名>」（巡检靠这个标题找到它）。提示词：

```
你是 ipo-eval-lab 的夜间执行窗口，本次只做工单 <工单号>。用户已离线，无法回答任何问题：遇到需要拍板的事，按工单「不确定时」一节处理，不要提问、不要等待。
开工前依次读完：.scratch/night-run/HANDOFF.md、.scratch/night-run/STATE.md、.scratch/night-run/issues/<工单文件名>。然后严格按 HANDOFF.md §5 的六步执行。
```

## 9. 给用户的开关

- **叫停**：在 `.scratch/night-run/` 下新建一个名为 `HALT` 的文件，下一轮巡检起不再派发。
- **看进度**：只看 `STATE.md` 的工单队列和「待拍板」两节；细节看 `reports/`。
- **审改动**：`git log --oneline master..night/2026-11-28`，按工单号逐个看提交。

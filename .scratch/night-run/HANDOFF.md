# 夜间无人值守协作协议（night-run）

> 适用：2026-11-28 周末窗口起。**任何新窗口上线，先读完本文件、`STATE.md`、当前工单三份再开工**；项目背景查仓库根目录的 `CONTEXT.md`。在另一台机器上启动整套流水线，看 `PLAYBOOK.md`。
> 由来：用户 2026-11-28 拍板五项——执行窗口模型钉死 start-plan 的 GLM-5.3-Flash；`.gitignore` 补企业数据落点；装 `pymupdf`；夜间只允许在 `night/2026-11-28` 上 commit / push；N1~N4 启动，W1 进周末但夜里只出草稿。

## 1. 角色

| 角色 | 是谁 | 只做这些事 |
|---|---|---|
| 战略窗口 | 与用户对话的会话 | 写工单、开执行窗口、建巡检、向用户汇报 |
| 执行窗口 | 战略窗口用 `Agent` 工具派出的子代理，类型 `night-executor`（定义在 `.zcode/agents/night-executor.md`，模型钉死 start-plan 的 GLM-5.3-Flash，权限跟随战略窗口） | 读三份文档 → 实现 → 自验 → commit / push → 更新 STATE → 即停 |
| 巡检 | 定时任务，每小时一轮。绑定在战略窗口所在的会话上运行 | 只认仓库事实：验收、续派、止损、接棒 |

> **为什么执行窗口是子代理，而不是新开的会话（2026-11-29 查实）**：桌面端用 `CreateSession` 开出来的会话，会被平台**强制**设成 `build` 权限模式——程序里写死了 `setMode("build")`，不看项目配置、不看设置里的「新会话默认权限模式」。所以每个新窗口的第一个要改东西的操作必停一次人工审批，无人值守时等于死锁。子代理的权限跟随父会话，没有这道闸门。因此**战略窗口自己必须运行在不逐条确认的模式下**（`guarded` 或更高；11-29 实测 `guarded` 下子代理读写文件、跑 git、提交推送全程无审批）。项目级代理定义里的 `permissionMode` 会被平台忽略，授权只能来自用户给战略窗口选的模式。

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

`queued` → `dispatched`（已派出子代理，尚未开工）→ `active`（执行窗口开工）→ `done-awaiting-review`（执行窗口收工）→ `accepted` / `rejected`（巡检验收）；任一阶段可转 `blocked`（做不下去）。

- 巡检只派发 `queued` 且 blockers 都已 `accepted` 的工单，**一次只派一张**。
- 单张工单上限 2 小时（从 `active` 提交的时间算）。超时按 §6 处理。
- 工单之间不共享上下文：每张工单派一个新的子代理。

> **本夜修订（2026-11-29 00:21 用户拍板，仅限 2026-11-28/29 周末窗口有效）**：因新会话首操作必停人工审批（本夜 N2/N3 及源机 N1 三窗三现，`CreateSession` 创建者无权代批，属宿主安全设计），剩余工单不再新开执行窗口，由已解卡的 N3 执行窗口**条件续跑**：上一张收工时若下一张仍 `queued` 且无在途工单，将上一张「收工」与下一张「开工」合并为同一提交（本修订允许）连续完成，不留「有 queued 且无在途」的空档（防巡检重复派单）；若届时该工单已被其他窗口接走，本窗口直接结束。巡检验收、2 小时单工单上限与止损规则不变。下一夜起恢复一窗一单。
>
> **更新（2026-11-29 01:20）**：「新开窗口必停审批」的根因已在协议层面消除——执行窗口改为子代理派发（§1、§8），不再经过 `CreateSession`。本修订只对今晚已在途的那个执行窗口（N4 及其条件续跑）有效；此后新派的工单一律走 §8。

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
   - `active` 超 2 小时：`STATE.md` 记 `blocked`。手头有该子代理的任务句柄就用 `TaskStop` 停掉它；没有也只记账、不动它，它之后交上来的东西照常验收但不强求。若此时 `git status --porcelain` 非空：不清理、不暂存，`STATE.md` 记 `needs-user: 工作树有未提交改动`，调用 `CronPauseSelf`，结束。
7. **续派**：没有在途工单（`dispatched` / `active`）、且有 `queued` 且 blockers 都已 `accepted` 的工单 → **先**在 `STATE.md` 把它改成 `dispatched` 并提交、push（避免和执行窗口的开工提交抢同一行），**再**按 §8 派子代理。派发失败就改回 `queued`；连续两次失败 → `STATE.md` 记 `needs-user: 无法派出执行窗口`，调用 `CronPauseSelf`。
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

## 8. 派执行窗口

用 `Agent` 工具，`subagent_type` 必须是 `night-executor`——项目级代理定义，模型已钉死为 `account:bigmodel-start-plan/GLM-5.3-Flash`，工具只有 Read / Edit / Write / Bash，系统提示里写好了它的行事规则。后台运行，完成后自动通知战略窗口，不需要轮询。**不要用 `CreateSession`**，原因见 §1。

提示词只要一句：

```
工单 <工单号>，工单文件 .scratch/night-run/issues/<工单文件名>。用户已离线，按你的既定流程（HANDOFF.md §5 的六步）做完即停。
```

前提：战略窗口自己运行在不逐条确认的权限模式下（`guarded` 或更高）。它是 `build` 的话子代理会跟着卡住——先请用户把战略窗口的模式切过来，再派单。代理定义是在每轮对话开始时扫描的，新增或修改定义后要等战略窗口的下一轮才生效。

## 9. 给用户的开关

- **叫停**：在 `.scratch/night-run/` 下新建一个名为 `HALT` 的文件，下一轮巡检起不再派发。
- **看进度**：只看 `STATE.md` 的工单队列和「待拍板」两节；细节看 `reports/`。
- **审改动**：`git log --oneline master..night/2026-11-28`，按工单号逐个看提交。
- **巡检任务跑在哪**：定时任务绑定在创建它的那个会话上，沿用该会话的权限模式和模型；它触发的提示词会作为新一轮对话投进战略窗口，战略窗口正忙时排队。

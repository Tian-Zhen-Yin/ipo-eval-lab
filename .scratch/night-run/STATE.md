# 夜间账本

> 只认这里和 git。每轮巡检、每张工单的开工与收工都要更新本文件并提交。
> 协议见 [HANDOFF.md](HANDOFF.md)。

- 分支：`night/2026-11-28`（基线 `master` @ `6153023`）
- 窗口：周末 58 小时，约周五 23:00 至周一 09:00
- 执行窗口模型：`account:bigmodel-start-plan/GLM-5.3-Flash`

## 工单队列

| 工单 | 名称 | 状态 | 开始 | 完成 | blockers | 备注 |
|---|---|---|---|---|---|---|
| [N1](issues/N1-verify-repo.md) | verify_repo 一键门禁 + 泄漏守卫 | accepted | 2026-11-28 22:23 | 2026-11-28 22:35 | | Flash 执行窗口实现（22:30 被取消时尚未提交），战略窗口补提交并验收（`2f70785`）；自述见 [reports/N1.md](reports/N1.md) |
| [N2](issues/N2-context-reconcile.md) | CONTEXT.md 对账勘误 | accepted | 2026-11-28 23:25 | 2026-11-28 23:30 | N1 | 2026-11-28 23:21 异机派发（start-plan Flash）；23:25 开工；23:30 收工；2026-11-29 00:01 巡检验收通过——四条全过（提交只碰允许路径 821050e/93d41f5/6d7162a/e9a9254；报告逐条附命令输出且「未能核实」节在；diff 九处改动与报告核实记录逐条对应、禁词「唯余/仅剩」亲跑清零；verify_repo 10/10 亲跑 exit 0）；自述见 [reports/N2.md](reports/N2.md) |
| [N3](issues/N3-coverage-and-tests.md) | 覆盖率基线 + 补测 | accepted | 2026-11-29 00:16 | 2026-11-29 00:55 | N1 | 2026-11-29 00:01 巡检续派（start-plan Flash）；00:02 巡检曾观察 needs_attention（approval），00:16 权限确认已解除、窗口正常执行；00:16 开工、00:55 收工——54 新测（411→464+1xfail），trace 口径三模块 27.3/64.6/68.5→99.4/97.6/73.5（全包 87.5→92.3），实现零改动（diff ipo_eval_lab/ 空），verify_repo 10/10；1 条疑似 bug xfail(strict) 钉住（见「发现的疑似 bug」）；2026-11-29 01:00 巡检验收通过——四条全过（六个提交只碰允许路径；基线与补测后逐文件对照在三模块齐备；实现零改动亲跑 `git diff --name-only master...HEAD -- ipo_eval_lab/` 为空；空测试/中文说明 AST 亲验 0/0，全量 pytest 亲跑 464 passed+1 xfailed；verify_repo 10/10 亲跑 exit 0）；自述见 [reports/N3.md](reports/N3.md) |
| [N4](issues/N4-readonly-audits.md) | 只读审计报告（webui 攻击面 / 导入器健壮性） | active | 2026-11-29 00:55 | | N1 | 报告落 `results/night-run/`，不入 git；按本夜修订（HANDOFF §4）由 N3 窗口条件续跑，与 N3 收工同一提交开工 |
| [W1](issues/W1-narrative-validator-draft.md) | 层④叙述校验器草稿 + ADR 草稿 | queued | | | N1 | 夜里只出草稿，技能封装待用户拍板 |

状态取值：`queued` / `dispatched` / `active` / `done-awaiting-review` / `accepted` / `rejected` / `blocked`。

## 待拍板（给用户）

- 远端 CI 为什么 4 次运行都是 0 个 job——需要登录 GitHub 看 Actions 页（工作流状态是 active，仓库公开）。
- `pymupdf` 在 CI 里没有上限（`>=1.24`），本地装到的 2.2 连带 10 个包、约 250MB（onnxruntime、numpy 等）。要不要给 CI 和本地都钉一个轻量版本。
- 是否允许给 N3 装 `coverage`（仅开发期工具）。未拍板前 N3 用标准库 `trace` 出粗基线。
- CI 依赖清单缺 `openpyxl`：`.github/workflows/ci.yml` 的 `pip install` 一行没有它，而 `ipo_eval_lab/ingest/` 要用，CI 真跑起来第 1 步就会红。加一个包名即可，等你点头再改。
- ~~新会话首操作审批——是否存在可根治的档位~~ **已根治（2026-11-29 01:25，源机）**：宿主对 `CreateSession` 开出的会话在代码级强制 `build` 模式（`setMode("build")` 写死，项目配置、设置里的默认档一概不看）——不是设置失效，是宿主闸门，消不掉；根治＝不再新开会话，执行窗口改由战略窗口用 `Agent` 派**子代理**（类型 `night-executor`，`.zcode/agents/night-executor.md`，模型钉死 start-plan Flash，权限跟随战略窗口）。源机实测：guarded 战略窗口下子代理读/写/git 零审批，模型记录为 `account:bigmodel-start-plan / GLM-5.3-Flash`。改动在分支 `night-run/subagent-dispatch`（本机 N4 在途未合入），异机 `git fetch && git merge origin/night-run/subagent-dispatch && git push` 收编；今晚 N4 及其条件续跑按旧通道走完，不受影响。

**执行地点变更（2026-11-28 22:30）**：用户决定在另一台 Mac 上执行。启动步骤见 [PLAYBOOK.md](PLAYBOOK.md) §B；先确认新会话的权限模式不会逐条要求确认（§B4）。下一张可派的工单是 N2。

## 发现的疑似 bug

- **（N3，2026-11-29）`calibrate_run` 在 L2 判定缺失时仍按 g4 自动入候选库**：CLI `run` 不带 `--l2-judgments`（合法调用形态）且候选其余闸门全绿、快照 exact 时，候选被标 g4 自动写进 `candidates.jsonl`——设计 0003 §9 g4 前提是「回译 yes」，未执行≠通过；实现里「L3 未执行 → g2 不入候选库」有对称分支，L2 未执行却没有。未修实现，已用 `tests/test_calibration_pipeline_flow.py::test_calibrate_run_missing_l2_judgment_must_not_auto_promote` 的 `xfail(strict=True)` 钉住（实现修复后该测试转 XPASS 会红，须摘标记）。留用户白天拍板：要么补对称分支，要么在文档里把「无判定即 g4」合法化。

## 事件日志

- 2026-11-28 22:02 战略窗口：建分支 `night/2026-11-28`；`.gitignore` 补企业数据默认落盘与上传暂存、密钥模式、会话产物目录（`cde5c08`）；装 `pymupdf`。
- 2026-11-28 22:05 战略窗口：发现并修复 CI 门禁 4——`scripts/cut_positioning_sources.py --check` 此前在任何非生成日、任何非 Windows 系统上必红（`extracted_at` 写当天日期；`source_ref` 用系统路径分隔符，已入库 YAML 生成于 Windows）。只改检查口径与生成器输出格式，`rulebook/` 未动（`672ef20`）。
- 2026-11-28 22:10 战略窗口：九门禁本地全绿（pytest 401）；写入协议、账本、工单 N1~N4 与 W1。
- 2026-11-28 22:13 战略窗口：N1 派发，执行窗口（start-plan GLM-5.3-Flash）已创建。巡检任务改为每小时整点一次、共 18 次（「每 N 分钟」在本环境不能限定次数），首次 23:00。
- 2026-11-28 22:18 战略窗口：执行窗口状态 `needs_attention`（approval）——它读完 HANDOFF / STATE / 工单并自检红线通过后，停在第一条需要权限确认的操作上。新会话的权限模式逐条要求人工批准，无人值守跑不起来；战略窗口无权也不应代为批准。等用户把该会话（及后续新会话的默认）权限模式调成不逐条确认。
- 2026-11-28 22:23 执行窗口：权限确认已解除（工具调用全部正常执行），战略窗口 22:18 的 needs_attention 观察已过时。分支/工作树红线自检通过，N1 转入 active，开工。
- 2026-11-28 22:30 战略窗口：用户决定把执行迁到另一台 Mac。取消 N1 执行窗口——取消时它已写完脚本与测试、正在跑第一次完整十步门禁，战略窗口事先没有再核对它的状态；删除本机巡检任务，避免两台机器抢同一分支。
- 2026-11-28 22:35 战略窗口：审查执行窗口留下的 `scripts/verify_repo.py` 与测试，达标，验收 N1。一处修正：守卫读 git 失败时原先静默放行，改为失败即红，补一条测试。提交 `2f70785`，pytest 411。N2~N4、W1 的 blocker 就此解除。
- 2026-11-28 22:40 战略窗口：导出 `PLAYBOOK.md`（计划、异机执行手册、巡检任务定义、踩坑记录）。队列：N2~N4、W1 均 `queued`，下一张可派的是 N2。
- 2026-11-28 23:21 战略窗口（异机）：按 PLAYBOOK §B 启动——仓库克隆至本机、Python 3.12 venv 依赖装齐、预检全绿（verify_repo 10/10，含 pytest 全量）；用户确认新会话默认权限模式不逐条确认（§B4）；本机承载项目标题为「ipo」而非源机器的「IPO-eva-lab」，HANDOFF §8 项目指针已相应修正；N2 派发。
- 2026-11-28 23:24 战略窗口（异机）：N2 执行窗口状态 `needs_attention`（approval）——与源机器 22:18 同型：窗口已创建并开始干活，停在一个需要人工批准的操作上。账本记 awaiting-user；等用户在界面批准该操作并把该会话（及后续新会话默认）权限模式调成不逐条确认。期间不建巡检、不续派。
- 2026-11-28 23:30 执行窗口：N2 收工——CONTEXT.md 九处对账勘误全部先命令核实再落笔：#3/#5/#9 遗留项关闭（`7aca6b4`+ci.yml:75 / `2173b9e`+`f40698a`+双脚本活跑 exit 0 / IPO-62/63 经 2026-11-13 事实核对头注了结）、tag 引用三处加注（本地远端均无 tag）、§5 追加 2026-11-28 现状注记（M1~M7/M-UI/企业数据接入）、§6 补 ADR-0013、#8 补 W1 安排；决策内容未动；docs/ 下同类漂移三处只列入报告未改。verify_repo 10/10，禁词清零，无「未能核实」项。提交 `93d41f5`（CONTEXT.md）+ `6d7162a`（报告）。
- 2026-11-28 23:40 战略窗口（异机）：N2 权限确认经用户界面解除（23:25 开工 `821050e`），此后改文件/跑测试/提交推送全程未再停。异机巡检任务已建：每小时整点一轮、共 18 次，首次 00:00；提示词按 PLAYBOOK §C 逐字采用，仅项目标题指针按本机实际改为「ipo」。遗留风险（§B4）：N2 窗口初建时仍触发过一次审批——新会话默认权限档未经下一个新窗口验证；N3 新窗口若再卡审批，巡检按 30 分钟规则重派一次、再卡则记 needs-user 暂停。
- 2026-11-29 00:02 巡检（第 1 轮）：无 HALT；分支 night/2026-11-28；工作树干净；git diff master...HEAD 无红线路径。N2 验收通过转 accepted——四条全过：提交只碰允许路径（821050e/93d41f5/6d7162a/e9a9254）、reports/N2.md 逐条附命令输出且有「未能核实」节、diff 九处改动与报告核实记录逐条对应且禁词亲跑清零、verify_repo 10/10 亲跑 exit 0。N3 续派：00:01 账本先行提交并 push（`317d1ca`），开新执行窗口（start-plan Flash，标题「夜间执行窗口 · N3 · 覆盖率基线 + 补测」）；00:02 观察窗口 needs_attention（approval）——§B4 风险复现（新会话默认权限档仍逐条审批，与 N2 初建同型），备注记 awaiting-user；按 30 分钟规则本轮不动，下轮若仍未 active 则记 needs-user 并调用 CronPauseSelf。verify_repo：10/10。
- 2026-11-29 00:16 执行窗口：N3 权限确认经用户界面解除，窗口正常执行，转 active 开工（`88851b6`）；巡检 00:02 的 needs_attention 观察已过时，下一轮巡检勿再按 awaiting-user 处理。
- 2026-11-29 00:21 战略窗口（用户在线拍板）：确认规律——每个经 CreateSession 新开的会话，第一个需权限确认的操作必停一次人工审批（源机 N1、本机 N2/N3 三窗三现），批一次后该会话全程畅行；创建者无权代批，属宿主安全设计，非权限档设置失效。用户拍板：今晚剩余工单（N4、W1）不再新开执行窗口，由已解卡的 N3 窗口**条件续跑**——HANDOFF §4 增「本夜修订」（收工与下一张开工合并提交、不留无在途空档、届时已被接走即停），§5.6 增例外指针，PLAYBOOK §B4 增实测记；条件续做指令已排入 N3 窗口队列（其忙完 N3 才会收到）。巡检验收、2h 单工单超时与止损不变。
- 2026-11-29 00:55 执行窗口：N3 收工 + N4 开工（本夜修订合并提交）——N3：54 新测三文件（pipeline 流程 17 / webui 边界 23 / CLI 边界 14），全量 411→464 passed + 1 xfailed，trace 口径覆盖率 pipeline 27.3→99.4%、__main__ 64.6→97.6%、webui 68.5→73.5%（余量为按工单约定不测的 HTTP 薄壳）、全包 87.5→92.3%；实现零改动（diff ipo_eval_lab/ 空）；verify_repo 10/10；疑似 bug 1 条（L2 缺判定仍自动入候选库，xfail 钉住）。N4：只读审计（webui 攻击面 / 导入器健壮性）开工，报告落 results/night-run/ 不入 git。
- 2026-11-29 01:00 巡检（第 2 轮）：无 HALT；分支 night/2026-11-28；工作树干净；git diff master...HEAD 无红线路径。N3 验收通过转 accepted——四条全过（六提交只碰允许路径 88851b6/ed9eaf5/4d805fa/fccf0e0/1a91429/2b401e9；覆盖率对照三模块齐备；实现零改动亲跑为空；空测试/中文说明 AST 亲验 0/0、全量 pytest 亲跑 464 passed+1 xfailed；verify_repo 10/10 亲跑 exit 0）。N4 在途（00:55 起 active，未超 2h）本轮不动；W1 仍 queued——按本夜修订不新开窗口，待 N4 收工由同窗口续跑。verify_repo：10/10。
- 2026-11-29 01:05 战略窗口（源机）：应用户「根治每新开一个窗口都卡人工审批」的要求查明根因——会话库（session.permission 分布：本会话 guarded、CreateSession 子会话一律 build）、宿主日志（approval 事件 22:17:56 开、22:22:28 用户手批闭合）、程序本体（`CreateSession` 处理器内写死 `setMode("build")`；自动化任务绑定创建会话、沿用其模式与模型）三源核实。顺带解释：本机巡检从未卡审批，正因巡检是绑定在本会话上的定时任务而非新会话。
- 2026-11-29 01:25 战略窗口（源机）：根治落地——新增项目级代理定义 `.zcode/agents/night-executor.md`（模型 account:bigmodel-start-plan/GLM-5.3-Flash，工具限 Read/Edit/Write/Bash，系统提示内含行事规则），HANDOFF §1/§4/§6/§8/§9、PLAYBOOK §0/§B4/§B5/§C/§D/§G 修订为子代理派发；探测实证（guarded 下子代理三操作零审批、start-plan Flash 记录在案）。因异机在途（N4 active），改动落分支 `night-run/subagent-dispatch` 待异机合并，本机不再推 night/2026-11-28。
- 2026-11-29 01:13 战略窗口（源机）：V1 端到端验证 accepted——night-executor 子代理在本分支无人值守走完 §5 六步（开工/收工/报告回填三提交均由子代理直接提交并推送，约 3 分钟、16 次工具调用、238K tokens），**全程零审批、零 needs_attention**，含两次 git push 与 verify_repo 全量跑（10/10）；战略窗口复验：队列表对 origin/night/2026-11-28 逐字节一致、门禁亲跑 exit 0。新通道「战略窗口 Agent 派子代理」就此实证成立，根治完成。待异机合并 `night-run/subagent-dispatch`（fetch + merge + push）后，后续夜晚按新 HANDOFF/PLAYBOOK 执行。

## 分支验证工单（night-run/subagent-dispatch）

> 一次性验证单，完成即弃，不属于常规夜单序列；本节不归队列表所有，队列表一个字未动。

| 工单 | 名称 | 状态 | 开始 | 完成 | 备注 |
|---|---|---|---|---|---|
| [V1](issues/V1-subagent-e2e.md) | 子代理执行通道端到端验证 | accepted | 2026-11-29 01:09 | 2026-11-29 01:11 | 验证「战略窗口 Agent 派 night-executor 子代理」新通道能否无人值守走完 HANDOFF §5 六步；仅在本分支执行。六步全走完，verify_repo 10/10 exit 0，全程零审批；开工 `628f372`、收工 `f8adeeb`、报告回填 `5018eb7`；自述见 [reports/V1.md](reports/V1.md)。01:13 战略窗口复验全过——三提交已推送、报告齐备、队列表对 origin/night/2026-11-28 逐字节一致、门禁亲跑 10/10，**新通道实证成立** |

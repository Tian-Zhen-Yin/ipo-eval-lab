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
| [N4](issues/N4-readonly-audits.md) | 只读审计报告（webui 攻击面 / 导入器健壮性） | accepted | 2026-11-29 00:55 | 2026-11-29 01:04 | N1 | 报告落 `results/night-run/`（不入 git，gitignore 亲验）；按本夜修订由 N3 窗口条件续跑；01:04 收工——N4a 六发现+四观察（护栏五项逐项核对到位，最重要 F1 跨站写/Origin-Host 不校验）、N4b 21 输入逐表（10 未捕获异常缺陷：容器层 9+pydantic 1，格层勾稽层零漏）；红线路径三目录前后均 0 文件；diff ipo_eval_lab/ ui/ 空；verify_repo 10/10；2026-11-29 02:00 巡检验收通过——五条全过亲验（两报告存在，N4a 六条发现均带 webui.py:行号证据、N4b 21 输入逐行结果表；N4 提交 81b62fd/2b401e9 只碰 STATE 与 reports 零实现路径——验收 2 的 master...HEAD diff 因 W1 在同分支的合法 narrative/ 改动非空，按提交级证据核过口径已记事件日志；红线路径三目录亲数为 0；verify_repo 10/10 亲跑 exit 0；reports/N4.md 有路径与各自 3 条）；自述见 [reports/N4.md](reports/N4.md) |
| [W1](issues/W1-narrative-validator-draft.md) | 层④叙述校验器草稿 + ADR 草稿 | accepted | 2026-11-29 01:04 | 2026-11-29 01:14 | N1 | 夜里只出草稿；按本夜修订同窗口条件续跑；01:14 收工——`ipo_eval_lab/narrative/validate.py` 五规则（R1 禁语/R2 免责/R3 引用/R4 数字出处/R5 进度警告，零依赖零 IO）、ADR-0014 Proposed（Q1~Q4 均给推荐）、12 测全过（全量 476+1xfail）；R1 的「禁「…」主张提取」与 R4 值域局限已写入 reports/W1.md 待拍板；verify_repo 10/10；2026-11-29 02:00 巡检验收通过——四条全过亲验（verify_repo 10/10 亲跑 exit 0；narrative/ 零依赖 grep 亲验仅标准库 re/typing、无 open/网络；Q1~Q4 推荐与 R4 误报漏报各一例在 reports/W1.md；ADR-0014 状态行含「待用户拍板」；12 测亲跑全过、提交 222225a/11991f9 只碰允许路径）；自述见 [reports/W1.md](reports/W1.md) |

状态取值：`queued` / `dispatched` / `active` / `done-awaiting-review` / `accepted` / `rejected` / `blocked`。

## 待拍板（给用户）

- 远端 CI 为什么 4 次运行都是 0 个 job——需要登录 GitHub 看 Actions 页（工作流状态是 active，仓库公开）。
- `pymupdf` 在 CI 里没有上限（`>=1.24`），本地装到的 2.2 连带 10 个包、约 250MB（onnxruntime、numpy 等）。要不要给 CI 和本地都钉一个轻量版本。
- 是否允许给 N3 装 `coverage`（仅开发期工具）。未拍板前 N3 用标准库 `trace` 出粗基线。
- CI 依赖清单缺 `openpyxl`：`.github/workflows/ci.yml` 的 `pip install` 一行没有它，而 `ipo_eval_lab/ingest/` 要用，CI 真跑起来第 1 步就会红。加一个包名即可，等你点头再改。
- 新会话首操作审批（宿主安全设计：CreateSession 创建者无权代批；源机 N1、本机 N2/N3 三窗三现，批一次后该会话全程畅行）——以后夜晚二选一：每张工单派发后头几分钟内人工批一次；或照 2026-11-29 先例由用户拍板「已解卡窗口条件续跑当夜剩余」。设置中的「新会话默认权限模式」对本夜 API 建的会话未生效，是否存在可根治的档位，有空可再核。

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
- 2026-11-29 01:04 执行窗口：N4 收工 + W1 开工（本夜修订合并提交）——N4：两份审计报告落 results/night-run/（不入 git）：N4a 攻击面六发现（F1 跨站写中危：Origin/Host 全程不校验；F2 目录边界 startswith；F3 Content-Length 异常值；护栏五项对照 ADR-0013 修订 1 全到位）+ N4b 导入器 21 输入逐表（10 类未捕获异常缺陷：容器层 BadZipFile/KeyError×9 + pydantic ValidationError×1；格层/勾稽层校验零漏放零误炸）；红线路径三目录运行前后均 0 文件；diff ipo_eval_lab/ ui/ 空；verify_repo 10/10。W1：叙述校验器草稿开工（读 result.py 契约 → ADR-0014 草稿 → narrative/validate.py → 测试）。
- 2026-11-29 01:14 执行窗口：W1 收工（本夜最后一张）——narrative/validate.py 确定性五规则草稿（入口 validate(result, narrative)，R1~R4 硬拒、R5 警告不翻转 ok；引用记号 [[ref:id]] 为模块级常量；免责声明文本区段豁免 R4 扫描以免与逐字义务冲突）+ ADR-0014 Proposed 草稿（Q1 CLI 子命令 / Q2 进包 / Q3 [[ref:id]] / Q4 分级，均待拍板）+ tests/test_narrative_validate.py 12 测；全量 476 passed + 1 xfailed；verify_repo 10/10；narrative/ 零依赖零 IO grep 亲验。**队列全部工单（N1~N4、W1）已做完，本窗口即停**；待拍板事项集中在 STATE「待拍板」与「发现的疑似 bug」两节。
- 2026-11-29 02:00 巡检（第 3 轮）：无 HALT；分支 night/2026-11-28；工作树干净；git diff master...HEAD 无红线路径。N4 验收通过转 accepted——五条亲验（两报告存在且 N4a 六条发现均带行号证据、N4b 21 输入逐行结果表；红线路径三目录亲数 0；verify_repo 10/10 亲跑 exit 0；reports/N4.md 路径与 3 条齐备）。验收 2 口径说明：`git diff master...HEAD -- ipo_eval_lab/ ui/` 现含 W1 的 narrative/ 改动（W1 允许落点、时间在后），不作为 N4 缺陷证据；N4 零实现改动以提交级证据核过——N4 相关提交 81b62fd、2b401e9（N4 开工部分）只碰 .scratch/night-run/ 下文件。W1 验收通过转 accepted——四条亲验（verify_repo 10/10 亲跑 exit 0；narrative/ 零依赖 grep 亲验仅标准库 re/typing；Q1~Q4 与 R4 局限在 reports/W1.md；ADR 状态行含「待用户拍板」；12 测亲跑全过；提交 222225a/11991f9 只碰允许路径）。**队列结束：无 queued 亦无在途工单，五单全部 accepted（N1~N4、W1），巡检自我暂停**（CronPauseSelf）。verify_repo：10/10。

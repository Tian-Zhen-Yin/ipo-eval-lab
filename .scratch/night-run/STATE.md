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
| [N3](issues/N3-coverage-and-tests.md) | 覆盖率基线 + 补测 | dispatched | | | N1 | 2026-11-29 00:01 巡检续派（start-plan Flash）；00:02 窗口 needs_attention（approval）——新会话权限档仍逐条审批（§B4 风险复现，同 N2 初建），awaiting-user |
| [N4](issues/N4-readonly-audits.md) | 只读审计报告（webui 攻击面 / 导入器健壮性） | queued | | | N1 | 报告落 `results/night-run/`，不入 git |
| [W1](issues/W1-narrative-validator-draft.md) | 层④叙述校验器草稿 + ADR 草稿 | queued | | | N1 | 夜里只出草稿，技能封装待用户拍板 |

状态取值：`queued` / `dispatched` / `active` / `done-awaiting-review` / `accepted` / `rejected` / `blocked`。

## 待拍板（给用户）

- 远端 CI 为什么 4 次运行都是 0 个 job——需要登录 GitHub 看 Actions 页（工作流状态是 active，仓库公开）。
- `pymupdf` 在 CI 里没有上限（`>=1.24`），本地装到的 2.2 连带 10 个包、约 250MB（onnxruntime、numpy 等）。要不要给 CI 和本地都钉一个轻量版本。
- 是否允许给 N3 装 `coverage`（仅开发期工具）。未拍板前 N3 用标准库 `trace` 出粗基线。
- CI 依赖清单缺 `openpyxl`：`.github/workflows/ci.yml` 的 `pip install` 一行没有它，而 `ipo_eval_lab/ingest/` 要用，CI 真跑起来第 1 步就会红。加一个包名即可，等你点头再改。

**执行地点变更（2026-11-28 22:30）**：用户决定在另一台 Mac 上执行。启动步骤见 [PLAYBOOK.md](PLAYBOOK.md) §B；先确认新会话的权限模式不会逐条要求确认（§B4）。下一张可派的工单是 N2。

## 发现的疑似 bug

- （空）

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

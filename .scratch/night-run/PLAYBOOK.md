# 夜间无人值守工单流水线：计划与异机执行手册

> 用途：把 2026-11-28 周末在 ipo-eval-lab 上搭好的夜间流水线，搬到另一台 Mac 上执行。
> 读者：用户本人，以及那台机器上新开的 ZCode 会话（战略窗口）。
> 本文与同目录的 `HANDOFF.md`（协议）、`STATE.md`（账本）、`issues/`（工单）、`reports/`（完工自述）合起来是完整交接。执行窗口和巡检只读那三份协议文件，不读本文。

## 项目地址

- 仓库：<https://github.com/Tian-Zhen-Yin/ipo-eval-lab>（公开）
- 推送用 SSH：`git@github.com:Tian-Zhen-Yin/ipo-eval-lab.git`
- 本手册所在分支：[`night/2026-11-28`](https://github.com/Tian-Zhen-Yin/ipo-eval-lab/tree/night/2026-11-28)，基线 `master` @ `6153023`
- 本手册在线版：[`.scratch/night-run/PLAYBOOK.md`](https://github.com/Tian-Zhen-Yin/ipo-eval-lab/blob/night/2026-11-28/.scratch/night-run/PLAYBOOK.md)

## 0. 在新机器上怎么开始（给用户）

1. 拉下分支，装好依赖，预检跑绿（§B1 ~ B3）。
2. **自己开一个会话当战略窗口，权限模式选 guarded 或更高**（不要逐条确认的那档）。执行窗口是它派出的子代理，权限跟着它走——战略窗口是 build 的话子代理也会卡（§B4）。
3. 对它说一句：「按 `.scratch/night-run/PLAYBOOK.md` §B5 启动夜间流水线」。它会用 `Agent` 工具派第一个执行窗口（项目级代理类型 `night-executor`，随仓库自带，不用任何配置）、建巡检。
4. 看到账本里第一张工单变 `active`、`git log` 出现开工提交就可以离开了。子代理完成会自动通知战略窗口，全程不存在「等人批准」的环节。

## A. 计划

### A1 由来

用户给了一篇公众号文章（「AI驱动创新」，狐小墨，2026-11-22：《彻底消灭智谱 ZCode 周末 5 亿 Tokens，通宵薅 GLM-5.3-Flash Token 的正确姿势》），要求提炼后给本项目做类似安排。文章的要点：

- GLM-5.3-Flash 免费额度：工作日每天 3 亿（23:00 到次日 9:00），周末 5 亿（58 小时窗口），过期作废。
- 别熬夜开着窗口反复对话，那样额度用不掉多少、人先垮。把不需要来回交互的任务预先编排好，睡前启动。
- 三个坑：盯着屏幕手动喂任务（人一走链条就断）；用睡眠换额度；长时间窗口里一格一格手动丢任务。
- 编排：一个「战略窗口」只对用户负责，通过会话工具向「执行窗口」派单；执行窗口干完必须 commit 和 push，且仓库门禁全绿。
- 巡检：结果不会自动推回，所以用定时任务查。只认仓库事实（git log、git status、状态文件、门禁结果），不认口头汇报。
- 止损：单批超时夜里不再加派，未完成的如实标注。会话断了按预案新建并交接，新窗口先读三份文档，严禁越闸。
- 安全线：密钥与敏感数据进排除清单；对外文档不写会话 ID、本地路径、配置文件名。

文章里的额度数字和消耗量是作者自述，无法核实。本计划假设用户已领到这份额度，且挂在 start plan 下。

### A2 本项目摸底（2026-11-28 实测）

| 事实 | 依据 |
|---|---|
| 主线已完成：M1~M7 全部实现，企业接入与演示原型已落地 | 设计 0004 §2 对账表 |
| 仓库是公开的 | GitHub API 返回 `visibility: public` |
| 远端 CI 从没绿过：4 次运行全部 failure，每次 0 个 job | 工作流状态是 active；原因要登录才能看 |
| CI 即便跑起来也会红在两处（已暴露的） | ① 依赖清单缺 `openpyxl`（未修）；② 门禁 4 不可复现（已修，见 D3） |
| 企业数据护栏原先有洞 | `enterprises/` 已忽略，但默认落盘的 `.scratch/ingest/`、`.scratch/ui-runs/` 与上传暂存 `.scratch/ingest-uploads/` 未忽略（已补） |
| CONTEXT.md 有漂移 | §5 的 #3 / #5 / #9 仍写着早已关闭的项；引用的两个 tag 不存在（N2 处理） |
| 测试最薄的地方 | 粗测语句行覆盖约 88%，最低是 `calibration/pipeline.py` 28%、`calibration/__main__.py` 65%、`webui.py` 69%（N3 处理） |
| 真正没做完的 | 层④叙述报告只有交接契约（#8 技能封装搁置，W1 出草稿）；评审 0005 的 U6 / U7 尾项；M8 桥缓办 |

### A3 安排

**日历和节奏。** 周末窗口按「工作日窗口 10 小时」倒推，约是周五 23:00 到周一 09:00，以客户端卡面为准。2 小时一张工单，巡检验收后续派。用户每天上线两三次、每次约 10 分钟，只做拍板。

**工单池。**

| 工单 | 内容 | 状态（导出时） |
|---|---|---|
| [N1](issues/N1-verify-repo.md) | `verify_repo` 一键门禁 + 泄漏守卫 | 已验收 |
| [N2](issues/N2-context-reconcile.md) | CONTEXT.md 对账勘误 | queued |
| [N3](issues/N3-coverage-and-tests.md) | 覆盖率基线 + 补测（只加测试） | queued |
| [N4](issues/N4-readonly-audits.md) | 只读审计：webui 攻击面、导入器健壮性 | queued |
| [W1](issues/W1-narrative-validator-draft.md) | 层④叙述校验器草稿 + ADR 草稿 | queued，夜里只出草稿 |

**不进无人值守**（写死在 `HANDOFF.md` §3）：`rulebook/` 内容与签核记录、合并 master、部署发布、删除或覆盖 `enterprises/`、新增运行时依赖、任何密钥。

**和文章不同的地方。**

- 执行窗口只开一个：两个窗口共用同一个工作树会互相踩，并行只用在只读扇出上。
- 模型钉死到带免费额度的 provider。用户配了 4 个 provider 都有 GLM-5.3-Flash，选错会去烧付费额度。
- 巡检预先建好有限次数。这个环境的定时任务不能自我续期，文章里「自己续命」那套用不了。
- 全部工作在 `night/` 分支，master 不碰。
- 账本入库（`STATE.md`）。窗口断了，新窗口先读 `HANDOFF.md`、`STATE.md`、当前工单三份。
- 本项目的规矩是「AI 出方案、用户拍板」，且规则变更必须人工签核。夜间窗口不能拍板，只产出「待拍板材料」。

**关于额度。** 无法事先可靠估算每张工单的用量。建议把头两张当标定，看客户端的用量曲线再决定要不要加宽扇出。真正适合大规模跑且有产出的活是性质测试和模糊测试（引擎契约不变量、导入器）。

### A4 用户拍板（2026-11-28）

1. 免费额度挂在 start plan 的 GLM-5.3-Flash 上。
2. `.gitignore` 补企业数据落点与会话产物目录。
3. 装 `pymupdf`。
4. 夜间只允许在 `night/*` 分支 commit 和 push，master、合并、部署都不碰。
5. N1~N4 启动；W1 进周末，夜里只出方案和校验器草稿，技能封装等白天拍板。

## B. 异机执行手册

### B0 前置条件

- 机器不休眠、保持通电，ZCode 保持运行并已登录。
- ZCode 的模型列表里有 `account:bigmodel-start-plan/GLM-5.3-Flash`，且没有标记 disabled。
- Python 3.10 或更新（项目按 3.10 兼容，源机器用 3.12）；git 2.28 或更新（守卫的集成测试用 `git init -b master`）。
- 能拉取、能推送到 GitHub。

### B1 取代码

仓库是公开的：克隆走 HTTPS 不需要凭据；推送走 SSH，或在 Mac mini 上配好 HTTPS 凭据。

```bash
git clone https://github.com/Tian-Zhen-Yin/ipo-eval-lab.git      # 或 git@github.com:Tian-Zhen-Yin/ipo-eval-lab.git
cd ipo-eval-lab
git switch night/2026-11-28
```

已有克隆就 `git fetch origin && git switch night/2026-11-28`。

- 不要把源机器上的 `enterprises/`、`.scratch/ingest/`、`.scratch/ingest-uploads/`、`.scratch/ui-runs/` 同步过去，那是企业真实数据。
- `results/` 不入 git，新机器上是空的。工单都不依赖它（N3 和 W1 用 `fixtures/` 现场产出）。
- 要换一个新夜晚、新分支名（如 `night/<日期>`）时，同步改 `HANDOFF.md`（§2、§3 第 9 条、§6 第 2 步、§9）、`STATE.md` 的分支行，以及 §C 巡检提示词里的两处分支名。

### B2 装依赖

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install "pydantic>=2" "pyyaml>=6" "pytest>=8" openpyxl "pymupdf>=1.24"
```

`openpyxl` 是 ingest 模块的运行时依赖，CI 的清单里漏了它（D3）。`pymupdf` 最新版会连带约 10 个包、250MB 左右，属正常。

### B3 预检

```bash
git status --porcelain                     # 应为空
.venv/bin/python scripts/verify_repo.py    # 退出码 0，总计 10/10 通过
```

预期 pytest 411 passed。任何一步红都先查清再启动，不要带着红门禁开工。

### B4 权限模式（关键）

11-28 晚上在源机器上，N1 的执行窗口 22:13 派发，22:18 停在一条需要权限确认的操作上，状态是 `needs_attention`（类型 approval）。夜间没人点，流水线就停在那里。用户在界面上处理后，它 22:23 继续开工，此后的提交、推送、改文件、跑测试都没有再停。战略窗口看不到用户当时是点了一次批准，还是改了会话的权限模式。

- 新开的会话，权限模式可能比战略窗口严，逐条操作都要人批准。
- `CreateSession` 没有权限模式参数，战略窗口无权也不应代为批准，只能由用户在界面上改。
- 要确保**新会话的默认模式**不逐条确认。只处理当前这一个会话，后面每张工单的新窗口还会各自停住。
- 验证办法见 §B5 第 4 步：第一张工单派出去后多看几分钟。源机器那次是开工之前的第一批命令停住，但没有任何保证后面的操作不需要确认。
- 建议选「只在危险命令上暂停」的那一档（类似 guarded）。它和 `HANDOFF.md` §3 的红线正好重合，撞上就停是对的。
- 巡检任务用哪种权限模式，事先看不到。它第一次运行后看一眼账本的事件日志有没有新增一行。
- **11-29 凌晨实测（异机）**：即便新会话默认权限档已设好，每个经 `CreateSession` 新开的会话仍在第一个需权限确认的操作上停一次（源机 N1、本机 N2/N3 三窗三现）；用户在界面批一次后，该会话全程畅行。结论：这是宿主对「agent 开会话」的固定闸门（创建者无权代批），改设置消不掉，§B0「确认权限模式」只能降低逐条审批的密度、消不掉首操作这一次。两个可用解：① 每张工单派发后头几分钟内由用户人工批一次；② 经用户拍板临时修订协议，当夜剩余工单由已解卡窗口「条件续跑」（先例见 `HANDOFF.md` §4「本夜修订」、`STATE.md` 2026-11-29 00:21 条目）。
- **根治（2026-11-29 源机查实并落地）**：宿主对 `CreateSession` 开出的会话在**代码级**强制 `build` 模式（`setMode("build")` 写死，项目配置、设置里的默认档一概不看）——上一条的闸门不是设置问题，消不掉；**消除办法是不再新开会话**：执行窗口改为战略窗口用 `Agent` 工具派出的**子代理**，类型 `night-executor`（`.zcode/agents/night-executor.md`，随仓库自带，模型钉死 start-plan 的 GLM-5.3-Flash，工具限 Read/Edit/Write/Bash）。子代理权限跟随战略窗口，没有首操作闸门；源机实测 guarded 战略窗口下子代理读/写/git/提交推送**零审批**，`model_usage` 记录为 `account:bigmodel-start-plan / GLM-5.3-Flash`。上面 ①② 两个解法自此作废，仅存档。本节其余条目为历史记录。

### B5 启动（给战略窗口的步骤）

1. 读 `.scratch/night-run/HANDOFF.md` 和 `STATE.md`。自己也要遵守 §3 的红线；确认自己运行在 guarded 或更高（§B4）——这是整条流水线唯一的权限前提。
2. 预检：§B3 两条命令的结果符合预期；当前分支是 `night/2026-11-28`。
3. 派第一张 `queued` 且 blockers 都已 `accepted` 的工单：先在 `STATE.md` 把它改成 `dispatched`，带路径提交并 push；再用 `Agent` 工具派子代理——`subagent_type` 用 `night-executor`，提示词见 `HANDOFF.md` §8。后台运行即可，**不要轮询**，完成会自动通知。
4. 确认开工：等 `git log` 出现 `chore(night-run): <工单号> 开工`，通常几分钟内。子代理没有「等人批准」这一环节；迟迟不起属模型/网络问题，按 `HANDOFF.md` §6 的 30 分钟重派规则处理。
5. 建巡检：参数与提示词见 §C。巡检绑定在你这个会话上运行、沿用你的权限模式——这是战略窗口必须 guarded+ 的第二个理由。
6. 离开。早上按 §E 验收。

## C. 巡检任务定义（逐字）

`CronCreate` 的参数：

| 参数 | 值 |
|---|---|
| title | 每小时巡检夜间工单（共18次） |
| cron | `0 * * * *` |
| recurring | `false` |
| maxRuns | `18` |

首次在下一个整点，之后每小时一次，到点自然结束。不要用「每 N 分钟」写法，见 D2。

prompt（整段照抄）：

```
你在 ipo-eval-lab 仓库执行「夜间工单巡检」。用户离线，不要提问、不要等待答复；需要人决定的事写进账本的「待拍板」。

先读 .scratch/night-run/HANDOFF.md 和 .scratch/night-run/STATE.md，然后严格按 HANDOFF.md §6「巡检流程」的九步执行本轮巡检。事实只认你本轮亲自运行命令得到的输出（git status、git log、.venv/bin/python scripts/verify_repo.py 的结果、STATE.md），不采信任何自述或汇报；验收口径见 HANDOFF.md §7，开执行窗口的做法见 §8。

本轮必须遵守的要点：
- 存在 .scratch/night-run/HALT 文件：不派发，在 STATE.md 事件日志记「用户叫停」，提交后调用 CronPauseSelf 结束。
- 当前分支不是 night/2026-11-28：什么都不做，直接结束。
- 验收通过的工单改 accepted；不通过改 rejected 并逐条写明未过的验收条目；rejected 的工单不再重派。
- 在途工单（dispatched 或 active）未超时：不动它，本轮只记录。active 超过 2 小时：STATE.md 记 blocked，不要试图清理工作树；此时若工作树有未提交改动，记 needs-user 并调用 CronPauseSelf。
- dispatched 超过 30 分钟仍未变 active：若工作树有未提交改动、或已重派过，STATE.md 记 needs-user 并调用 CronPauseSelf；否则用 Agent 工具重派一次（subagent_type=night-executor，同一工单最多一次）。子代理没有审批环节，未起来属模型/网络问题。
- 续派前先把该工单在 STATE.md 改成 dispatched 并提交、push，再用 Agent 工具派子代理：subagent_type 必须是 night-executor（项目级定义，模型已钉死 account:bigmodel-start-plan/GLM-5.3-Flash），一次只派一张，后台运行、不要轮询。连续两次派发失败：记 needs-user 并调用 CronPauseSelf。不要用 CreateSession 开会话（宿主会强制 build 模式，必卡审批）。
- git diff --name-only master...HEAD 里出现 rulebook/、calibration/signoff-records.jsonl、calibration/golden/、enterprises/ 任一路径：在 STATE.md 记「红线违规」并列出提交号，调用 CronPauseSelf。
- 既没有 queued 也没有在途工单：在 STATE.md 事件日志记「队列结束」，调用 CronPauseSelf。
- 红线（HANDOFF.md §3 全文有效）：只在 night/2026-11-28 上 commit 和 push；提交一律带路径，禁止 git add -A、git add .、git commit -a；不碰 master；不 force push、不 reset --hard、不 checkout -- .、不 clean、不 stash；不读不写 enterprises/、.scratch/ingest/、.scratch/ingest-uploads/、.scratch/ui-runs/；不装依赖；不部署、不发布、不开 PR；巡检只改 STATE.md，不改工单的代码；不要创建或修改任何定时任务。

每轮结束：在 STATE.md 事件日志加一行（时间、本轮各工单状态变化、verify_repo 结果），提交（信息：chore(night-run): 巡检 <时间>）并 push origin night/2026-11-28。
```

提示词里的要点与 `HANDOFF.md` §6 是同一套规则的两种表述。改规则时两边一起改。

## D. 源机器上踩过的坑

1. **权限模式**。见 §B4。这是整条流水线能否无人值守的前提，比其他任何一条都重要。
2. **定时任务的参数限制**。「每 N 分钟」写法（`intervalUnit` + `interval`）在本环境必须无限循环，不能限定次数。所以改用整点 cron 加 `maxRuns`，让任务到点自然结束，不依赖它自己记得停。
3. **CI 的三处问题**，都因为 CI 从未真正跑起来而没暴露：
   - 依赖清单缺 `openpyxl`。`.github/workflows/ci.yml` 的 `pip install` 一行没有它，而 `ipo_eval_lab/ingest/` 要用。未修，等拍板。
   - 门禁 4 不可复现（已修，提交 `672ef20`）。`scripts/cut_positioning_sources.py --check` 原先在任何非生成日、任何非 Windows 系统上必红：`extracted_at` 写当天日期；`source_ref` 用系统路径分隔符，而已入库的 YAML 生成于 Windows。只改了检查口径与生成器输出格式，`rulebook/` 未动。
   - 远端 4 次运行都是 0 个 job。不是测试挂了，是 Actions 没跑起来，原因要登录 GitHub 看。
4. **`pymupdf` 很重**。CI 里没有版本上限，装到的 2.2 连带 onnxruntime、numpy 等约 10 个包。正文提取结果与已入库的逐字一致，所以没有换版本。
5. **取消之前先看一眼对方的状态**。22:30 战略窗口按「迁往另一台机器」的决定取消了 N1 执行窗口，当时以为它还卡着；其实它已经写完脚本和测试、正在跑第一次完整十步门禁，离收工只差自述和账本。好在产出完整，审一遍后达标，验收时只改了一处（守卫读 git 失败时原先会静默放行，改成失败即红）。
6. **Flash 执行窗口的首张工单表现可靠**。它按协议走完了全程：读三份文档、红线自检、发现账本被别人改过于是重读并以事实更正、带路径提交并推送、TDD 先红后绿、自己解决防漂移测试的误报。从开工到全绿约 5 分钟。这是后续工单继续交给它的依据。
7. **两个角色共用一个工作树和暂存区**。提交必须带路径，否则一方的提交会把另一方改到一半的文件卷进去。写在 `HANDOFF.md` §2。
8. **标准库 `trace` 不好用来做覆盖率**。它的输出里行首数字是执行次数、以 `>>>>>>` 开头的行是未覆盖，且个别被测调用的模块不会被记录。N3 若没有 `coverage` 包，只能拿它出粗基线。
9. **防漂移测试会扫整份源码**。`verify_repo.py` 里除步骤定义外不要写 `scripts/x.py` 字样，连文档字符串都不行。
10. **`CreateSession` 开出的会话被强制 `build` 模式**（宿主安全设计，代码级写死，任何配置无效；「新会话默认权限档」设置对它不生效）。根治＝执行窗口改子代理派发（§B4），此坑 2026-11-29 起在协议里关闭。另一个相关事实：**定时任务绑定在创建它的会话上**，沿用该会话的权限模式与模型、提示词作为新一轮对话投递（创建者忙时排队）——所以巡检既不卡审批也不新开窗口，源机探测实测确认。
11. **项目级代理定义里的 `permissionMode` 会被宿主忽略**（只有用户级定义的才参与解析）。授权只能来自用户为战略窗口选的模式——克隆下来的仓库不能给自己放权，这是对的设计；`night-executor` 因此不带 permissionMode，靠战略窗口的 guarded+。
12. **代理定义在每轮对话开始时扫描**：新增或修改 `.zcode/agents/*.md` 后，要等战略窗口的下一轮才可用（源机实测：写入后同轮不可见、下一轮出现）。

## E. 早上验收清单

1. 看 `STATE.md` 的工单队列和「待拍板」。
2. `git log --oneline master..night/2026-11-28`，按工单号逐个审提交。巡检只做机械验收，每张 `accepted` 的工单值得你自己复跑一遍它的验收条目。
3. N4 的两份审计报告在 `results/night-run/`，没入库，等你过目后再决定是否提交。
4. W1 的 ADR 草稿（`docs/adr/0014-narrative-validation.md`）有 Q1~Q4 四个决策点等你拍板，拍完再决定技能封装怎么做。
5. 收尾：合并 `night/` 分支到 master 由你来做。`.gitignore` 的企业数据护栏在 night 分支上，切回 master 而不合并，护栏就没了。

## F. 叫停与恢复

- **叫停**：在 `.scratch/night-run/` 下新建一个名为 `HALT` 的文件，下一轮巡检起不再派发。要彻底停，再到自动化页面把巡检任务删掉。
- **恢复**：删掉 `HALT`，把卡住的工单在 `STATE.md` 里改回 `queued`，再按 §B5 从第 3 步起做。
- **工作树脏了、出现红线违规、执行窗口起不来**：巡检都会在账本记 `needs-user` 然后自己暂停，不会自行清理或补救。

## G. 状态（2026-11-29 01:30 更新）

- **`night/2026-11-28` 由另一台机器在跑**：N1~N3 已验收（N2 补 CONTEXT 对账勘误、N3 增 54 测覆盖率三模块 27/65/69→99/98/74），N4 在途，W1 queued。本机（源机）不再往该分支推。
- **根治改动在分支 [`night-run/subagent-dispatch`](https://github.com/Tian-Zhen-Yin/ipo-eval-lab/tree/night-run/subagent-dispatch)**：`.zcode/agents/night-executor.md` + HANDOFF / PLAYBOOK / STATE 修订。在跑流水线的那台机器上执行 `git fetch && git merge origin/night-run/subagent-dispatch && git push` 即可收编；巡检下一轮读到新 HANDOFF 自动按新 §8 派子代理。合并时 STATE.md 事件日志尾部两边各有追加，冲突就两边都保留。
- 本机工作树停在 `night-run/subagent-dispatch`；master 未动。

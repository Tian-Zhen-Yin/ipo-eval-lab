# CONTEXT：ipo-eval-lab

> 本项目**决策与契约的单一入口**。
> **v0.2（2026-11-10）**：按 [设计 0001](docs/design/0001-top-down-redesign.md)（P1~P8 拍板）整体替换 v0.1；v0.1 已冻结于 git tag `context-v0.1`（该 tag 未在本仓库创建，2026-11-28 核实）。HANDOFF.md 已删除（吸收完毕）。

## 1. 项目定位与边界

| # | 决策 | 内容 |
|---|------|------|
| D1 | 定位 | 本地个人实验项目。2026-11-20 修订：企业**真实数据**经标准模板 Excel 接入进入范围（代跑起步，[ADR-0013](docs/adr/0013-enterprise-data-ingestion.md)）；采集/多租户/SaaS 仍不在范围 |
| D2 | 技术栈 | Python：pydantic 契约 + YAML 规则库 + CLI；代码不复用 midas，只复用设计语义 |
| D3 | AI 接入 | 项目内零 AI 依赖。引擎输出结构化结果 JSON；第四层叙述报告由外部 agent 读 JSON 生成，LLM 只叙述、不碰计算 |
| D4 | 标准校准 | 权威源链：**法规原文（authority）→ 规则库 YAML（校准）→ midas 快照（trace）**；上市标准套为一等公民（group/branch 层级）。2026-11-10 修订：校准 = AI 辅助提取 + 三道异构闸门 + 人工签核（[ADR-0005](docs/adr/0005-ai-assisted-calibration.md) / [设计 0003](docs/design/0003-calibration-pipeline.md)） |
| D5 | 测评链 | 复用 midas 责任链模式：Init→Calc→Fetch→Result 四节点 + Context 有序遍历；公式语义对齐 `FormulaFactory` |
| D6 | 结果分析 | 四层：①差距画像（含 window_roll 情景）②路径（hard gate → 帕累托）③归因（可核验性 × 实质障碍，正交）→ 前三层纯规则；④叙述报告（agent，带免责与禁令） |
| D7 | 系统架构与阶段 | 三域八模块（离线规则生产 M1~M2 / 在线测评 M3~M5 / 出口交互 M6~M7，可选 M8 midas 桥）；单向数据流，`rulebook/` YAML 唯一权威源。伞形路线 设计 0004→0005→0006 已走完：**设计收官（2026-11-10）**，实现期按 A6 顺序启动（时点随 #7 拍板）。**收官 tag：`design-complete`**（落在评审处置提交 `85a1f3f` 之后；该 tag 未在本仓库创建，2026-11-28 核实）。见 [设计 0004](docs/design/0004-system-architecture.md) |

## 2. 决策历史

### 2.1 v0.1 决策的处置

| # | v0.1 决策 | 处置 | 落点 |
|---|---|---|---|
| R1 | L4 契约边界 | 保留；narrative_handoff 扩充 disclaimers/forbidden_claims | 本版 §3 |
| R2 | facts 双层 | 保留 + 修订（measures[] / 五态 / drivers[] / nature） | [ADR-0001 Amendment 1](docs/adr/0001-facts-layer-granularity.md) |
| R3 | 三态 | **推翻 → 五态**（动机：修复 midas `null→0` 与无 `not_applicable` 的语义合流，`ResultEvalServiceImpl.java:149`；**非**推翻其"100 分门"布尔形状——勘误见 [0002 文末](docs/reviews/0002-professional-gap-audit.md)） | [ADR-0003](docs/adr/0003-metrics-and-five-states.md) |
| R4 | diff/gap_ratio | 部分保留：数值项保留；计数/布尔分列；禁跨项聚合 | ADR-0003 |
| F5 | eta 口径 | **关闭**（差距画像 + 情景推演） | [ADR-0004](docs/adr/0004-gap-profile-and-scenarios.md) |
| F6 | distance 度量 | **关闭**（帕累托四轴替代单标量） | ADR-0004 |
| #6 | 维度评分 | **反转**（原「关闭·删除计分」）→ **部分恢复**：恢复量化展示，形态 = **进度 + 覆盖率**双指标；**不恢复总分 / 维度分聚合**；判定与展示分离 | [ADR-0007](docs/adr/0007-progress-and-coverage-metrics.md) |

### 2.2 本轮拍板（2026-11-10，全部按推荐）

| # | 内容 |
|---|---|
| P1 | item 宇宙按**条件型**重建（24 种：21 定量 + 3 定性），`check01~61` 降为 alias |
| P2 | 固定三段树（AND(发行条件, 板块定位, OR(套))），不建通用表达式引擎 |
| P3 | judgment 项：不进层② hard gate，但计入套终态 indeterminate，输出 pending_evidence |
| P4 | 套级时间区间仅对无 act/adjust 阻塞叶的套给，一律 is_forecast |
| P5 | 种子数据修正（185/64/234/63；非笛卡尔积；红筹/表决权专套真实存在）接受为记录 |
| P6 | ADR 编号：0002 套建模 / 0003 口径与五态 / 0004 差距画像 |
| P7 | 套内 OR 建模：group（官方套）+ branch（支路）+ clause logic + 共享条文不变量 |
| P8 | window_roll 情景进 v1（进入年所需值，确定性、零增长率假设） |

### 2.3 校准管线拍板（2026-11-10，R1~R11 全部按推荐）

「同模型三次投票」重构为**三道异构闸门**（L0 确定性 / L1 提取+锚点 / L2 回译）+ L3 快照对照 + 两级入库（机器 → 候选库；人工签核 → 正式库）；item 级隔离不中止批次；置信度由可验证事实合成并在黄金集上校准。方案：[设计 0003](docs/design/0003-calibration-pipeline.md)；决策：[ADR-0005](docs/adr/0005-ai-assisted-calibration.md)。

### 2.4 系统架构拍板（2026-11-10，A1~A6 全部按推荐）

三域八模块（离线规则生产 / 在线测评 / 出口交互，可选 M8 midas 桥）；层①②③ = 引擎内置后置阶段；CLI v1 三命令（lint / calibrate / eval）；输出单文件 result.json（narrative_handoff 内嵌）；M8 桥 v1 缓办；实现期顺序 M3 → M4/M5 → M1 全量 → 边界族回归 →（可选）M8（启动待收官，与 #7 一并）。方案：[设计 0004](docs/design/0004-system-architecture.md)。

### 2.5 引擎运行时与公式语义拍板（2026-11-10，E1~E8 全部按推荐；E9 见 §2.8）

五节点责任链（Init/Fetch/Calc/Fold/Result；facts 在 Fold 出口冻结；Fetch 先于 Calc）；窗口 token 单点解析（不足/断年→indeterminate 不缩窗、stub 不进窗口、与 L2 渲染器同源）；缺数三原则（叶级隔离 / 无静默回退 null 永不进比较 / 审计覆盖降级）+ measures 逐年孰低（扣非缺→整叶 indeterminate）；六量词公式表 + 差距三分列；折叠 **Kleene 双规则（勘误 0001 §2.3「同规则」表述）**；帕累托算全部适用套、推荐 = 前沿 ∩ 过闸套；window_roll 分量词公式 + 风险倍数 k 配置（缺省 2）、growth 两点情景（**ADR-0004 残点关闭**）；整数元 + float64 无 ε。方案：[设计 0005](docs/design/0005-engine-runtime-and-formula-semantics.md)；决策：[ADR-0006](docs/adr/0006-engine-runtime-and-formula-semantics.md)。**E9（进度与覆盖率，第六个语义单点）见 §2.8 / [ADR-0007](docs/adr/0007-progress-and-coverage-metrics.md)。**

### 2.6 mock 数据契约拍板（2026-11-10，F1~F6 全部按推荐）——**系统设计收官**

单文件 profile.json（statements 内嵌，整数元）+ expected golden（只锁语义敏感点、绑 rulebook_version）；字段全集覆盖 7 metric 与 24 条件型；勾稽七条映射进 fixtures loader（引擎与测试共用），⑥ 区间参数化（净利 (−90%, +300%)）；±ε 边界族 + knockout 缺数族测试期动态生成；v1 清单 = base_co_2029 + qualified_audit + 两生成器族。0001 附录 A 两处矛盾处置（研发 7000 万实算 4.375%、净利区间放宽，勘误注二）。**伞形三步（0004 A1~A6 / 0005 E1~E9 / 0006 F1~F6）决策全部拍板、0004 §2 映射表全覆盖——设计阶段收官，进入实现期（A6 顺序，启动时点随 #7 拍板）。**方案：[设计 0006](docs/design/0006-mock-data-contract.md)。

### 2.7 工程细节拍板（2026-11-10，E1~E5 全部按推荐）——**实现期启动**

Python 3.10（保持兼容）；不引入 uv；CLI 保持 `-m` 模块调用；pytest 根目录 `tests/`；`results/` 不入 git。**实现期按 A6 顺序即刻启动：M3 fixtures → M4/M5 引擎（样板套端到端）→ M1 校准管线跑全量 43 套 → 边界族回归**。方案：[设计 0008](docs/design/0008-engineering-details.md)。

### 2.8 进度与覆盖率拍板（2026-11-10，E9 / P1~P6 全部按推荐）——**首次反转已拍板决策**

用户复盘时提出：全删量化指标使页面只剩文字判断，体验偏弱；midas 的「100 分才算通过」是对的，但**不同项的权重应该不一样，而权重没有可参考的数据来源**。

**处置**：不引入权重表——权重进判定是改法律语义（「均须满足」变「加权满足」），进展示是无来源装饰（不可复算、变化不可预测 → 退化为心情件）。故**恢复量化展示但换构造**：形态 = **进度 + 覆盖率**双指标，判定与展示分离。

| 项 | 拍板 |
|---|---|
| **P1** | 恢复量化指标，形态 = 进度 + 覆盖率（**必须成对**，单出进度无法区分「接近达标」与「大部分没数据」） |
| **P2** | 套级聚合 **min**——与 Kleene AND 同源，`progress = 100% ⟺ 套 met`；分数即卡点差距，不被易过项稀释、不随已过项波动（均值门也不破，四病在门内数字：不指路 / 稀释 / 假涨 / null 定价，见 [ADR-0007](docs/adr/0007-progress-and-coverage-metrics.md)） |
| **P3** | **不恢复总分**；维度仅作 UI 分组展示，不聚合、不进判定、不进 narrative |
| **P4** | **不引入权重表**（论证见上） |
| **P5** | 补**次弱约束**——min 的颗粒度补强，回答「补完这个下一个是谁」 |
| **P6** | `coverage < 100%` **硬禁**「可达标 / 预计能过」表述，进度限定为「已评估部分」 |

**反转记录**：#6「维度评分·关闭（删除计分）」→ 部分恢复（**不恢复总分**；#6 原判据「避免恢复 midas 式总分」仍成立）；设计 0001 A5 同。**midas 的「100 才通过」本身被保留**——它是 AND 约束的正确表达，问题从来不在那道门，而在门旁挂的那个数。

落点：[ADR-0007](docs/adr/0007-progress-and-coverage-metrics.md)（决策） / [设计 0005 §5.2](docs/design/0005-engine-runtime-and-formula-semantics.md)（**第六个语义单点**：进度与覆盖率） / [设计 0004 §6.1](docs/design/0004-system-architecture.md)（出口字段） / [设计 0006 §6.1](docs/design/0006-mock-data-contract.md)（golden 期望值） / [设计 0007 §3.1](docs/design/0007-ui-prototype.md)（视觉规范）。

## 3. 契约 v0.2 骨架

> 字段级全集以 [设计 0001](docs/design/0001-top-down-redesign.md) §1~§5 为底稿；实现时由 pydantic 固化。本文记顶层结构与关键变更。

### 3.1 顶层

```
run       # 坐标：(E, as_of_date, report_period{fiscal_years, stub?, audit_status,
          #   audit_opinion}, applicant_profile, target) + applied_rule_versions[]
facts     # metric_definitions(最小) / drivers[] / items[] / checks[] / sets[](group+branch)
layers    # gap（差距画像 + scenario：growth / window_roll）
          #   每套含 progress / coverage / binding_clause_id / next_binding_clause_id
          # path（hard gate → 帕累托四轴） / attribution（verifiability × substantive_obstacle）
narrative_handoff  # units[] + citation_index + disclaimers[] + forbidden_claims[]
```

### 3.2 关键变更 vs v0.1

| 对象 | v0.1 | v0.2 |
|---|---|---|
| run 坐标 | company/report_period 占位 | as_of_date + 审计口径四字段 + applicant_profile + applied_rule_versions[] |
| items | check01~61 单值 measurement | 按条件型重建；measures[]（扣非 × 审计，默认归母）；nature × basis 判定矩阵；lever / driver_ids |
| checks | 三态、单 op | 五态；scope ∈ {issuance, positioning, set}；量词六值；差距三分列（diff / required_delta / required_action） |
| sets | 64 组合平铺 | group（官方套 43）+ branch（支路，挂 set_id）；applicability 谓词（等值/枚举/in_list）；删 pass_ratio |
| layers.gap | eta 单点年数 | 差距画像 + scenario（growth 区间 / window_roll 进入年所需值） |
| **layers.gap.sets[]** | （无量化展示） | **每套增 progress（0~100, min 聚合）/ coverage（0~100）/ binding_clause_id / next_binding_clause_id**——恢复量化展示但**不恢复总分**；判定与展示分离，跨套排序不合法 |
| layers.path | distance 单标量排序 | hard gate 筛选 → 帕累托四轴（含 data_uncertainty）；recommendation/alternatives/excluded |
| layers.attribution | cause 单字段 | verifiability × substantive_obstacle 正交 |
| narrative | 无免责 | disclaimers[]（含三条固定边界）+ forbidden_claims[] |

### 3.3 契约不变量（v0.2）

1. 引用完整：check.item_id ∈ items；check.set_id ∈ sets；set 成员 ⊆ items。
2. 计数守恒：五态计数之和 == 适用项数（not_applicable 单列，不计入分母）。
3. not_met 数值叶必有 diff/gap_ratio 与非空 evidence；计数叶用 required_delta；布尔叶用 required_action。
4. 各层只存 id 引用；层内不得出现 measurement 值。
5. narrative 数字必带 refs。
6. 同 group_no 各 branch 必须共享公共条文（违者为转写噪音旗标，交校准 #5）。
7. nature=judgment 的 check 状态只能为 needs_review（永不 met），且带 pending_evidence。
8. grow 项必须映射到已存在 driver；套级时间区间仅当套内无 act/adjust 阻塞叶。
9. window_roll 的 required_entering_year_value 必须可由「阈值 − 窗口剩余年值合计」复算。
10. **量化指标（E9）**：progress 与 coverage 必须成对出现；`progress = 100 ⟺ 套 met`（无未定义叶时）；未定义叶（indeterminate / needs_review）**不进 progress 聚合、只进 coverage 分母**；coverage < 100 时输出侧禁用「可达标」类表述；progress **不进 narrative**；**不引入权重表**。

约定：百分比存小数；金额存元；实测与阈值同量纲（`suffix` 仅展示）。

## 4. 种子数据（2026-11-09 快照，全量复核修正）

| 对象 | 数量 | 说明 |
|---|---|---|
| 规则原文条文 | 185 | `mt_ipo_listing_standard` |
| 套条目 | 64 | 含 21 处「或」支路拆行 |
| **官方套（group）** | **43**（沪深同文合并 34） | 归组与证据：[calibration/0001](docs/calibration/0001-set-inventory.md) |
| 阈值 | 234 | op/format 码值映射待校准 |
| 规则包 | 63 | midas standardId（非套，仅 trace） |
| UI 测评项 | 61 | 32 项底稿自填；重建后降为 alias |
| 条文条件型 | 24 | 21 定量 + 3 定性（item 宇宙依据） |

已知校准发现：主板 sort3「市值≥350亿」为笔误（应为 50亿）；快照反映 2026-04 修订后规则；~~科创板/创业板表决权差异门槛疑为旧值~~（**2026-11-12 原文实证撤销**：各板块原文分档本就不同——主板 200/100 亿、科创创 100/50 亿，非旧值残留，见 calibration/0001 §3-3）；**2026-11-12 增**：6 套无法用现有 schema 表达——其中「红筹研发阶段不适用营收快速增长」是**法定豁免**（落 `Clause.exemptions`，[ADR-0008](docs/adr/0008-exemption-semantics.md)），创业板/科创板「已在境外上市红筹」**原文无对应条款**（midas 存量冗余 vs 另有出处未定 → 走 [ADR-0009](docs/adr/0009-signoff-tiering-and-two-stage-ingestion.md) B 档套级裁定，不建模、不擅自删套）。

## 5. 未决问题

> 阶段注记（2026-11-10 更新）：**系统设计已收官**——伞形三步（设计 0004 A1~A6 / 0005 E1~E9 / 0006 F1~F6）全部拍板，0004 §2 模块↔设计映射表全覆盖。**收官 tag：`design-complete`**（该 tag 未在本仓库创建，2026-11-28 核实）。实现期按 A6 顺序启动（M3 fixtures → M4/M5 引擎 → M1 全量 43 套 → 边界族回归），启动时点随 #7 拍板确认；#3 的 trace_check / 全量铺开、#5 的管线实现均属实现期工作。
>
> **M3 已落地（2026-11-11，`edd47de` + 生成器族补齐）**：fixtures loader（勾稽①~⑥ + 跨表同源断言，**#9-V11 就此关闭**）+ 甲公司 / qualified_audit 样本 + golden（含 E9 期望值，另有 golden↔规则库实物 ID 守卫测试）+ ±ε 边界族 / knockout 缺数族两生成器（F5/F6：读规则库阈值动态生成；数值改动沿勾稽网络传播保持变体可加载；latest 量词用全序列等比缩放保同比轨迹——直改单年会让 thr 距 base 较远的叶撞穿 ⑥ 区间，如 rev_latest 6.8 亿→1 亿）。M3 域测试 38 绿。下一步 M4/M5 样板套端到端，首个回归用例 = 甲公司自检链（golden 的 key_checks / progress / window_roll）。
>
> 样本展示名（2026-11-11 拍板）：base_co_2029 的 `display_name` 取 raw 演示主体「**农业创新科技有限公司**」（ADS 快照 + 预置 xlsx 演示数据的正主；用户拍板）。**只借名、不借数**——profile 数字仍是设计 0006 §5 定稿剧情表（盈利、净利 −80% 下滑），与 ADS 中该主体的真实造数（亏损画像）无关；`company_id` / 目录名不动（F6 清单）。文档叙事代号「甲公司」继续指代该基准样本。
>
> **现状注记（2026-11-28 夜间对账）**：实现期主体已全部落地——M1~M7 实现完成（M8 仍缓；依据 = [设计 0004](docs/design/0004-system-architecture.md) §2 状态对账（2026-11-13）逐行「实现完成」）；M-UI（[ADR-0012](docs/adr/0012-ui-webapp-form.md)，`ipo_eval_lab/webui.py` + `ui/app/`）已落地；企业数据接入（[ADR-0013](docs/adr/0013-enterprise-data-ingestion.md) 修订 1（2026-11-21），`ipo_eval_lab/ingest/`）已落地。本日对账另将 #3 / #5 / #9 遗留项逐条核实关闭（核实命令与输出见 `.scratch/night-run/reports/N2.md`）。

| 编号 | 内容 | 状态 |
|---|---|---|
| #2 | mock 数据契约 CompanyProfile 字段全集 | **关闭**（[设计 0006](docs/design/0006-mock-data-contract.md) F1~F6 拍板 2026-11-10 全部按推荐；0001 附录 A 两处矛盾已处置（研发 7000 万实算 4.375%、净利区间放宽）；甲公司定稿数值表（0006 §5）为全链回归基准） |
| #3 | 规则库 YAML schema | **关闭（2026-11-28 核实：末项 trace_check 落地，见行尾）**（[设计 0002](docs/design/0002-rulebook-yaml-schema.md) R1~R6 已按推荐拍板；已落地：pydantic 模型+loader+CLI——加载期 lint L1~L6 即 [设计 0003](docs/design/0003-calibration-pipeline.md) L0 闸门的运行时形态，`_meta/metrics/items` 全量、法条样板×3、样板套×2（branch 择一 / clause any collapse），12 测试绿；**2026-11-12 增 ADR-0008 豁免语义**（`Clause.exemptions` + `ApplicantProfile` 两个主体侧事实字段，schema/引擎/17 条回归全绿）；全量铺开已完成——正式库 28 group / 109 条款由 `export-official` 产出、strict 加载 0 错 0 警（2026-11-12 P5，见 #5）；`trace_check.py`（L7 叶级 trace 对拍工具）已落地并入 ci.yml 门禁（2026-11-28 核实：提交 `7aca6b4`、`.github/workflows/ci.yml:75`，设计 0002 §6 步骤 3 收官）——本项全部关闭） |
| #4 | 公式引擎边界语义（对齐 `FormulaFactory`） | **关闭**（[设计 0005](docs/design/0005-engine-runtime-and-formula-semantics.md) E1~E9 拍板 2026-11-10 全部按推荐；[ADR-0006](docs/adr/0006-engine-runtime-and-formula-semantics.md) + [ADR-0007](docs/adr/0007-progress-and-coverage-metrics.md)）。G-B 兑现：窗口 / 缺数 / 量词 / 折叠语义全部单点；0001 §2.3 已加勘误注——折叠 Kleene 双规则；**E9 增进度与覆盖率第六个语义单点**） |
| #5 | 校准工作流 | **实现落地（2026-11-12）**：管线骨架 + 三批提取已跑通——候选 133 条 / L0·L1b 100% / L2 100% / 覆盖 37/43 官方套。**人工签核链路已实装**（[ADR-0009](docs/adr/0009-signoff-tiering-and-two-stage-ingestion.md)）：A 档（闸门红/midas 差异）46 条必核 + C 档（两闸皆绿）87 条抽检 20%＝17 条待签、70 条自动免签留档 + **B 档套级裁定 10 项**（创业板/科创板 `redchip_listed` 无法律锚点 ×4 ＋ 红筹豁免/增长认定未编码项 ×6）。**签核待办已清零（2026-11-12）**：A 46/C 17 全通过、套级裁定 10 项全落定（4 rejected + 6 amended），签核记录 73 条 append-only 入 git。签核记录 append-only（改判留痕），**未签核条款一律不进正式库、条款未签完的套整个不导出**（打回亦阻断）。CLI：`signoff` / `sign` / `adjudicate` / `signoff-status` / `digest`（pending 三方对照审阅摘要）/ `export-official`。**2026-11-12 增 [ADR-0010](docs/adr/0010-caliber-render-scope-and-l2-equivalence-premise.md)**：查实口径作用域有**规则级（释义条）+ 节级（「本节所称 X」）**两级，L2 判定模型此前按「本条自足」判，把有依据的口径后缀误判成「来源外补充」——8 条复判 `partial`→`yes`（附查证依据），并新增 `caliber_index.py` 机械提取两级口径定义喂给判定模型；同时确认 midas 快照 `gt` 与缺叶处**候选正确、快照不精确**（38 条 structure_diff 据此签署）。底稿：calibration/0001、calibration/0002；待核：码值映射、法条来源（**已核销 2026-11-28**：提交 `f40698a`「码值映射+法条来源审计机器化（#5 遗留待核项关闭）」；`scripts/audit_midas_code_mapping.py` 只读复跑 exit 0）；注记 **G-C** 红筹「市值」叶 mock 无数据源→indeterminate、**G-D** IPO-41~61 板块匹配 21 套→段②逐套映射。**正式库已产出（2026-11-12 P5 收官）**：`export-official` 导出 **28 group / 109 条款 / 11 文件**（含 70 条免签凭据可审计），strict 加载 0 错 0 警；样板套迁 `tests/fixtures/rulebook/sets/`（夹具与正式库分离，引擎机制测试用样板、正式库有独立 e2e 回归）。**底稿 0002 问题二/三已落地（P5b）**：豁免编入 21 条增长认定条款 `Clause.exemptions`（company_stage in_list）；增长第三路径新增 item `rev_cagr_gt_peer_avg` + metric `rev_cagr_vs_peer`（mock 契约 F7）+ 六套第三支路（100亿套 b3 / 50亿套 b2，固定条件上移 shared）；修复豁免在生产链路静默失效的 bug（`profile_exemption_attrs` 只接 ApplicantProfile 而链路传 CompanyProfile）。**golden 对账完成（P5c）**：六套支路期望更新（2→3 / 1→2）、两项 gap 销项、midas 差异清单 23 条入 `calibration/midas-diff-report.md`（含 snapshot_only 6 条——4 条 rejected 存量行 + 2 条特殊红筹非套行，L3 补盲区）；遗留单独立项：正式库 branch aliases.midas（IPO-xx 溯源桥接，IPO-62/63 与快照冲突待裁定）——**已关闭（2026-11-28 核实）**：桥接提交 `2173b9e`（41 branch 挂 42 midas 别名入正式库，`scripts/bridge_midas_aliases.py --check` 绿、ci.yml:72 门禁内）；IPO-62/63 冲突经 2026-11-13 事实核对了结——`scripts/bridge_midas_aliases.py` 头注：「四方（Excel/快照/法条/正式库）一致，无快照滞后；前期『快照缺行』判断系误读」。**全量 2221 条消费范围已拍板（2026-11-13，方案 B「按需消费·三段收口」，[ADR-0011](docs/adr/0011-pipeline-consumption-scope.md)）**：管线只吃引擎有消费方的条款——段③已闭环、段②=G-D 21 套映射（数天）、段①=新引证监会《注册管理办法》精选数十条（1~2 周）；退市/信披/上市后治理约 1800 条按封边清单明文不进管线（无引擎消费方+超需求边界+抽检机制在数千条规模下失效）。M1 终点线就此清晰。**段② G-D 已落地（2026-11-13，[底稿0003](docs/calibration/0003-positioning-mapping.md)，3fcef3b）**：5 份定位法律源采购+数值实证零差异（midas 8000万/7项/25%=指引第四次修正版逐字一致），4 部新法入原文库/法条库，midas 21 套归位 4 个 positioning group（19 条款全签导出），引擎段②真实折叠（硬筛 not_in/跨类型适用/板块 AND①②③）；M1 剩段① issuance（《注册管理办法》入库）。**M1 三段收口完成（2026-11-13，段① commit 91ac58d）**：205号令入库（第十~十三条定性族，midas IPO-40 锚点）+ 五部规则 3.1.1/2.1.1/2.1.2 首条数值档（已在库，midas IPO-37/38/39 锚点）→ issuance 4 组 23 条款全签导出，fold 三分接段①；北交所 midas 漏项补齐（挂牌12月/100万股/100人/200股东/净资产）；**段③ 28套109条款 + 段② 4组19条款 + 段① 4组23条款 = M1 三段全部就位**（328 passed）|
| #7 | 工程细节（Python 3.12 / uv / CLI / pytest） | **关闭**（[设计 0008](docs/design/0008-engineering-details.md) E1~E5 拍板 2026-11-10 全部按推荐：Python 3.10 / 不引入 uv / `-m` CLI / 根目录 tests / results 不入 git；实现期按 A6 顺序即刻启动） |
| #8 | agent 技能：IPO 评测技能封装（v0 手册模式→v1 CLI 薄封装，S1~S4 草案 2026-11-10） | **搁置**（用户指示；实现期随引擎再启）。2026-11-28：用户同意 W1 进周末，夜间只出方案与校验器草稿，技能封装待拍板 |
| #9 | 评审 0004 的 P2 缺口（V6~V17）待实现期消化 | **全部关闭（2026-11-28 核实：末项 trace_check.py 已落地并入 ci.yml 门禁——提交 `7aca6b4`、`ci.yml:75`，挂 #3；其余各项 2026-11-13 文档对账逐项核实，依据=代码实测非记忆）**：~~V6 as_of 生效过滤~~（**引擎侧早已关闭**：`engine/asof.py` 单点 + `runner.py` 接线，文件头自注「关闭 #9-V6」；早前「loader 缺参数」的表述是误判——设计本意就是引擎侧视图非 loader 职责）；~~V7 同行比 item~~（P5b 新增 `rev_cagr_gt_peer_avg`，check07 挂载）；~~V8 原文库~~（`rulebook/source_texts/` 5 文件 2221 条，设计 0009）；~~V9 勾稽② 净利润总额起算 / V10 total_shares_after_ipo~~（`b00abde`）；~~V11 净资产跨表一致~~（M3 勾稽③断言）；~~V12 run 级 vs 逐年审计~~（**已按「逐年最差值派生」实现**：run.report_period.audit_opinion 聚合最差意见，`test_run_qualified_variant_aggregates_worst_opinion` 钉着；设计 0001 §1.1 字段说明随下次契约文档改动补注，非语义待办）；~~V13 未审计样本~~（`fixtures/companies/unaudited_2023/` + 3 测试文件）；~~V14 M2 状态拆分~~（本表 #3 行与设计 0004 §2 已按「schema 定稿 + 数据已铺开」更新，诉求消解）；~~V15 pyproject pytest 移 dev~~（作废：根目录无 pyproject.toml，无从谈起）；~~V16 target 语义~~（**已全闭（2026-11-13，M-UI 阶段2，f907ccc）**：新建页套卡由 /api/rulebook 28 套真数据驱动，「仅铺沪主板」占位删除；引擎侧「缺省=全部适用套」语义不变）；~~V17 UI 筛选粒度~~（**已全闭（2026-11-13，M-UI 阶段3）**：指标列表五态筛选 + 「任一列命中/全部列命中」跨列口径切换；筛选是视图参数≠契约五态） |

## 6. 参考锚点

- 设计底稿（v0.2 契约来源）：[docs/design/0001-top-down-redesign.md](docs/design/0001-top-down-redesign.md)；规则库 schema（#3）：[docs/design/0002-rulebook-yaml-schema.md](docs/design/0002-rulebook-yaml-schema.md)；校准管线（#5）：[docs/design/0003-calibration-pipeline.md](docs/design/0003-calibration-pipeline.md)；系统总体架构（A1~A6 拍板）：[docs/design/0004-system-architecture.md](docs/design/0004-system-architecture.md)；引擎运行时与公式语义（#4 已关闭，E1~E9 拍板）：[docs/design/0005-engine-runtime-and-formula-semantics.md](docs/design/0005-engine-runtime-and-formula-semantics.md)；mock 数据契约（#2 已关闭，F1~F6 拍板）：[docs/design/0006-mock-data-contract.md](docs/design/0006-mock-data-contract.md)；工程细节（#7 已关闭，E1~E5 拍板）：[docs/design/0008-engineering-details.md](docs/design/0008-engineering-details.md)；交互原型（UI v0.5，P1~P4 拍板 2026-11-10；v0.5 增量化指标视觉规范 / E9）：[docs/design/0007-ui-prototype.md](docs/design/0007-ui-prototype.md) / [ui/prototype.html](ui/prototype.html)；前端实现布局与 API 契约（M-UI，P1~P3 拍板 2026-11-13）：[docs/design/0010-ui-implementation.md](docs/design/0010-ui-implementation.md) / 真实数据版 [ui/app/](ui/app/)（`python -m ipo_eval_lab.webui` 启动，本地轻服务）
- 套归组与校准底稿：[docs/calibration/0001-set-inventory.md](docs/calibration/0001-set-inventory.md)；套级裁定底稿（10 项 B 档 → 3 个法律问题，**已全部拍板并落地**——问题一 rejected×4 / 问题二·三 P5b 编码入正式库）：[docs/calibration/0002-adjudication-brief.md](docs/calibration/0002-adjudication-brief.md)
- 可交付演示页（2026-11-12）：[docs/demo/roadshow.html](docs/demo/roadshow.html)（全流程路演·单文件零依赖；数据快照 = 当日三次真实 eval run，含三变体交互对照）
- 评审：[0001 F5-R](docs/reviews/0001-gap-layer-design-review.md) / [0002 专业审计](docs/reviews/0002-professional-gap-audit.md) / [0003 需求评估](docs/reviews/0003-requirement-assessment.md) / [0004 系统整体设计复核](docs/reviews/0004-system-design-review.md)（P0×1 CAGR 公式方向——已修 + ADR-0006 勘误；P1×4 已修：`_meta` 形态 / 甲公司数值收敛 / UI 影子规则库 / 归因 5×3；P2×4 转 #9）/ [0005 交互原型专业性复核](docs/reviews/0005-ui-interaction-professional-review.md)（P0×1 板块定位「业务判不了 vs 工程没做」混同——已修并新增 `.pill-e` 工程态；P1×6 + P2×7 + P3×3，其中 10 项可执行改进已在 UI v0.4 全部落地；**P9 = A，2026-11-11**：U4 result.json 下载按钮连同「导出叙述 handoff」经拍板撤销移除——工程演示不进用户故事，UI v0.5.1；尾项 3 条转实现期）
- ADR：[0001 facts 双层](docs/adr/0001-facts-layer-granularity.md) / [0002 套建模](docs/adr/0002-set-modeling-three-segments.md) / [0003 口径与五态](docs/adr/0003-metrics-and-five-states.md) / [0004 差距画像](docs/adr/0004-gap-profile-and-scenarios.md) / [0005 AI 辅助校准](docs/adr/0005-ai-assisted-calibration.md) / [0006 引擎运行时与公式语义](docs/adr/0006-engine-runtime-and-formula-semantics.md) / [0007 进度与覆盖率双指标](docs/adr/0007-progress-and-coverage-metrics.md)（**反转 #6 / 0001 A5**：恢复量化展示 = 进度 + 覆盖率双指标，min 聚合与 AND 判定同源，无权重表，判定与展示分离） / [0008 豁免语义](docs/adr/0008-exemption-semantics.md)（条文级法定豁免：`Clause.exemptions`；`not_applicable` 由 ADR-0003 定义但本 ADR 才给出产生路径） / [0009 签核分层与两级入库边界](docs/adr/0009-signoff-tiering-and-two-stage-ingestion.md)（分层只按内容风险：A 条款必核 / C 条款抽检 ＋ **B 套级裁定**；黄金集 covered 核套结构不核条款内容；未签核条款不进正式库、套未签完整个不导出） / [0010 口径作用域与 L2 等价前提](docs/adr/0010-caliber-render-scope-and-l2-equivalence-premise.md)（口径作用域有**规则级（释义条）+ 节级（「本节所称 X」）**两级；L2 判定须按作用域核查口径后缀，不得因「本条文字里没有」判不等价；midas 快照是 trace 不是裁判，`gt`/缺叶处不回改候选） / [0011 管线消费范围封边](docs/adr/0011-pipeline-consumption-scope.md)（按需消费·三段收口：段③闭环、段② G-D 21 套、段① 新引《注册管理办法》；退市/信披/上市后治理约 1800 条按章节类型明文封边——无引擎消费方、超需求边界、防抽检稀释） / [0012 前端形态](docs/adr/0012-ui-webapp-form.md)（M-UI：本地轻服务（http.server 只绑 127.0.0.1，进程内 run_eval）+ 原生多文件 ES modules 零构建；与设计 0004 A3「不做服务端」不冲突——引擎唯一编程接口仍是 run_eval） / [0013 企业数据接入](docs/adr/0013-enterprise-data-ingestion.md)（真实企业数据经标准模板 Excel 接入进入范围，修订 [CONTEXT](CONTEXT.md) D1 边界；修订 1（2026-11-21）webui 可视化接入提前）
- midas 代码地图：[docs/midas-code-map.md](docs/midas-code-map.md)；源码锚点：`ResultEvalServiceImpl`（isSatisfied/diff）、`CAGRFormula`、`IpoFormulaCalcService`（仓库 `E:\yonyouProject\midas`，只读对照）
- 原始材料归档（2026-11-10）：[raw/req_docx_20261110](raw/req_docx_20261110)（需求 docx 原件+全文提取）/ [raw/preset_xlsx_20261110](raw/preset_xlsx_20261110)（预置数据底稿原件+核心表导出；与 DB 快照冲突时以快照为准，已知笔误见 calibration/0001 §3-4）

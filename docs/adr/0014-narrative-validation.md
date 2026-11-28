# ADR-0014：层④叙述产物的确定性校验器（夜间草稿）

- 状态：**Proposed（夜间草稿，待用户拍板）**——2026-11-29 夜间窗口产出（工单 W1）；技能封装、运行方式、是否入库全部留待用户白天拍板
- 关联：[CONTEXT](../../CONTEXT.md) D3（项目内零 AI 依赖）、D6（层④ = 项目外 agent 叙述）；[设计 0004 §6](../design/0004-system-architecture.md)（叙述交接边界：外部 agent 的全部输入是 result.json）；CONTEXT §3.3 不变量 5（每个数字带 refs）、不变量 10；[ADR-0007](0007-progress-and-coverage-metrics.md)（进度不进叙述、coverage < 100% 禁「可达标」）；[评审 0003 S13](../reviews/0003-requirement-assessment.md)；实现依据 `ipo_eval_lab/engine/result.py` 的 `_narrative_handoff`
- 范围约束：**只出草稿**（用户 2026-11-28 拍板）。本文档只定校验器本身；SKILL.md、提示词、运行方式不在本 ADR 范围。

## 背景

引擎每次 run 都输出 `narrative_handoff{units, citation_index, disclaimers, forbidden_claims}`，
数字靠 refs 约束、禁语靠清单约束——但这些约束只写在文档里，**没有任何机械检查**：
叙述 agent 漏带免责声明、引用了不存在的 id、或写出一个 result.json 里没有的数字，
引擎侧无从得知。消费叙述的一侧（技能/人）需要一个确定性的守门员：纯 Python、
零 AI、零第三方依赖、不读文件系统，输入只有 `result` 与 `narrative` 两个内存对象。

已实现草稿：`ipo_eval_lab/narrative/validate.py`（入口 `validate(result, narrative)
-> {"ok", "violations[]"}`；R1 禁语 / R2 免责声明 / R3 引用可解析 / R4 数字有出处 /
R5 进度不进叙述，前四条硬、R5 警告）。

## 决策点（Q1~Q4，均为草稿推荐，待拍板）

### Q1 技能形态

| 选项 | 说明 |
|---|---|
| ZCode 技能（SKILL.md + 提示词） | 绑定宿主会话形态，随宿主走 |
| **CLI 子命令（推荐）** | `python -m ipo_eval_lab.narrative <result.json> <narrative.md>` 非零退出表违例 |
| 手册模式（对应搁置的 #8） | 校验规则写进手册，agent 自查，无机械执行 |

**推荐 CLI 子命令**。理由：校验器是纯确定性检查，CLI 是项目既定入口形态
（设计 0008-E3 `-m` 直用），不绑任何宿主；技能/手册都可以薄壳调 CLI
（将来封 SKILL.md 也只是包装调用），反过来则不可逆。夜间不实现 CLI 包装
（工单出界），只落库 `validate()` 函数与测试。

### Q2 校验器落点

| 选项 | 说明 |
|---|---|
| **`ipo_eval_lab/narrative/`（推荐，夜间草稿已按此落位）** | 进包，与 engine 平级 |
| `scripts/` | 散置脚本，不可测试导入 |

**推荐进包**。理由：测试（`tests/test_narrative_validate.py`）要 import 它，
`scripts/` 下的模块做不了可复位的测试导入；叙述校验与 result 契约强耦合，
契约演进时校验器必须同步演进——进包才能在同一测试套里被门禁看着。

### Q3 叙述里的引用记号

| 选项 | 说明 |
|---|---|
| **`[[ref:<unit_id 或 leaf_id>]]`（推荐，已按此实现）** | 自描述记号，模块级常量 `REF_MARK` 可改 |
| 脚本式 `[n]` 对应 citation_index 行号 | 叙述与行序锁死 |
| 其他（脚注/尾注 markdown 语法） | 渲染依赖强 |

**推荐 `[[ref:…]]`**。理由：`[n]` 要求叙述引用序号与 citation_index 的行序
锁死——agent 改一句正文、行序一变全部错位；`[[ref:<id>]]` 自描述且校验器
一个正则即可解析，同时天然支持 units 的 `unit_id` 与 citation_index 的
`leaf_id` 两类对象。

### Q4 违例处置

| 选项 | 说明 |
|---|---|
| 硬拒（任何违例非零退出） | 简单，一刀切 |
| **分级（推荐，已按此实现）** | R1~R4 硬拒；R5 警告（不翻转 `ok`） |

**推荐分级**。理由：R5 的触发词「分」在中文里天然高频（「充分」「成分」都含），
硬拒会把可用叙述整篇打死、逼 agent 绕着写；R1~R4 是契约级硬约束（禁语、
义务文本、引用真实性、数字出处），违例即不可发布。分级与 ADR-0007 的
呈现禁令层次（禁令 vs 提示）同构。

## R1 的口径说明（实现期决断，随拍板确认）

`forbidden_claims` 条目是**禁令句**（如「禁「符合发行条件」——只能说「指标层面
满足/不满足 X 套的 Y 条件」」）——被禁的是「禁「…」」引号内的主张，句内引号
里的「只能说…」是**许可措辞**，不能一并禁掉。实现取每条 `禁「([^」]+)」` 的
引号内容为被禁子串；无该结构的条目保守回退为整条子串匹配。局限：模式型禁令
（如「预计 N 年达标」中的 N）是字面子串匹配，拦不住「预计 5 年达标」——见
reports/W1.md 的局限节。

## 不做的事（维持既有拍板）

- 不写 SKILL.md / 提示词 / 运行方式（Q1 待拍板后再做）；
- 不改 `engine/`（校验器只读 result，不参与生成）；
- 不接任何模型或网络（确定性校验，D3 边界）；
- 不更新 CONTEXT.md（等拍板后再补 D6 的守门员段）；
- 不追求 R4 的完备出处追溯（「能由某数值得出」按值域匹配实现，不做算式推导）。

## 影响

- 新增：`ipo_eval_lab/narrative/`（`__init__.py` + `validate.py`）、
  `tests/test_narrative_validate.py`、本文档。
- 若 Q1 拍板 CLI：再补 `ipo_eval_lab/narrative/__main__.py`（薄壳，退出码 0/1/2）。
- 若拍板入库：CONTEXT.md D6 与 §6 文档清单补条目。
- R4 的已知误报/漏报样例（供拍板时评估）：见 `reports/W1.md`。

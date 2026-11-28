# W1：层④叙述报告——校验器草稿 + ADR 草稿

- blockers：N1
- 决策依据：CONTEXT D3（项目内零 AI 依赖）、D6（层④ = 项目外 agent 叙述）；设计 0004 §6（叙述交接边界：外部 agent 的全部输入是 result.json）；CONTEXT §3.3 不变量 5、10；ADR-0007（进度不进叙述、coverage < 100% 禁「可达标」）；评审 0003 S13；`ipo_eval_lab/engine/result.py` 的 `_narrative_handoff`
- **范围约束（用户 2026-11-28 拍板）**：夜里只出草稿。技能封装（SKILL.md、提示词）、运行方式、是否入库，全部留给用户白天拍板。

## 背景

引擎每次 run 都输出 `narrative_handoff{units, citation_index, disclaimers, forbidden_claims}`，但消费它的一侧（叙述 agent）和「叙述产物是否守规矩」的检查都还不存在。数字靠 refs 约束、禁语靠清单约束，这些约束目前只写在文档里，没有机械检查。先做**确定性校验器**（纯 Python、零 AI）——校验器不依赖技能形态，技能怎么封装后面再定。

## 任务

### 1. ADR 草稿 `docs/adr/0014-narrative-validation.md`

沿用 `docs/adr/` 现有格式（状态 / 关联 / 背景 / 决策 / 不做的事 / 影响）。状态写 `Proposed（夜间草稿，待用户拍板）`。列 4 个决策点，每个给 2~3 个选项和推荐：

- Q1 技能形态：ZCode 技能 / CLI 子命令 / 手册模式（对应搁置的 #8）。
- Q2 校验器落点：`ipo_eval_lab/narrative/`（进包）/ `scripts/`。
- Q3 叙述里的引用记号：`[[ref:<unit_id>]]` / 脚本式 `[n]` 对应 `citation_index` / 其他。
- Q4 违例处置：硬拒（非零退出）/ 分级（禁语硬拒、无出处数字警告）。

推荐理由各写两三句，不展开成长文。

### 2. 校验器草稿 `ipo_eval_lab/narrative/validate.py`

入口：`validate(result: dict, narrative: str) -> dict`，返回 `{"ok": bool, "violations": [{"rule", "message", "span"?}]}`。规则：

- **R1 禁语（硬）**：`narrative_handoff.forbidden_claims` 每一条（子串匹配，忽略大小写与空白差异）不得出现在叙述里。
- **R2 免责声明（硬）**：`narrative_handoff.disclaimers` 每一条必须在叙述里逐字出现。
- **R3 引用可解析（硬）**：叙述里每个引用记号必须指向 `citation_index` 里存在的 `leaf_id` 或 `units[].unit_id`。记号格式按 Q3 的推荐项实现，做成模块级常量，方便改。
- **R4 数字有出处（硬）**：叙述里每个数字（整数、小数、带「亿」「万」「%」「元」的量）必须能由 `result.json` 里的某个数值得出。候选值取 `facts.checks[]` 与 `layers.gap` 里的数值字段；每个值生成变体：原值、去尾零、÷1e4 或 ÷1e8 保留 1~2 位小数、×100 加 `%`。年份、日期、引用记号内部的数字、章节序号不计。
- **R5 进度不进叙述（警告级）**：出现与任一套 `progress` 相同的整数，且同一句含「进度」「完成度」「得分」「分」→ 记违例。

零第三方依赖；不读文件系统；不做任何网络或模型调用。

### 3. 测试 `tests/test_narrative_validate.py`

result 夹具用 `fixtures/companies/base_co_2029` 现场跑 `run_eval` 产出，不依赖 `results/`（不入 git）。每条规则至少：一条合法叙述通过、一条违例叙述被拦。

## 验收

1. `.venv/bin/python scripts/verify_repo.py` 退出码 0。
2. `ipo_eval_lab/narrative/` 下无任何第三方 import、`open(`、网络调用（`grep` 结果贴进 `reports/W1.md`）。
3. `reports/W1.md` 列出：Q1~Q4 采用了哪个推荐项；R4 的误报、漏报各举一个例子说明局限。
4. ADR 草稿状态行含「待用户拍板」。

## 允许改动

`docs/adr/0014-narrative-validation.md`、`ipo_eval_lab/narrative/__init__.py`、`ipo_eval_lab/narrative/validate.py`、`tests/test_narrative_validate.py`、`.scratch/night-run/STATE.md`、`.scratch/night-run/reports/W1.md`。

## 出界

不写 SKILL.md、不写提示词；不改 `engine/`；不接模型；不改 `docs/adr/` 下其他文件；不更新 CONTEXT.md（等拍板后再做）。

## 不确定时

契约字段的确切形状以 `result.py` 的实现和一份真实 `result.json` 为准（现场跑一次 `run_eval` 看），不凭记忆。

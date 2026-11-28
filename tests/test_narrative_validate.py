"""层④叙述校验器测试（工单 W1；ADR-0014 草稿）。

result 夹具：fixtures/companies/base_co_2029 现场跑 run_eval 产出（内存对象，
不依赖 results/）。每条规则至少一条合法叙述通过 + 一条违例叙述被拦；
断言依据 = result.py 的 _narrative_handoff 契约 + ADR-0007（进度禁令）+
CONTEXT §3.3 不变量 5（数字带 refs）。
"""
from pathlib import Path

import pytest

from ipo_eval_lab.engine import RunTarget, run_eval
from ipo_eval_lab.narrative import validate

REPO = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def result():
    ctx = run_eval(
        company_dir=REPO / "fixtures" / "companies" / "base_co_2029",
        rulebook_dir=REPO / "rulebook",
        fixtures_root=REPO / "fixtures",
        as_of="2026-06-30",
        target=RunTarget(),
    )
    return ctx.result


def _rules(out: dict) -> set[str]:
    return {v["rule"] for v in out["violations"]}


def _units_text(result) -> str:
    return "\n".join(u["text"] for u in result["narrative_handoff"]["units"][:3])


# ── R1 禁语 ──


def test_r1_banned_claim_blocked(result):
    """R1 硬拦：叙述出现禁「…」引号内的主张（符合发行条件）→ 违例且 ok=False。"""
    out = validate(result, "综上所述，公司符合发行条件，后续无障碍。")
    assert "R1" in _rules(out) and out["ok"] is False
    assert "符合发行条件" in out["violations"][0]["span"]


def test_r1_permitted_phrasing_passes(result):
    """R1 放行许可措辞：只能说「指标层面满足/不满足 X 套的 Y 条件」不触发禁语。"""
    out = validate(result, "叙述只使用指标层面满足或不满足某套某条件的说法，并附引用。")
    assert "R1" not in _rules(out)


# ── R2 免责声明 ──


def test_r2_all_disclaimers_verbatim_pass(result):
    """R2 通过：handoff 的每条免责声明逐字出现 → 无 R2 违例。"""
    narrative = "\n".join(result["narrative_handoff"]["disclaimers"])
    out = validate(result, narrative)
    assert "R2" not in _rules(out)


def test_r2_missing_disclaimer_blocked(result):
    """R2 硬拦：漏掉任意一条免责声明 → 违例且 span 指向缺失文本。"""
    disclaimers = result["narrative_handoff"]["disclaimers"]
    dropped = disclaimers[-1]
    narrative = "\n".join(disclaimers[:-1])
    out = validate(result, narrative)
    assert "R2" in _rules(out) and out["ok"] is False
    assert dropped in out["violations"][0]["span"]


# ── R3 引用可解析 ──


def test_r3_valid_refs_pass(result):
    """R3 通过：记号指向 citation_index 的 leaf_id 与 units 的 unit_id 均可解析。"""
    cid = result["narrative_handoff"]["citation_index"][0]["leaf_id"]
    uid = result["narrative_handoff"]["units"][0]["unit_id"]
    out = validate(result, f"结论见 [[ref:{uid}]] 与叶级判定 [[ref:{cid}]]。")
    assert "R3" not in _rules(out)


def test_r3_unknown_ref_blocked(result):
    """R3 硬拦：指向不存在 id 的记号 → 违例（引用必须可解析，不变量 5 的链路）。"""
    out = validate(result, "依据 [[ref:not_a_real_leaf_id]] 判定。")
    assert "R3" in _rules(out) and out["ok"] is False


# ── R4 数字有出处 ──


def test_r4_attributable_number_passes(result):
    """R4 通过：1e9 净资产写成「10 亿元」——亿换算变体可由 facts.checks 得出。"""
    out = validate(result, "最近一期归母权益为 10 亿元，指标满足。")
    assert "R4" not in _rules(out)


def test_r4_unattributable_number_blocked(result):
    """R4 硬拦：result 里推导不出 3.7 亿 → 违例（每个数字必须有出处，不变量 5）。"""
    out = validate(result, "本年度研发投入合计 3.7 亿元，占比可观。")
    assert "R4" in _rules(out) and out["ok"] is False
    r4 = next(v for v in out["violations"] if v["rule"] == "R4")
    assert r4["span"] == "3.7 亿元"


def test_r4_exemptions_dates_years_identifiers(result):
    """R4 不计区段：日期/年份/章节序号/标识符里的数字不追出处（工单 R4 排除项）。"""
    out = validate(result, "as_of 2026-06-30，规则库 rb-2026.11，"
                           "适用 bse_2026#3.1.2 与套 cn_main_general_g3。")
    assert "R4" not in _rules(out)


# ── R5 进度不进叙述（警告级）──


def test_r5_progress_integer_with_progress_word_warns(result):
    """R5 警告：含「进度」的句子里出现与某套 progress 相同的整数 → 记违例但不翻转 ok。"""
    progress = {s["progress"] for s in result["layers"]["gap"]["sets"]}
    p = sorted(progress)[0]
    assert isinstance(p, int)
    narrative = f"本套当前评估进度为 {p}，推进正常。\n" + \
        "\n".join(result["narrative_handoff"]["disclaimers"])
    out = validate(result, narrative)
    assert "R5" in _rules(out)
    assert out["ok"] is True  # 警告级：无硬违例时仍发布
    assert {v["rule"] for v in out["violations"]} == {"R5"}


def test_r5_silent_without_progress_word(result):
    """R5 不误伤：同整数出现在无进度措辞的句子里（如覆盖率表述）不记违例。"""
    progress = {s["progress"] for s in result["layers"]["gap"]["sets"]}
    p = sorted(progress)[0]
    out = validate(result, f"该套已评估叶约占 {p}%。")
    assert "R5" not in _rules(out)


# ── 端到端：完整合法叙述 ──


def test_clean_composite_narrative_fully_passes(result):
    """合法叙述端到端：机产 unit 复述 + 全部免责声明 + 合法引用记号 → ok=True 零违例。"""
    handoff = result["narrative_handoff"]
    cid = handoff["citation_index"][0]["leaf_id"]
    uid = handoff["units"][0]["unit_id"]
    narrative = "\n".join([
        _units_text(result),
        "叶级判定与法条锚点见 [[ref:%s]]、[[ref:%s]]。" % (uid, cid),
        *handoff["disclaimers"],
    ])
    out = validate(result, narrative)
    assert out == {"ok": True, "violations": []}, out["violations"]

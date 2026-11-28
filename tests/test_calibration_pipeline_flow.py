"""M1 校准管线主流程编排测试（设计 0003 §2/§6/§9；工单 N3）。

与 test_calibration_pipeline.py 的分工：那边逐闸单测（L0/L1b/L2/L3/置信度）；
这边补「串起全流程」的层——装载/落盘 IO 与 calibrate_run 的漏斗统计、
短路执行、镜像双键、陈旧文件清场。断言依据：pipeline.py 实现与设计 0003
（R3 镜像共享 clause_id、§2 短路执行与批次不中止、§6 证人不是法官、
§9 置信度档位、§10 evidence pack）。
"""
import json
from pathlib import Path

import pytest

from ipo_eval_lab.calibration.models import (
    CandidateRule, CandidateClause, CandidateLeaf, CandidateContext,
    SourceClauseRef, EvidencePack, GateResult, GateName, GateStatus,
    L3Diff, L3DiffCategory, CalibrationReport,
)
from ipo_eval_lab.calibration.pipeline import (
    calibrate_run, load_candidates, load_l2_judgments, load_source_clauses,
    write_candidates, write_report, write_review_queue,
)

REPO = Path(__file__).resolve().parents[1]
RB = REPO / "rulebook"
AS_OF = "2026-11-11"

GREEN_TEXT = "最近3 年净利润均为正，且最近3 年净利润累计不低于2 亿元"


def make_leaf(leaf_id="c1_l1", item_ref="np_3y_allpos", op="gt",
              threshold=0, threshold_format="number", threshold_text="",
              quote="最近3 年净利润均为正"):
    return CandidateLeaf(
        leaf_id=leaf_id, item_ref=item_ref, op=op, threshold=threshold,
        threshold_format=threshold_format, threshold_text=threshold_text, quote=quote,
    )


def make_sum_leaf(leaf_id="c1_l2"):
    return make_leaf(leaf_id=leaf_id, item_ref="np_3y_sum", op="ge", threshold=2e8,
                     threshold_text="2 亿元", quote="最近3 年净利润累计不低于2 亿元")


def make_rule(clause_id="cn_main_g1_c1", board="SSE-MB", text=GREEN_TEXT,
              leaves=None, effective_from="2024-04-30"):
    leaves = leaves or [make_leaf(), make_sum_leaf()]
    return CandidateRule(
        clause_id=clause_id,
        context=CandidateContext(
            board=board, company_type="general", group_no=1,
            group_id="cn_main_general_g1", branch_id="cn_main_general_g1-b1",
            role="branch",
        ),
        clause=CandidateClause(
            clause_id=clause_id, law_ref="sse_main_2026#3.1.2", logic="all",
            leaves=leaves,
        ),
        source=SourceClauseRef(law_id="sse_main_2026", article="3.1.2", text=text),
        evidence={"effective_from": effective_from},
    )


def write_jsonl(path: Path, rows: list[dict]) -> Path:
    path.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n",
        encoding="utf-8")
    return path


def green_snapshot(tmp_path: Path, boards=("SSE-MB",)) -> Path:
    """与 make_rule 叶签名完全一致的快照（SSE-MB:general:1）→ L3 exact。"""
    import yaml
    snap = {"snapshot": {
        f"{b}:general:1": {"leaves": [
            {"item_ref": "np_3y_allpos", "op": "gt", "threshold": 0},
            {"item_ref": "np_3y_sum", "op": "ge", "threshold": 200000000.0},
        ]}
        for b in boards
    }}
    p = tmp_path / "snapshot.yaml"
    p.write_text(yaml.safe_dump(snap, allow_unicode=True), encoding="utf-8")
    return p


def run_pipeline(tmp_path: Path, rules, judgments_rows, boards=("SSE-MB",),
                 l2_path=True):
    cand_path = write_jsonl(
        tmp_path / "candidates.jsonl", [json.loads(r.model_dump_json()) for r in rules])
    l2_path = write_jsonl(tmp_path / "l2.jsonl", judgments_rows) if l2_path else None
    out = tmp_path / "out"
    report = calibrate_run(
        as_of_date=AS_OF, candidates_path=cand_path, l2_judgments_path=l2_path,
        output_dir=out, rulebook_dir=RB,
        anchor_normalization_path=REPO / "config" / "anchor_normalization.yaml",
        snapshot_path=green_snapshot(tmp_path, boards),
    )
    return report, out


# ── 装载（输入）──


def test_load_source_clauses_reads_real_source_texts():
    """原文库装载：每条带法名/版本/生效日/条款号/正文七字段（设计 0003 §2 原文库形态）。"""
    clauses = load_source_clauses(RB / "source_texts")
    assert clauses, "正式原文库不应为空"
    need = {"law_id", "title", "effective_from", "article", "text"}
    for c in clauses:
        assert need <= set(c)
        assert isinstance(c["effective_from"], str)
        assert isinstance(c["article"], str)


def test_load_source_clauses_skips_underscore_and_fills_defaults(tmp_path):
    """_ 开头的内部文件不进原文库；缺 law_id 回退文件名 stem，缺章节回退 None。"""
    (tmp_path / "_draft.yaml").write_text(
        "law_id: draft_law\narticles:\n- {article: '1', text: 草稿}\n", encoding="utf-8")
    (tmp_path / "bare_law.yaml").write_text(
        "title: 无元数据法\n"
        "effective_from: 2026-04-30\n"
        "articles:\n"
        "- {article: 3.1.2, chapter: 第一章, section: 第一节, text: 带章节}\n"
        "- {article: 2, text: 无章节}\n",
        encoding="utf-8")
    clauses = load_source_clauses(tmp_path)
    assert all(c["law_id"] != "draft_law" for c in clauses), "_ 开头文件须跳过"
    bare = {c["article"]: c for c in clauses}
    assert set(bare) == {"3.1.2", "2"}
    assert bare["3.1.2"]["law_id"] == "bare_law"  # 缺 law_id → 文件名 stem
    assert bare["3.1.2"]["chapter"] == "第一章" and bare["3.1.2"]["section"] == "第一节"
    assert bare["2"]["chapter"] is None and bare["2"]["section"] is None
    assert bare["3.1.2"]["effective_from"] == "2026-04-30"  # yaml 日期 → str()


def test_load_candidates_missing_file_returns_empty(tmp_path):
    """候选文件不存在 → 空列表（不炸，批次按空跑）。"""
    assert load_candidates(tmp_path / "nope.jsonl") == []


def test_load_candidates_roundtrip_and_skips_blank_lines(tmp_path):
    """候选 JSONL 往返还原候选规则，空行跳过不产生幽灵条目。"""
    p = tmp_path / "cand.jsonl"
    p.write_text(
        make_rule().model_dump_json() + "\n" + "\n" + "   \n"
        + make_rule("cn_main_g1_c2").model_dump_json() + "\n",
        encoding="utf-8")
    rules = load_candidates(p)
    assert [r.clause_id for r in rules] == ["cn_main_g1_c1", "cn_main_g1_c2"]


def test_load_l2_judgments_keys_by_board_and_clause(tmp_path):
    """判定键 = (board, clause_id)：沪深镜像共享 clause_id（R3）时两块板判定并存不覆盖。"""
    p = write_jsonl(tmp_path / "l2.jsonl", [
        {"board": "SSE-MB", "clause_id": "cn_main_g1_c1", "equivalent": "yes"},
        {"board": "SZSE-MB", "clause_id": "cn_main_g1_c1", "equivalent": "no",
         "differences": ["或→且"], "rendered_text": "渲染文本"},
    ])
    j = load_l2_judgments(p)
    assert j[("SSE-MB", "cn_main_g1_c1")].equivalent.value == "yes"
    assert j[("SZSE-MB", "cn_main_g1_c1")].equivalent.value == "no"
    assert j[("SZSE-MB", "cn_main_g1_c1")].differences == ["或→且"]


def test_load_l2_judgments_tolerates_missing_file_and_blank_lines(tmp_path):
    """判定文件不存在 → 空表（L2 未预跑的合法调用形态）；文件内空行跳过。"""
    assert load_l2_judgments(tmp_path / "nope.jsonl") == {}
    p = tmp_path / "l2.jsonl"
    p.write_text("\n" + json.dumps({"board": "SSE-MB", "clause_id": "cn_main_g1_c1",
                                    "equivalent": "yes"}) + "\n\n", encoding="utf-8")
    assert set(load_l2_judgments(p)) == {("SSE-MB", "cn_main_g1_c1")}


# ── 落盘（输出）──


def test_write_candidates_roundtrip(tmp_path):
    """候选库落盘：逐行 JSON 与写入库的规则一一对应（机器可入库的唯一产物）。"""
    rules = [make_rule(), make_rule("cn_main_g1_c2")]
    write_candidates(rules, tmp_path / "nested")
    lines = (tmp_path / "nested" / "candidates.jsonl").read_text(
        encoding="utf-8").splitlines()
    assert [CandidateRule.model_validate_json(l).clause_id for l in lines] \
        == ["cn_main_g1_c1", "cn_main_g1_c2"]


def _pack(clause_id="cn_main_g1_c1", board="SSE-MB"):
    return EvidencePack(
        clause_id=clause_id, board=board,
        source=SourceClauseRef(law_id="sse_main_2026", article="3.1.2", text=GREEN_TEXT),
        candidate=CandidateClause(
            clause_id=clause_id, law_ref="sse_main_2026#3.1.2", logic="all",
            leaves=[make_leaf(), make_sum_leaf()]),
        gates={"L0": GateResult(clause_id=clause_id, gate=GateName.L0, status=GateStatus.PASS)},
    )


def test_write_review_queue_filename_board_prefix_and_sanitized(tmp_path):
    """队列文件名带 board 前缀；clause_id 里冒号/斜杠替换为下划线（R3 镜像防覆盖 + 路径安全）。"""
    packs = [
        _pack("cn:g1/c1", "SSE-MB"),
        _pack("cn:g1/c1", "SZSE-MB"),
        _pack("no_board_id", board=""),
    ]
    out = tmp_path / "out"
    write_review_queue(packs, [], out, AS_OF)
    names = {p.name for p in (out / "review-queue").glob("*.json")}
    assert names == {
        "SSE-MB_cn_g1_c1.json", "SZSE-MB_cn_g1_c1.json", "no_board_id.json"}
    # 镜像两条各占一个文件：只用 clause_id 会互相覆盖（合并批次曾 8 条只落 7 个文件）
    assert len(names) == 3


def test_write_review_queue_clears_stale_files(tmp_path):
    """上一轮已处置的队列文件不残留：陈旧 pack 会误导审核人。"""
    out = tmp_path / "out"
    stale = out / "review-queue"
    stale.mkdir(parents=True)
    (stale / "SSE-MB_stale_clause.json").write_text("{}", encoding="utf-8")
    write_review_queue([_pack()], [], out, AS_OF)
    assert not (stale / "SSE-MB_stale_clause.json").exists()
    assert (stale / "SSE-MB_cn_main_g1_c1.json").exists()


def test_write_review_queue_writes_diff_report_only_with_diffs(tmp_path):
    """有 L3 差异 → midas 差异清单落盘（§6 副产品）；无差异 → 不产空报告。"""
    out = tmp_path / "out"
    diffs = [L3Diff(clause_id="cn_main_g1_c1", item_ref="np_3y_sum",
                    category=L3DiffCategory.VALUE_DIFF, detail="阈值不同")]
    write_review_queue([_pack()], diffs, out, AS_OF)
    text = (out / "midas-diff-report.md").read_text(encoding="utf-8")
    assert AS_OF in text and "value_diff" in text
    out2 = tmp_path / "out2"
    write_review_queue([_pack()], [], out2, AS_OF)
    assert not (out2 / "midas-diff-report.md").exists()


def _report(**kw) -> CalibrationReport:
    base = dict(batch_id="cal-x", as_of_date=AS_OF, source_version="rb-2026.11",
                total_clauses=0, passed_l0=0, passed_l1b=0, passed_l2=0,
                passed_l3=0, candidates_written=0, review_queue_written=0)
    base.update(kw)
    return CalibrationReport(**base)


def test_write_report_zero_total_no_divide_by_zero(tmp_path):
    """total_clauses=0 的空批次也出报告：漏斗分母取 max(total,1)，不炸零除。"""
    write_report(_report(), tmp_path / "out")
    text = (tmp_path / "out" / "report.md").read_text(encoding="utf-8")
    assert "候选条文总数：0" in text
    assert "L0 通过：0（0.0%）" in text


def test_write_report_renders_funnel_tiers_and_diffs(tmp_path):
    """报告渲染漏斗百分比、置信度分布与差异摘要——批次一页自检的口径。"""
    write_report(_report(
        batch_id="cal-2026-11-11-120000", total_clauses=4, passed_l0=3,
        passed_l1b=2, passed_l2=1, passed_l3=1,
        tier_counts={"g4": 1, "g1": 2, "g2": 1},
        candidates_written=1, review_queue_written=3,
        midas_diff_summary={"value_diff": 2}),
        tmp_path / "out")
    text = (tmp_path / "out" / "report.md").read_text(encoding="utf-8")
    assert "批次 ID：cal-2026-11-11-120000" in text
    assert "L0 通过：3（75.0%）" in text
    assert "L1b 通过：2（占 L0 通过 66.7%）" in text
    assert "- g1: 2" in text and "- g4: 1" in text  # 档位按序输出
    assert "- value_diff: 2" in text


# ── calibrate_run 主流程 ──


def test_calibrate_run_green_candidate_auto_enters_library(tmp_path):
    """闸门全绿（g4）：候选自动入候选库，人工队列为空，漏斗四级全通过。"""
    report, out = run_pipeline(tmp_path, [make_rule()],
                               [{"board": "SSE-MB", "clause_id": "cn_main_g1_c1",
                                 "equivalent": "yes"}])
    assert report.batch_id.startswith(f"cal-{AS_OF}-")
    assert (report.total_clauses, report.passed_l0, report.passed_l1b,
            report.passed_l2, report.passed_l3) == (1, 1, 1, 1, 1)
    assert report.tier_counts == {"g4": 1}
    assert report.candidates_written == 1 and report.review_queue_written == 0
    lines = (out / "candidates.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    assert (out / "review-queue").is_dir()  # 目录在但无待核包
    assert not list((out / "review-queue").glob("*.json"))
    text = (out / "report.md").read_text(encoding="utf-8")
    assert "L0 通过：1（100.0%）" in text


def test_calibrate_run_l2_fail_still_gets_l3_verdict(tmp_path):
    """L2 拦截不短路 L3（独立证人照样比对拍，设计 0003 §6/§2）：批次继续，
    进人工队列带完整闸门史，L3 判定计入 passed_l3。"""
    report, out = run_pipeline(tmp_path, [make_rule()],
                               [{"board": "SSE-MB", "clause_id": "cn_main_g1_c1",
                                 "equivalent": "no", "differences": ["或→且"]}])
    assert report.passed_l2 == 0 and report.passed_l3 == 1  # L3 独立出判定
    assert report.tier_counts == {"g1": 1}
    assert report.candidates_written == 0 and report.review_queue_written == 1
    assert (out / "candidates.jsonl").read_text(encoding="utf-8").strip() == ""
    pack = json.loads((out / "review-queue" / "SSE-MB_cn_main_g1_c1.json")
                      .read_text(encoding="utf-8"))
    assert pack["suggested_action"] == "manual_review"
    assert pack["gates"]["L0"]["status"] == "pass"
    assert pack["gates"]["L2"]["status"] == "fail"
    assert pack["gates"]["L3"]["status"] == "pass"


def test_calibrate_run_l0_fail_goes_to_queue_batch_continues(tmp_path):
    """L0 拦截（版本对齐 0-8）：带原因进人工队列、零 AI 成本，批次不中止（R2）。"""
    rules = [make_rule(effective_from="2027-01-01"), make_rule("cn_main_g1_c2")]
    report, out = run_pipeline(
        tmp_path, rules,
        [{"board": "SSE-MB", "clause_id": "cn_main_g1_c2", "equivalent": "yes"}])
    assert report.passed_l0 == 1 and report.tier_counts == {"g1": 1, "g4": 1}
    assert report.candidates_written == 1 and report.review_queue_written == 1
    pack = json.loads((out / "review-queue" / "SSE-MB_cn_main_g1_c1.json")
                      .read_text(encoding="utf-8"))
    assert pack["gates"]["L0"]["status"] == "fail"


def test_calibrate_run_mirror_boards_both_tracked(tmp_path):
    """沪深镜像共享 clause_id（R3）：漏斗键 = (board, clause_id)，两块板各自入账。"""
    rules = [make_rule(), make_rule(board="SZSE-MB")]
    report, out = run_pipeline(
        tmp_path, rules,
        [{"board": "SSE-MB", "clause_id": "cn_main_g1_c1", "equivalent": "yes"},
         {"board": "SZSE-MB", "clause_id": "cn_main_g1_c1", "equivalent": "yes"}],
        boards=("SSE-MB", "SZSE-MB"))
    assert report.total_clauses == 2
    assert (report.passed_l0, report.passed_l1b, report.passed_l2,
            report.passed_l3) == (2, 2, 2, 2)
    assert report.tier_counts == {"g4": 2}
    assert report.candidates_written == 2
    lines = (out / "candidates.jsonl").read_text(encoding="utf-8").splitlines()
    assert {json.loads(l)["context"]["board"] for l in lines} == {"SSE-MB", "SZSE-MB"}


@pytest.mark.xfail(
    strict=True,
    reason="疑似 bug：L2 判定缺失（未跑回译）且其余闸门全绿时，候选仍按 g4 自动入"
           "候选库——设计 0003 §9 g4 的前提是『回译 yes』，未执行≠通过；实现里"
           "『L3 未执行 → g2 不入候选库』有对称分支，L2 未执行却没有。",
)
def test_calibrate_run_missing_l2_judgment_must_not_auto_promote(tmp_path):
    """缺 L2 判定的候选不得自动入候选库（g4 要求回译 yes，设计 0003 §9）。"""
    report, out = run_pipeline(tmp_path, [make_rule()], [], l2_path=False)
    assert report.tier_counts.get("g4", 0) == 0
    assert report.candidates_written == 0 and report.review_queue_written == 1
    lines = [l for l in (out / "candidates.jsonl").read_text(
        encoding="utf-8").splitlines() if l.strip()]
    assert lines == []

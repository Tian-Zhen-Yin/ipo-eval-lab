"""校准 CLI 边界行为测试（设计 0003 §2.1/§10；工单 N3）。

与 test_calibration_signoff_cli.py 的分工：那边验签核队列端到端（重建不复活）；
这边补子命令的参数边界与输出口径——check 空库/拦截计数、sign/adjudicate 的
append-only 记录与参数守卫、signoff-status 的档位统计（自动免签 ≠ 人核通过）。

所有 sign / adjudicate 调用一律显式 --records 指向 tmp_path——
绝不允许把测试记录写进真实的 calibration/signoff-records.jsonl。
"""
import json
from pathlib import Path

import pytest

from ipo_eval_lab.calibration import __main__ as cli

REPO = Path(__file__).resolve().parents[1]
CANDIDATES = REPO / "calibration" / "l1a" / "output" / "candidates_merged.jsonl"
L2 = REPO / "calibration" / "l1a" / "output" / "l2_judgments_merged.jsonl"


def make_rule_json(clause_id="cn_main_g1_c1", item_ref="np_3y_allpos",
                   op="gt", threshold=0):
    """与正式 rulebook 对齐的候选行（同 test_calibration_pipeline 的样板叶）。"""
    leaf = {"leaf_id": f"{clause_id}_l1", "item_ref": item_ref, "op": op,
            "threshold": threshold, "threshold_format": "number", "threshold_text": "",
            "quote": "最近3 年净利润均为正"}
    return {
        "clause_id": clause_id,
        "context": {"board": "SSE-MB", "company_type": "general", "group_no": 1,
                    "group_id": "cn_main_general_g1",
                    "branch_id": "cn_main_general_g1-b1", "role": "branch"},
        "clause": {"clause_id": clause_id, "law_ref": "sse_main_2026#3.1.2",
                   "logic": "all", "leaves": [leaf]},
        "source": {"law_id": "sse_main_2026", "article": "3.1.2",
                   "text": "最近3 年净利润均为正"},
        "evidence": {"effective_from": "2024-04-30"},
    }


def write_jsonl(path: Path, rows) -> Path:
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n",
                    encoding="utf-8")
    return path


# ── check：L0 快查 ──


def test_check_empty_candidates_fails_loudly(tmp_path, capsys):
    """候选为空（文件不存在）→ 退出码 1 且 stderr 明示，不静默当全过。"""
    rc = cli.main(["--root", str(REPO), "check",
                   "--candidates", str(tmp_path / "nope.jsonl"),
                   "--as-of", "2026-11-11"])
    assert rc == 1
    assert "无候选规则" in capsys.readouterr().err


def test_check_all_pass_returns_zero(tmp_path, capsys):
    """全部候选过 L0 → 退出码 0，汇总行给出通过/拦截计数。"""
    cand = write_jsonl(tmp_path / "cand.jsonl",
                       [make_rule_json("cn_main_g1_c1"), make_rule_json("cn_main_g1_c2")])
    rc = cli.main(["--root", str(REPO), "check", "--candidates", str(cand),
                   "--as-of", "2026-11-11"])
    out = capsys.readouterr()
    assert rc == 0
    assert "L0 检查：2 条 | 通过 2 | 拦截 0" in out.out


def test_check_reports_failing_clause_with_reason(tmp_path, capsys):
    """被拦截的候选逐条列 ✗ + 检查码 + 原因（L0 带原因进人工，设计 0003 §3），退出码 1。"""
    cand = write_jsonl(tmp_path / "cand.jsonl", [
        make_rule_json("cn_main_g1_c1"),
        make_rule_json("cn_main_g1_c2", item_ref="total_share_capital_after"),
    ])
    rc = cli.main(["--root", str(REPO), "check", "--candidates", str(cand),
                   "--as-of", "2026-11-11"])
    out = capsys.readouterr()
    assert rc == 1
    assert "L0 检查：2 条 | 通过 1 | 拦截 1" in out.out
    line = [l for l in out.out.splitlines() if l.startswith("  ✗ cn_main_g1_c2")][0]
    assert "[0-4]" in line and "total_share_capital_after" in line  # 0-4 引用完整


# ── sign / adjudicate：append-only 记录 ──


def test_sign_rejects_pending_decision(tmp_path):
    """决策不能是 pending：签核是「已形成的结论」，pending 记录只会污染审计史。"""
    args = __import__("argparse").Namespace(
        key="SSE-MB:cn_main_g1_c1", decision="pending", reviewer="r",
        reason="", amendment=None, tier="A",
        records=str(tmp_path / "rec.jsonl"))
    rc = cli.cmd_sign(args)
    assert rc == 1
    assert not (tmp_path / "rec.jsonl").exists()  # 拒收不落盘


def test_sign_rejects_non_dict_amendment(tmp_path, capsys):
    """--amendment 必须是 JSON 对象：数组/标量写进去会让修改内容不可读。"""
    rc = cli.main(["--root", str(REPO), "sign", "--key", "SSE-MB:cn_main_g1_c1",
                   "--decision", "amended", "--reviewer", "yt", "--amendment", "[1,2]",
                   "--records", str(tmp_path / "rec.jsonl")])
    assert rc == 1
    assert "JSON 对象" in capsys.readouterr().err


def test_sign_appends_record_append_only(tmp_path):
    """sign 正常路径：记录逐条追加（append-only），键/决策/修改内容原样留档。"""
    rec = tmp_path / "rec.jsonl"
    rc = cli.main(["--root", str(REPO), "sign", "--key", "SSE-MB:cn_main_g1_c1",
                   "--decision", "accepted", "--reviewer", "yt",
                   "--reason", "原文逐字核对一致", "--tier", "C",
                   "--records", str(rec)])
    assert rc == 0
    rows = [json.loads(l) for l in rec.read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 1
    assert rows[0]["key"] == "SSE-MB:cn_main_g1_c1"
    assert rows[0]["decision"] == "accepted"
    assert rows[0]["tier"] == "C" and rows[0].get("amendment") is None  # 无修改时不落该键
    # 第二次签核是追加，不覆盖第一次
    cli.main(["--root", str(REPO), "sign", "--key", "SSE-MB:cn_main_g1_c1",
              "--decision", "rejected", "--reviewer", "other", "--records", str(rec)])
    rows = [json.loads(l) for l in rec.read_text(encoding="utf-8").splitlines()]
    assert [r["decision"] for r in rows] == ["accepted", "rejected"]


def test_adjudicate_confirmed_records_as_amended_tier_b(tmp_path):
    """套级裁定 confirmed → 记录 decision=amended、amendment.adjudication_status=confirmed、tier=B。"""
    rec = tmp_path / "rec.jsonl"
    rc = cli.main(["--root", str(REPO), "adjudicate",
                   "--key", "SSE-MB:general:1:no_anchor", "--status", "confirmed",
                   "--reviewer", "yt", "--reason", "ADR-0008 依据已补",
                   "--records", str(rec)])
    assert rc == 0
    row = json.loads(rec.read_text(encoding="utf-8").splitlines()[0])
    assert row["decision"] == "amended"
    assert row["amendment"]["adjudication_status"] == "confirmed"
    assert row["tier"] == "B"


def test_adjudicate_rejected_records_as_rejected(tmp_path):
    """套级裁定 rejected → 该套不入规则库的裁定留档（decision=rejected）。"""
    rec = tmp_path / "rec.jsonl"
    rc = cli.main(["--root", str(REPO), "adjudicate",
                   "--key", "SZSE-MB:general:2:unencoded_gap", "--status", "rejected",
                   "--reviewer", "yt", "--records", str(rec)])
    assert rc == 0
    row = json.loads(rec.read_text(encoding="utf-8").splitlines()[0])
    assert row["decision"] == "rejected"
    assert row["amendment"]["adjudication_status"] == "rejected"


# ── signoff-status：进度口径 ──


def _write_queue(out: Path, items: list[dict], adj: list[dict] | None = None) -> None:
    q = out / "signoff-queue"
    q.mkdir(parents=True)
    write_jsonl(q / "items.jsonl", items)
    if adj is not None:
        write_jsonl(q / "adjudications.jsonl", adj)


def _item(clause_id, tier, status, auto_exempt=False) -> dict:
    return {"clause_id": clause_id, "board": "SSE-MB", "company_type": "general",
            "group_no": 1, "tier": tier, "status": status, "reasons": [],
            "source_article": "", "quote": "", "rendered": "", "l3_category": "",
            "gates": {}, "notes": "", "auto_exempt": auto_exempt}


def test_signoff_status_missing_queue_errors(tmp_path, capsys):
    """未跑 signoff 就查进度 → 退出码 1 并指路（先跑 signoff 子命令）。"""
    rc = cli.main(["--root", str(REPO), "signoff-status",
                   "--output", str(tmp_path / "out"),
                   "--records", str(tmp_path / "rec.jsonl")])
    assert rc == 1
    assert "先跑 signoff" in capsys.readouterr().err


def test_signoff_status_counts_auto_exempt_separately(tmp_path, capsys):
    """自动免签不混进人核通过：C 档 auto=1、accepted=1 分列，合计待签只数 pending。"""
    out = tmp_path / "out"
    _write_queue(out, [
        _item("c_a", "A", "pending"),
        _item("c_auto", "C", "pending", auto_exempt=True),
        _item("c_acc", "C", "accepted"),
    ])
    rc = cli.main(["--root", str(REPO), "signoff-status", "--output", str(out),
                   "--records", str(tmp_path / "rec.jsonl")])
    out_text = capsys.readouterr().out
    assert rc == 0
    assert "档 A：共 1｜待签 1｜人核通过 0" in out_text
    assert "档 C：共 2｜待签 0｜人核通过 1｜修改通过 0｜打回 0｜自动免签 1" in out_text
    assert "合计待签：1／3" in out_text


def test_signoff_status_resolves_adjudications_from_records(tmp_path, capsys):
    """套级裁定进度：records 里 tier=B 的裁定回填状态，未裁定的标 · 待裁。"""
    out = tmp_path / "out"
    adj = [{"key": "SSE-MB:general:1:no_anchor"},
           {"key": "SSE-MB:general:2:unencoded_gap"}]
    _write_queue(out, [_item("c_a", "A", "pending")], adj)
    rec = write_jsonl(tmp_path / "rec.jsonl", [{
        "key": "SSE-MB:general:1:no_anchor", "decision": "amended",
        "reviewer": "yt", "at": "2026-11-12T10:00:00", "reason": "",
        "amendment": {"adjudication_status": "confirmed"}, "tier": "B",
    }])
    rc = cli.main(["--root", str(REPO), "signoff-status", "--output", str(out),
                   "--records", str(rec)])
    out_text = capsys.readouterr().out
    assert rc == 0
    assert "套级裁定：共 2｜待裁 1" in out_text
    assert "✓ SSE-MB:general:1:no_anchor → confirmed" in out_text
    assert "· SSE-MB:general:2:unencoded_gap → pending" in out_text


# ── run / export-official / digest：端到端 ──


@pytest.mark.skipif(not CANDIDATES.exists() or not L2.exists(),
                    reason="需真实候选库与 L2 判定文件")
def test_run_end_to_end_writes_report(tmp_path, capsys):
    """run 子命令端到端：真实候选库跑四道闸，落 report.md，stdout 给漏斗摘要。"""
    fake_root = tmp_path / "repo"
    (fake_root / "rulebook").mkdir(parents=True)
    for name in ("items.yaml", "metrics.yaml"):
        (fake_root / "rulebook" / name).write_text(
            (REPO / "rulebook" / name).read_text(encoding="utf-8"), encoding="utf-8")
    (fake_root / "config").mkdir()
    (fake_root / "config" / "anchor_normalization.yaml").write_text(
        (REPO / "config" / "anchor_normalization.yaml").read_text(encoding="utf-8"),
        encoding="utf-8")
    (fake_root / "calibration").mkdir()
    (fake_root / "calibration" / "midas_snapshot.yaml").write_text(
        (REPO / "calibration" / "midas_snapshot.yaml").read_text(encoding="utf-8"),
        encoding="utf-8")

    out = tmp_path / "out"
    rc = cli.main(["--root", str(fake_root), "run",
                   "--candidates", str(CANDIDATES), "--l2-judgments", str(L2),
                   "--as-of", "2026-11-12", "--output", str(out)])
    text = capsys.readouterr().out
    assert rc == 0
    assert "批次 cal-2026-11-12-" in text
    assert "候选条文：133" in text
    report = (out / "report.md").read_text(encoding="utf-8")
    assert "M1 校准批次报告" in report and "as_of：2026-11-12" in report
    assert (out / "candidates.jsonl").exists()
    assert (out / "review-queue").is_dir()


@pytest.mark.skipif(not CANDIDATES.exists(), reason="需真实候选库")
def test_export_official_dry_run_exports_nothing_unsigned(tmp_path, capsys):
    """ADR-0005 R3：未签核条款一律不进正式库——空记录 dry-run 导出 0 条且不落盘。"""
    rec = tmp_path / "empty.jsonl"
    rec.write_text("", encoding="utf-8")
    out = tmp_path / "official"
    rc = cli.main(["--root", str(REPO), "export-official",
                   "--candidates", str(CANDIDATES), "--records", str(rec),
                   "--out", str(out), "--dry-run"])
    text = capsys.readouterr().out
    assert rc == 0
    assert "[试运行] 已导出 0 条已签核条款" in text
    assert "跳过" in text  # 条款未全部签核的套整套装不入库
    assert not out.exists()  # dry-run 不落盘（也无 0 条可写）


@pytest.mark.skipif(not CANDIDATES.exists() or not L2.exists(),
                    reason="需真实候选库与 L2 判定文件")
def test_digest_generates_review_digest(tmp_path, capsys):
    """digest 子命令：pending 条款 → review-digest.md 三方对照审阅清单（设计 0003 §10）。"""
    fake_root = tmp_path / "repo"
    (fake_root / "rulebook").mkdir(parents=True)
    for name in ("items.yaml", "metrics.yaml"):
        (fake_root / "rulebook" / name).write_text(
            (REPO / "rulebook" / name).read_text(encoding="utf-8"), encoding="utf-8")
    (fake_root / "config").mkdir()
    (fake_root / "config" / "anchor_normalization.yaml").write_text(
        (REPO / "config" / "anchor_normalization.yaml").read_text(encoding="utf-8"),
        encoding="utf-8")
    (fake_root / "calibration").mkdir()
    (fake_root / "calibration" / "midas_snapshot.yaml").write_text(
        (REPO / "calibration" / "midas_snapshot.yaml").read_text(encoding="utf-8"),
        encoding="utf-8")
    (fake_root / "calibration" / "golden").mkdir()
    (fake_root / "calibration" / "golden" / "golden_sets.yaml").write_text(
        (REPO / "calibration" / "golden" / "golden_sets.yaml").read_text(encoding="utf-8"),
        encoding="utf-8")
    (fake_root / "calibration" / "signoff-records.jsonl").write_text("", encoding="utf-8")

    out = tmp_path / "out"
    assert cli.main(["--root", str(fake_root), "signoff",
                     "--candidates", str(CANDIDATES), "--l2-judgments", str(L2),
                     "--as-of", "2026-11-12", "--output", str(out)]) == 0
    rc = cli.main(["--root", str(fake_root), "digest", "--output", str(out)])
    text = capsys.readouterr().out
    assert rc == 0
    assert "审阅摘要已生成" in text and "待签条款：" in text
    digest = (out / "signoff-queue" / "review-digest.md").read_text(encoding="utf-8")
    assert "原文：" in digest and "候选：" in digest  # 三方对照结构

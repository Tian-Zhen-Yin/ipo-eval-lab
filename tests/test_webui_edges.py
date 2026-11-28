"""webui 边界行为补充测试（设计 0010 §2 API 契约 + ADR-0013 修订 1；工单 N3）。

沿用 test_webui.py 的做法：只测 UiApp 纯方法（(status, payload) /
(status, mime, bytes)），不起真 socket。本文件补薄壳覆盖之外的边界：
静态资源白名单与 MIME、模板/预填下载、上传护栏（大小/文件名/主体 id）、
保存冲突 409 指纹、results 索引容错、run 缺主体与损坏底表。

夹具目录全部走 tmp_path（fixtures 只读拷贝、results/.scratch 全程不碰
仓库真实企业数据，ADR-0013）。
"""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

import pytest

from ipo_eval_lab.ingest.template import build_blank_template, build_sample_template
from ipo_eval_lab.webui import _MAX_UPLOAD, UiApp

REPO = Path(__file__).resolve().parents[1]
RB = REPO / "rulebook"
FX = REPO / "fixtures"
UI = REPO / "ui" / "app"
BASE_PROFILE = FX / "companies" / "base_co_2029" / "profile.json"
XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
TODAY = __import__("datetime").datetime.now().strftime("%Y%m%d")


def make_app(tmp_path: Path, fixtures_root: Path | None = None) -> UiApp:
    return UiApp(
        rulebook_dir=RB,
        fixtures_root=fixtures_root or FX,
        results_dir=tmp_path / "results",
        ui_dir=UI,
        scratch_root=tmp_path / ".scratch",
        enterprises_root=tmp_path / "enterprises",
    )


def upload_xlsx(app: UiApp, template: Path, cid: str | None = None):
    return app.api_ingest_upload(template.read_bytes(), template.name, cid)


# ── meta / 静态资源（设计 0010 §2：Content-Type 按扩展名；防目录穿越）──


def test_api_meta_returns_rulebook_meta():
    """/api/meta 返回规则库元信息：版本号与板块清单（新建页顶栏数据源）。"""
    app = make_app(Path(__import__("tempfile").mkdtemp()))
    status, meta = app.api_meta()
    assert status == 200
    assert meta["rulebook_version"].startswith("rb-")
    assert "SSE-MB" in meta["boards"] and "SZSE-MB" in meta["boards"]


def test_api_rulebook_returns_group_summary():
    """/api/rulebook 返回组摘要全集（scope 三段同形，新建页套卡数据源，设计 0010 §2）。"""
    app = make_app(Path(__import__("tempfile").mkdtemp()))
    status, summary = app.api_rulebook()
    assert status == 200
    scopes: dict[str, int] = {}
    for g in summary["groups"]:
        scopes[g["scope"]] = scopes.get(g["scope"], 0) + 1
    assert scopes == {"set": 28, "positioning": 4, "issuance": 4}
    assert summary["items"] and summary["laws"]


def test_api_static_serves_ui_files_with_mime():
    """静态资源按扩展名给 Content-Type：index.html→text/html，css→text/css，js→text/javascript。"""
    app = make_app(Path(__import__("tempfile").mkdtemp()))
    for rel, ctype in (("index.html", "text/html; charset=utf-8"),  # "/"→index 的映射在 HTTP 薄壳
                       ("css/app.css", "text/css; charset=utf-8"),
                       ("js/main.js", "text/javascript; charset=utf-8")):
        status, mime, data = app.api_static(rel)
        assert status == 200 and mime == ctype, rel
        assert data


def test_api_static_unknown_extension_falls_back_to_octet_stream(tmp_path):
    """白名单外扩展名按二进制流兜底（不猜 MIME）。"""
    (tmp_path / "ui").mkdir()
    (tmp_path / "ui" / "data.bin").write_bytes(b"\x00\x01")
    app = make_app(tmp_path)
    app.ui_dir = tmp_path / "ui"
    status, mime, data = app.api_static("data.bin")
    assert status == 200 and mime == "application/octet-stream"
    assert data == b"\x00\x01"


def test_api_static_rejects_traversal_and_missing(tmp_path):
    """路径穿越零容忍（../ 出 ui_dir 即 404），不存在的资源也 404。"""
    app = make_app(tmp_path)
    for rel in ("../rulebook/_meta.yaml", "js/../../rulebook/loader.py", "no_such.js"):
        assert app.api_static(rel)[0] == 404, rel


# ── 模板下载（走查 P1-1 入口）──


def test_ingest_template_blank_and_sample_are_xlsx(tmp_path):
    """/api/ingest/template/{blank,sample} 返回 xlsx 字节流，落盘在 scratch 缓存。"""
    app = make_app(tmp_path)
    for kind in ("blank", "sample"):
        status, mime, data = app.api_ingest_template(kind)
        assert status == 200 and mime == XLSX_MIME, kind
        assert data[:2] == b"PK"  # xlsx = zip 容器
        assert (app.scratch_root / "ingest-uploads" / f"template_{kind}.xlsx").is_file()


def test_ingest_template_unknown_kind_400(tmp_path):
    """模板类型仅支持 blank / sample：其他 kind 直接 400 不落盘。"""
    app = make_app(tmp_path)
    status, mime, data = app.api_ingest_template("fancy")
    assert status == 400 and mime == "application/json"
    assert "blank" in json.loads(data)["error"]


# ── 上传护栏（ADR-0013 修订 1）──


def test_ingest_upload_rejects_oversize(tmp_path):
    """>10MB 拒收（413）：护栏在写盘与解析之前。"""
    app = make_app(tmp_path)
    status, payload = app.api_ingest_upload(b"x" * (_MAX_UPLOAD + 1), "big.xlsx", None)
    assert status == 413 and "10MB" in payload["error"]


def test_ingest_upload_rejects_bad_filename_and_company_id(tmp_path):
    """文件名白名单（仅 .xlsx、无路径分隔符）；company_id 仅小写字母/数字/下划线。"""
    app = make_app(tmp_path)
    raw = b"irrelevant"
    for name in ("../evil.xlsx", "a/b.xlsx", "a\\b.xlsx", "not_xlsx.txt"):
        status, payload = app.api_ingest_upload(raw, name, "co")
        assert status == 400 and "文件名" in payload["error"], name
    status, payload = app.api_ingest_upload(raw, "ok.xlsx", "BAD-ID")
    assert status == 400 and "company_id" in payload["error"]
    # 拒收路径零副作用：不写上传记录
    assert not (app.scratch_root / "ingest-uploads").exists()


def test_ingest_upload_violations_flow_records_upload(tmp_path):
    """违例上传：200+violations 清单、不落导入会话（importer 语义）、上传记录留盘。"""
    blank = tmp_path / "空白底稿.xlsx"
    build_blank_template(blank)
    app = make_app(tmp_path)
    status, payload = upload_xlsx(app, blank)
    assert status == 200 and payload["status"] == "violations"
    assert payload["violations"] and payload["session_dir"] is None
    assert payload["company_id"] == "ent_" + TODAY + "_1"  # 自动主体号从 1 起
    assert not list((app.scratch_root / "ingest").glob("*")) if (
        app.scratch_root / "ingest").is_dir() else True
    rec = json.loads((app.scratch_root / "ingest-uploads" /
                      f"{payload['upload_id']}.json").read_text(encoding="utf-8"))
    assert rec["company_id"] == payload["company_id"]
    assert len(rec["violations"]) == len(payload["violations"])


def test_ingest_upload_ok_flow_writes_session_and_preview(tmp_path):
    """合格上传：导入会话落 scratch/ingest（真实 fixtures 永不写）、预览回显申报进度。"""
    sample = tmp_path / "样例.xlsx"
    build_sample_template(sample)
    app = make_app(tmp_path)
    status, payload = upload_xlsx(app, sample, "my_co")
    assert status == 200 and payload["status"] == "ok" and payload["derived"]
    assert payload["company_id"] == "my_co"
    assert Path(payload["session_dir"]).is_relative_to(
        (app.scratch_root / "ingest").resolve())
    preview = payload["preview"]
    assert preview["display_name"] and preview["fiscal_years"]
    assert preview["revenue"] and preview["declared"]["total"] >= 9


def test_ingest_upload_auto_company_id_counts_existing_dirs(tmp_path):
    """自动主体号：取会话目录与企业库同日前缀的最大序号 +1（跨两个根）。"""
    app = make_app(tmp_path)
    st, first = upload_xlsx(app, _sample_in(tmp_path, "a.xlsx"))
    assert first["company_id"] == f"ent_{TODAY}_1"
    (app.scratch_root / "ingest" / f"ent_{TODAY}_003").mkdir()
    app.enterprises_root.mkdir(parents=True)
    (app.enterprises_root / f"ent_{TODAY}_005").mkdir()
    st, nxt = upload_xlsx(app, _sample_in(tmp_path, "b.xlsx"))
    assert nxt["company_id"] == f"ent_{TODAY}_6"  # 序号取 max+1，不补零


def _sample_in(tmp_path: Path, name: str) -> Path:
    p = tmp_path / name
    build_sample_template(p)
    return p


# ── 预填下载（服务重启后链接仍有效，走查 P2-3）──


def test_ingest_prefill_404_when_record_missing_or_broken(tmp_path):
    """无记录 / 记录损坏 / 记录指向的源文件不在 → 一律 404 JSON，不给半截文件。"""
    app = make_app(tmp_path)
    st, mime, data = app.api_ingest_prefill("unknown_id")
    assert st == 404 and mime == "application/json"
    uploads = app.scratch_root / "ingest-uploads"
    uploads.mkdir(parents=True)
    (uploads / "broken.json").write_text("{oops", encoding="utf-8")
    assert app.api_ingest_prefill("broken")[0] == 404
    (uploads / "ghost.json").write_text(
        json.dumps({"path": str(tmp_path / "gone.xlsx"), "violations": []}),
        encoding="utf-8")
    assert app.api_ingest_prefill("ghost")[0] == 404


def test_ingest_prefill_survives_restart_via_disk_record(tmp_path):
    """重启后（内存 _uploads 空）凭盘上上传记录重建预填：链接仍有效。"""
    sample = tmp_path / "sample.xlsx"
    build_sample_template(sample)
    scratch = tmp_path / ".scratch"
    app_a = make_app(tmp_path)
    st, payload = app_a.api_ingest_upload(sample.read_bytes(), "sample.xlsx", "co")
    assert st == 200
    app_b = make_app(tmp_path)  # 新实例 = 模拟重启，_uploads 为空
    status, mime, data = app_b.api_ingest_prefill(payload["upload_id"])
    assert status == 200 and mime == XLSX_MIME and data[:2] == b"PK"
    # 预填文件与上传源同名（stem 前缀含 upload_id）：-prefill.xlsx 落在缓存目录
    assert list((scratch / "ingest-uploads").glob("*prefill.xlsx"))


# ── 保存为正式主体（ADR-0013 修订 1：不可再生数据永不静默覆盖）──


def _ingested_session(tmp_path: Path) -> tuple[UiApp, str]:
    app = make_app(tmp_path)
    st, payload = upload_xlsx(app, _sample_in(tmp_path, "s.xlsx"), "co")
    assert st == 200 and payload["status"] == "ok", payload
    return app, payload["session_dir"]


def test_ingest_save_validates_cid_and_session_dir(tmp_path):
    """company_id 非法 / session_dir 缺失或在 ingest 根之外 → 400（防任意目录写入）。"""
    app, session_dir = _ingested_session(tmp_path)
    st, payload = app.api_ingest_save({"company_id": "BAD", "session_dir": session_dir})
    assert st == 400 and "company_id" in payload["error"]
    st, payload = app.api_ingest_save({"company_id": "ok_id", "session_dir": ""})
    assert st == 400 and "session_dir" in payload["error"]
    outside = tmp_path / "outside"
    outside.mkdir()
    st, payload = app.api_ingest_save({"company_id": "ok_id", "session_dir": str(outside)})
    assert st == 400 and "session_dir" in payload["error"]


def test_ingest_save_conflict_returns_fingerprint_409(tmp_path):
    """同 id 二次保存：409 + 已存主体指纹（imported_at/sha/display_name）供覆盖确认弹窗对照。"""
    app, session_dir = _ingested_session(tmp_path)
    st, payload = app.api_ingest_save({"company_id": "co", "session_dir": session_dir})
    assert st == 200 and payload["saved"]
    st, payload = app.api_ingest_save({"company_id": "co", "session_dir": session_dir})
    assert st == 409
    assert "已存在" in payload["error"]
    existing = payload["existing"]
    assert existing["display_name"] and existing["source_sha256"] and existing["imported_at"]


def test_ingest_save_explicit_overwrite_succeeds(tmp_path):
    """显式 overwrite=True 才允许覆盖旧主体（不可再生数据永不静默覆盖）。"""
    app, session_dir = _ingested_session(tmp_path)
    assert app.api_ingest_save({"company_id": "co", "session_dir": session_dir})[0] == 200
    st, payload = app.api_ingest_save(
        {"company_id": "co", "session_dir": session_dir, "overwrite": True})
    assert st == 200 and payload["saved"]


def test_list_enterprises_skips_broken_dirs(tmp_path):
    """/api/enterprises：坏目录（缺件/坏 JSON）跳过不炸，完整体给出摘要字段。"""
    app = make_app(tmp_path)
    assert app.api_enterprises() == (200, [])
    root = app.enterprises_root
    (root / "half_baked").mkdir(parents=True)  # 缺 ingest.json/profile.json
    good = root / "good_co"
    good.mkdir(parents=True)
    (good / "ingest.json").write_text(
        json.dumps({"imported_at": "2026-11-29T00:00:00", "source_sha256": "ab" * 8}),
        encoding="utf-8")
    (good / "profile.json").write_text(json.dumps(
        {"display_name": "好主体", "company_id": "good_co",
         "statements": [{"fiscal_year": 2024}, {"fiscal_year": 2023}]}),
        encoding="utf-8")
    st, items = app.api_enterprises()
    assert st == 200 and len(items) == 1  # half_baked 被跳过
    assert items[0]["company_id"] == "good_co"
    assert items[0]["fiscal_years"] == [2024, 2023]


# ── results 索引容错（历史页数据源）──


def test_results_index_skips_corrupt_and_sorts_desc(tmp_path):
    """results 索引：半截/损坏 JSON 跳过；按 mtime 倒序；旧格式无 data_source → None。"""
    app = make_app(tmp_path)
    rd = tmp_path / "results"
    rd.mkdir()
    (rd / "broken.json").write_text("{oops", encoding="utf-8")
    (rd / "old.json").write_text(
        json.dumps({"run": {"company_id": "old", "as_of_date": "2026-01-01"}}),
        encoding="utf-8")
    (rd / "new.json").write_text(json.dumps(
        {"run": {"company_id": "new", "as_of_date": "2026-02-01"},
         "data_source": "fixture"}), encoding="utf-8")
    os.utime(rd / "old.json", (1, 1))  # old 更旧
    st, rows = app.api_results()
    assert st == 200
    assert [r["file"] for r in rows] == ["new.json", "old.json"]  # broken 不进索引
    assert rows[0]["data_source"] == "fixture" and rows[1]["data_source"] is None


def test_result_file_corrupt_json_returns_500(tmp_path):
    """results 白名单内的文件若损坏 → 500 + 可读指引（半截文件不该被当成正常结果返回）。"""
    app = make_app(tmp_path)
    rd = tmp_path / "results"
    rd.mkdir()
    (rd / "demo.json").write_text("{oops", encoding="utf-8")
    st, payload = app.api_result_file("demo.json")
    assert st == 500 and "损坏" in payload["error"] and "demo.json" in payload["error"]


# ── companies 目录容错 ──


def test_companies_skips_dirs_without_profile(tmp_path):
    """夹具主体目录缺 profile.json 不进列表（半截目录不炸接口）。"""
    froot = tmp_path / "fixtures"
    shutil.copytree(BASE_PROFILE.parent, froot / "companies" / "copied_co")
    (froot / "companies" / "empty_dir").mkdir()
    app = make_app(tmp_path, fixtures_root=froot)
    st, rows = app.api_companies()
    assert st == 200 and [r["id"] for r in rows] == ["copied_co"]
    assert rows[0]["profile"]["display_name"]


# ── POST /api/run 边界 ──


def test_run_requires_company(tmp_path):
    """未指定测评主体 → 400（契约：入参必带 company）。"""
    app = make_app(tmp_path)
    st, payload = app.api_run({})
    assert st == 400 and "未指定测评主体" in payload["error"]


def test_run_corrupt_profile_with_overrides_400(tmp_path):
    """主体底表损坏（profile.json 非 JSON）且带补录 → 400 主体底表数据损坏，不落半截文件。"""
    froot = tmp_path / "fixtures"
    (froot / "companies" / "broken_co").mkdir(parents=True)
    (froot / "companies" / "broken_co" / "profile.json").write_text("{oops",
                                                                    encoding="utf-8")
    app = make_app(tmp_path, fixtures_root=froot)
    st, payload = app.api_run(
        {"company": "broken_co", "as_of": "2026-06-30",
         "overrides": {"documentary": {"operating_years": 5}}})
    assert st == 400 and "主体底表数据损坏" in payload["error"]
    assert not list((tmp_path / "results").glob("*.json"))

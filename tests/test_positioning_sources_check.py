"""段②原文库一致性检查（scripts/cut_positioning_sources.py --check）的回归测试。

锁两个与条文内容无关、却会让逐字节比对误报的易变项（CI 门禁第 4 步）：
1. `extracted_at` 是生成当天日期——不归一化则检查只在生成日当天通过；
2. `source_ref` 的路径分隔符随操作系统——已入库文件在 Windows 上生成，CI 在 Linux。
另锁生成器本身：`source_ref` 一律输出 POSIX 分隔符，今后重生成的文件跨平台可复现。
"""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "cut_positioning_sources.py"


def _load():
    # 读 PDF 源文件需要；未装则跳过（CI 门禁单独跑 --check，不依赖本测试）
    pytest.importorskip("pymupdf")
    spec = importlib.util.spec_from_file_location("cut_positioning_sources", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_canonical_ignores_extraction_date():
    mod = _load()
    committed = "  extracted_at: '2026-11-13'\n"
    regenerated = "  extracted_at: '2026-11-28'\n"
    assert mod._canonical(committed) == mod._canonical(regenerated)


def test_canonical_ignores_source_ref_separator():
    mod = _load()
    # Windows 生成：JSON 串里每个分隔符是转义后的双反斜杠
    windows = 'source_ref: \'["raw\\\\legal_docs_20261113\\\\a.pdf"]\'\n'
    posix = 'source_ref: \'["raw/legal_docs_20261113/a.pdf"]\'\n'
    assert mod._canonical(windows) == mod._canonical(posix)
    # 只动 source_ref 行：正文里的双反斜杠照常参与比对
    body_windows = "    text: 'a\\\\b'\n"
    body_posix = "    text: 'a/b'\n"
    assert mod._canonical(body_windows) != mod._canonical(body_posix)


def test_generator_emits_posix_source_ref():
    mod = _load()
    laws = mod.build()
    assert laws
    for law in laws.values():
        paths = json.loads(law["source_ref"])
        assert "\\" not in law["source_ref"]
        assert all((REPO / p).exists() for p in paths), law["source_ref"]


def test_check_passes_against_committed_library(monkeypatch):
    """已入库的段②原文库与源文件一致——CI 门禁第 4 步在任何日期、任何操作系统上都应通过。"""
    mod = _load()
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), "--check"])
    assert mod.main() == 0

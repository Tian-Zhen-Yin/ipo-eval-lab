"""verify_repo 一键门禁（N1）的测试：泄漏守卫纯函数 + 守卫集成 + 步骤防漂移。

对应工单 .scratch/night-run/issues/N1-verify-repo.md 的 TDD 一节：
- 路径/内容规则写成纯函数，与 git 读操作分开；
- 守卫对象是「已暂存 ∪ 本分支相对 master 变更」，master 上已跟踪的
  .scratch/ui-runs/ 不在 diff 里，天然不误报（集成测试锁 git 读编排）。

密钥样例一律字符串拼接构造——源码里不得出现完整特征串，否则守卫会命中
自己的测试文件（本文件也在 master...HEAD diff 的新增行里）。
"""

import importlib.util
import re
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "verify_repo.py"
CI = REPO / ".github" / "workflows" / "ci.yml"


def _load():
    spec = importlib.util.spec_from_file_location("verify_repo", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _private_key_sample():
    # 拼接构造完整特征串；源码行本身不匹配守卫的正则
    return "-----" + "BEGIN " + "RSA " + "PRIVATE KEY" + "-----"


# ---------- 路径规则 ----------

def test_path_rules_hit_every_forbidden_class():
    mod = _load()
    hits = mod.check_paths([
        "enterprises/x/profile.json",
        "results/night-run/r.md",
        ".scratch/ingest/a.pdf",
        ".scratch/ingest-uploads/a.pdf",
        ".scratch/ui-runs/run1/profile.json",
        ".env",
        "config/.env.production",
        "certs/server.pem",
        "certs/server.key",
        "certs/server.p12",
        "certs/server.pfx",
    ])
    joined = "\n".join(hits)
    for needle in (
        "enterprises/", "results/", ".scratch/ingest/", ".scratch/ingest-uploads/",
        ".scratch/ui-runs/", ".env ", ".env.*", "*.pem", "*.key", "*.p12", "*.pfx",
    ):
        assert needle in joined, needle


def test_path_rules_allow_safe_paths():
    mod = _load()
    assert mod.check_paths([
        "fixtures/companies/x/profile.json",
        ".env.example",
        "tests/test_foo.py",
        "scripts/verify_repo.py",
    ]) == []


def test_path_rules_report_every_matching_rule():
    mod = _load()
    hits = mod.check_paths(["enterprises/x/server.pem"])
    assert any(h.startswith("enterprises/") for h in hits), hits
    assert any(h.startswith("*.pem") for h in hits), hits


# ---------- 内容规则 ----------

def test_content_rules_hit_all_four_signatures():
    mod = _load()
    samples = [
        "sk-" + "a" * 20,
        "AKIA" + "IOSFODNN7EXAMPLE",
        "ghp_" + "b" * 30,
        _private_key_sample(),
    ]
    for sample in samples:
        text = (
            "diff --git a/f b/f\n"
            "--- a/f\n"
            "+++ b/f\n"
            "@@ -0,0 +1,1 @@\n"
            "+" + sample + "\n"
        )
        hits = mod.scan_diff_text(text)
        assert len(hits) == 1, (hits)


def test_content_rules_ignore_context_minus_and_header_lines():
    mod = _load()
    sample = "AKIA" + "IOSFODNN7EXAMPLE"
    text = (
        "diff --git a/x.py b/x.py\n"
        "index 111..222 100644\n"
        "--- a/x.py\n"
        "+++ b/x.py\n"
        "@@ -1,2 +1,2 @@\n"
        " context " + sample + "\n"
        "-" + sample + "\n"
        "+clean\n"
    )
    assert mod.scan_diff_text(text) == []


def test_content_rules_report_file_and_new_line_number():
    mod = _load()
    sample = "ghp_" + "c" * 30
    text = (
        "diff --git a/a.txt b/a.txt\n"
        "--- a/a.txt\n"
        "+++ b/a.txt\n"
        "@@ -1,2 +1,3 @@\n"
        " ctx\n"
        "-old\n"
        "+new\n"
        "diff --git a/b.env b/b.env\n"
        "--- a/b.env\n"
        "+++ b/b.env\n"
        "@@ -10,3 +10,4 @@\n"
        " ctx\n"
        "+" + sample + "\n"
    )
    assert mod.scan_diff_text(text) == ["ghp_ 令牌 命中 b.env:11"]


# ---------- 守卫集成（临时仓库，不在真实仓库里暂存禁入路径） ----------

def _git(repo, *args):
    subprocess.run(
        ["git", *args], cwd=str(repo), check=True, capture_output=True, text=True
    )


def _init_repo(tmp_path):
    _git(tmp_path, "init", "-b", "master")
    _git(tmp_path, "config", "user.email", "guard@test")
    _git(tmp_path, "config", "user.name", "guard")
    (tmp_path / "README.md").write_text("baseline\n", encoding="utf-8")
    _git(tmp_path, "add", "README.md")
    _git(tmp_path, "commit", "-m", "init")


def test_guard_reports_hit_for_staged_enterprises_file(tmp_path):
    mod = _load()
    _init_repo(tmp_path)
    target = tmp_path / "enterprises" / "x"
    target.mkdir(parents=True)
    (target / "profile.json").write_text("{}\n", encoding="utf-8")
    _git(tmp_path, "add", "enterprises/x/profile.json")
    hits = mod.run_leak_guard(tmp_path)
    assert any(h.startswith("enterprises/") for h in hits), hits


def test_guard_is_silent_for_staged_normal_file(tmp_path):
    mod = _load()
    _init_repo(tmp_path)
    (tmp_path / "notes.txt").write_text("hello\n", encoding="utf-8")
    _git(tmp_path, "add", "notes.txt")
    assert mod.run_leak_guard(tmp_path) == []


def test_guard_fails_closed_when_git_fails(tmp_path):
    """git 读操作失败（这里模拟仓库里没有 master 分支）必须报失败，不能静默当成零命中。"""
    mod = _load()
    _init_repo(tmp_path)
    _git(tmp_path, "branch", "-m", "master", "trunk")
    with pytest.raises(mod.GuardGitError):
        mod.run_leak_guard(tmp_path)


# ---------- 步骤防漂移 ----------

def test_steps_match_ci_workflow():
    """本脚本调用的每个 scripts/*.py 都必须出现在 ci.yml 里。

    注意：这里扫的是整份源码，文档字符串里写了 scripts/x.py 也会被计入——
    verify_repo.py 里除步骤定义外不要出现脚本路径字样。
    """
    _load()
    ci_scripts = set(re.findall(r"python\s+(scripts/[\w]+\.py)", CI.read_text(encoding="utf-8")))
    used = set(re.findall(r"scripts/[\w]+\.py", SCRIPT.read_text(encoding="utf-8")))
    assert used, "verify_repo 源码里没找到任何 scripts/*.py"
    assert used <= ci_scripts, used - ci_scripts

"""一键门禁：本地同源复现 .github/workflows/ci.yml 的九步检查，外加泄漏守卫（N1）。

十步依次执行，任何一步失败则最终退出码 1。第 1~9 步与 ci.yml 逐步同名、
同命令；第 10 步泄漏守卫扫「已暂存 ∪ 本分支相对 master 变更」里的禁入路径
与新增行中的密钥特征。判定逻辑写成纯函数（check_paths / scan_diff_text），
git 读操作只集中在 run_leak_guard。

工单：夜间 N1。用法：用仓库 venv 的 python 运行本文件（子进程一律在仓库根运行，与当前目录无关）。
"""

import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

# ci.yml 第 2 步「规则库 strict 加载」的内联 Python，原样搬运。
_STRICT_LOAD_SNIPPET = """\
from pathlib import Path
from ipo_eval_lab.rulebook import load_rulebook
r = load_rulebook(Path('rulebook'), strict_global=True)
n = sum(len(g.shared_clauses) + sum(len(b.clauses) for b in g.branches)
        for g in r.rulebook.groups)
assert not r.warnings, r.warnings
print(f'OK: {len(r.rulebook.groups)} groups / {n} clauses / 0 warnings')
"""

# ---------- 泄漏守卫：纯函数（输入路径列表 / diff 文本，输出命中报告行） ----------

# 禁入路径：目录前缀（仓库根相对路径）
_DIR_PATH_RULES = (
    "enterprises/",
    "results/",
    ".scratch/ingest/",
    ".scratch/ingest-uploads/",
    ".scratch/ui-runs/",
)
# 禁入路径：文件后缀
_EXT_PATH_RULES = (".pem", ".key", ".p12", ".pfx")

# 密钥特征：(报告用规则名, 正则)。只扫 diff 新增行。
SECRET_PATTERNS = (
    ("私钥块", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("sk- 密钥", re.compile(r"sk-[A-Za-z0-9]{20,}")),
    ("AKIA 密钥", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("ghp_ 令牌", re.compile(r"ghp_[A-Za-z0-9]{30,}")),
)

_HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")


def check_paths(paths):
    """路径规则：输入仓库根相对路径列表，输出命中报告行列表。"""
    hits = []
    for raw in paths:
        p = raw[2:] if raw.startswith("./") else raw
        for rule in _DIR_PATH_RULES:
            if p.startswith(rule):
                hits.append(f"{rule} 命中 {p}")
        base = p.rsplit("/", 1)[-1]
        for ext in _EXT_PATH_RULES:
            if base.endswith(ext):
                hits.append(f"*{ext} 命中 {p}")
        if base == ".env":
            hits.append(f".env 命中 {p}")
        elif base.startswith(".env.") and base != ".env.example":
            hits.append(f".env.*（.env.example 除外） 命中 {p}")
    return hits


def scan_diff_text(diff_text):
    """内容规则：输入 git diff 文本，只扫新增行（'+' 开头、非 '+++'）。"""
    hits = []
    path = None
    in_hunk = False
    new_lineno = 0
    for line in diff_text.splitlines():
        if line.startswith("diff --git "):
            m = re.match(r"^diff --git a/(.*) b/(.*)$", line)
            path = m.group(2) if m else None
            in_hunk = False
            continue
        m = _HUNK_RE.match(line)
        if m:
            in_hunk = True
            new_lineno = int(m.group(1))
            continue
        if not in_hunk:
            continue  # hunk 头外的 ---/+++ 与 index 行不参与
        if line.startswith("-"):
            continue  # 旧侧行不推进新侧行号
        if line.startswith("+") and not line.startswith("+++"):
            for name, rx in SECRET_PATTERNS:
                if rx.search(line):
                    hits.append(f"{name} 命中 {path or '?'}:{new_lineno}")
            new_lineno += 1
        elif line.startswith(" ") or not line:
            new_lineno += 1
    return hits


class GuardGitError(RuntimeError):
    """git 读操作失败。守卫按失败处理——宁可误报，不可静默放行。"""


def run_leak_guard(repo=REPO):
    """守卫编排：读 git 两处路径与两份 diff，纯函数判定，去重后返回命中列表。

    git 命令失败（如仓库里没有 master 分支）抛 GuardGitError，由调用方判为失败。
    """

    def git_out(*args):
        proc = subprocess.run(
            ["git", *args], cwd=str(repo), capture_output=True, text=True
        )
        if proc.returncode != 0:
            detail = (proc.stderr or proc.stdout).strip()[:200]
            raise GuardGitError(f"git {' '.join(args)} 失败：{detail}")
        return proc.stdout

    staged_names = git_out("diff", "--cached", "--name-only").splitlines()
    branch_names = git_out("diff", "--name-only", "master...HEAD").splitlines()
    hits = check_paths(staged_names + branch_names)
    hits += scan_diff_text(git_out("diff", "--cached"))
    hits += scan_diff_text(git_out("diff", "master...HEAD"))
    return list(dict.fromkeys(hits))


# ---------- 步骤执行 ----------

def _run(argv, timeout):
    """跑子进程，返回 (是否通过, 失败明细行列表)。"""
    try:
        proc = subprocess.run(
            argv, cwd=str(REPO), capture_output=True, text=True,
            timeout=timeout, errors="replace",
        )
    except subprocess.TimeoutExpired:
        return False, [f"超时（>{timeout}s）"]
    if proc.returncode == 0:
        return True, []
    out = (proc.stdout or "") + (proc.stderr or "")
    lines = [ln for ln in out.strip().splitlines() if ln.strip()]
    detail = lines[-1][:200] if lines else f"退出码 {proc.returncode}"
    return False, [detail]


def _script_step(script, *args):
    return lambda: _run([sys.executable, script, *args], timeout=600)


def _step_pytest():
    return _run([sys.executable, "-m", "pytest", "-q"], timeout=1500)


def _step_strict_load():
    return _run([sys.executable, "-c", _STRICT_LOAD_SNIPPET], timeout=300)


def _step_adjudication():
    ok, lines = _run([sys.executable, "scripts/apply_adjudication_p5b.py"], timeout=600)
    if not ok:
        return False, lines
    quiet = subprocess.run(
        ["git", "diff", "--quiet", "--",
         "calibration/l1a/output/candidates_amended.jsonl"],
        cwd=str(REPO), capture_output=True, text=True,
    )
    if quiet.returncode != 0:
        return False, ["候选库与生成器不一致：apply_adjudication_p5b.py 重跑后 git diff 非空"]
    return True, []


def _step_leak_guard():
    try:
        hits = run_leak_guard()
    except GuardGitError as exc:
        return False, [str(exc)]
    return (not hits), hits


STEPS = (
    ("pytest 全量", _step_pytest),
    ("规则库 strict 加载", _step_strict_load),
    ("法条库与原文库一致", _script_step("scripts/build_legal_library.py", "--check")),
    ("段② 原文库与源文件一致", _script_step("scripts/cut_positioning_sources.py", "--check")),
    ("裁定补丁幂等（P5b）", _step_adjudication),
    ("段② 候选幂等", _script_step("scripts/build_positioning_candidates.py", "--check")),
    ("段① 候选幂等", _script_step("scripts/build_issuance_candidates.py", "--check")),
    ("IPO 桥接幂等", _script_step("scripts/bridge_midas_aliases.py", "--check")),
    ("L7 trace 对拍（三张守恒表）", _script_step("scripts/trace_check.py", "--check")),
    ("泄漏守卫", _step_leak_guard),
)


def main():
    failed = 0
    for name, fn in STEPS:
        ok, details = fn()
        if ok:
            print(f"[PASS] {name}")
        else:
            failed += 1
            for detail in details:
                print(f"[FAIL] {name} — {detail}")
    print(f"总计: {len(STEPS) - failed}/{len(STEPS)} 通过，{failed} 失败")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

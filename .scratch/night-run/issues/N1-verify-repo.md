# N1：verify_repo 一键门禁 + 泄漏守卫

- blockers：无（首张工单）
- 决策依据：`.github/workflows/ci.yml`（九步门禁的权威定义，本工单只做本地同源，不改它）；ADR-0013（企业数据不入 git）

## 背景

巡检验收「只认仓库事实」，需要一条命令回答「仓库现在是绿的，且没有把不该入库的东西带进来」。现状：CI 的九步散在 `ci.yml` 里，本地要逐条手敲；泄漏防护只有 `.gitignore`，没有内容级检查。远端 CI 目前跑不起来（4 次运行 0 个 job），所以本地这条命令是夜间唯一的门禁。

## 任务

### 1. `scripts/verify_repo.py`

依次执行下列九步（与 `ci.yml` 逐步同名、同命令），任何一步失败则最终退出码为 1：

1. `python -m pytest -q`
2. 规则库 strict 加载（照 `ci.yml` 第 2 步的内联 Python）
3. `scripts/build_legal_library.py --check`
4. `scripts/cut_positioning_sources.py --check`
5. 裁定补丁幂等：运行 `scripts/apply_adjudication_p5b.py`，随后 `git diff --quiet -- calibration/l1a/output/candidates_amended.jsonl`，有差异即失败
6. `scripts/build_positioning_candidates.py --check`
7. `scripts/build_issuance_candidates.py --check`
8. `scripts/bridge_midas_aliases.py --check`
9. `scripts/trace_check.py --check`
10. 泄漏守卫（见下）

输出：每步一行 `[PASS]` / `[FAIL] <步骤名> — <最后一行输出或失败原因>`，末尾一行总计。子进程一律用 `sys.executable`、`cwd` = 仓库根（`Path(__file__).resolve().parents[1]`）。

### 2. 泄漏守卫

守卫对象 = 两处路径的并集：`git diff --cached --name-only`（已暂存）与 `git diff --name-only master...HEAD`（本分支相对 master 新增或修改的文件）。

- **路径规则**（命中即失败）：`enterprises/`、`results/`、`.scratch/ingest/`、`.scratch/ingest-uploads/`、`.scratch/ui-runs/`、`.env`、`.env.*`（`.env.example` 除外）、`*.pem`、`*.key`、`*.p12`、`*.pfx`。
- **内容规则**（命中即失败）：对上述两处的 diff 文本（`git diff --cached` 与 `git diff master...HEAD`）扫描密钥特征：`-----BEGIN [A-Z ]*PRIVATE KEY-----`、`sk-[A-Za-z0-9]{20,}`、`AKIA[0-9A-Z]{16}`、`ghp_[A-Za-z0-9]{30,}`。只看**新增行**（以 `+` 开头、不以 `+++` 开头）。
- 报告每条命中：`[FAIL] 泄漏守卫 — <规则> 命中 <路径或行号>`。

注意：`master` 上已跟踪的 `.scratch/ui-runs/` 文件不属于「相对 master 新增」，不应误报。

## TDD

`tests/test_verify_repo.py` 先红。守卫的判定逻辑写成纯函数（输入路径列表 / diff 文本，输出命中列表），与 git 读操作分开。

- 路径规则：每类禁入路径至少一例命中；`fixtures/companies/x/profile.json`、`.env.example`、`tests/test_foo.py` 不命中。
- 内容规则：四种密钥特征各一例命中；`+++ b/x.py` 行、不含特征的普通行不命中。**测试里的密钥样例必须用字符串拼接构造**，源码里不得出现完整特征串，否则守卫会命中你自己的测试文件。
- 守卫集成：在 `tmp_path` 里 `git init` 一个临时仓库并做一次基线提交，再暂存一个 `enterprises/x/profile.json`，守卫报告命中；暂存普通文件时不报。
- 步骤防漂移：从 `ci.yml` 文本里取所有 `python scripts/....py` 脚本名，断言本脚本里每个被调用的 `scripts/*.py` 都在其中。

## 验收

1. 在干净工作树上 `.venv/bin/python scripts/verify_repo.py` 退出码 0，十行 `[PASS]`。
2. `git status --porcelain -- rulebook/` 为空（门禁没碰规则库）。
3. 临时仓库演示：按 TDD 第三条的方式在一个系统临时目录的临时仓库里制造一次命中，命令与输出贴进 `reports/N1.md`。**不要在真实仓库里暂存任何禁入路径来做这个演示。**
4. pytest 全绿，数量 ≥ 401 + 新增测试数。

## 允许改动

`scripts/verify_repo.py`、`tests/test_verify_repo.py`、`.scratch/night-run/STATE.md`、`.scratch/night-run/reports/N1.md`。

## 出界

不改 `.github/workflows/ci.yml`；不改任何被检查的脚本；不处理远端 CI 为什么 0 个 job（需要用户登录看）。

## 不确定时

`ci.yml` 与本工单描述不一致时以 `ci.yml` 为准，并在 `reports/N1.md` 写明差异。

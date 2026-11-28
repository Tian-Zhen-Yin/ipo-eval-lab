# N3：覆盖率基线 + 补测

- blockers：N1
- 决策依据：设计 0008（工程细节）；设计 0003（校准管线，`calibration/pipeline.py` 的语义来源）；设计 0010（webui API 契约）

## 背景

粗测语句行覆盖约 88%，最薄的三处：`ipo_eval_lab/calibration/pipeline.py`（28%）、`ipo_eval_lab/calibration/__main__.py`（65%）、`ipo_eval_lab/webui.py`（69%）。这三处恰好是「串起全流程」的层，最值得有回归保护。**本工单只加测试，不改实现。**

## 任务

### 1. 基线

- 若 `.venv` 里有 `coverage` 包：`.venv/bin/python -m coverage run -m pytest -q` 后 `coverage report --include="ipo_eval_lab/*"`，记录逐文件语句行覆盖率。
- 没有（目前没有，**也不要装**）：用标准库 `trace`，临时脚本放系统临时目录，口径与数字记进 `reports/N3.md`，并注明「偏保守」。

### 2. 补测

按薄弱顺序给下列模块补 pytest 测试，一个模块一个新测试文件：

- `ipo_eval_lab/calibration/pipeline.py` → `tests/test_calibration_pipeline_flow.py`
- `ipo_eval_lab/webui.py` → `tests/test_webui_edges.py`
- `ipo_eval_lab/calibration/__main__.py` → `tests/test_calibration_cli_edges.py`

每条测试的断言必须来自实现代码与对应设计文档，测的是行为（返回值、状态、副作用），不是「函数能被调用」。webui 的测试沿用现有做法：测 handler 纯函数，不起真 socket（参考 `tests/test_webui.py`）。

### 3. 发现疑似 bug

测试如果揭示实现与设计或文档不一致：**不修实现**。写一条 `@pytest.mark.xfail(strict=True, reason="疑似 bug：<一句话>")` 的测试钉住，并记进 `STATE.md`「发现的疑似 bug」。

## 验收

1. `.venv/bin/python scripts/verify_repo.py` 退出码 0。
2. `reports/N3.md` 里有基线与补测后的逐文件覆盖率对照（至少这三个模块）。
3. `git diff --name-only master...HEAD -- ipo_eval_lab/` 为空（实现零改动）。
4. 新增测试里没有「只断言不抛异常」的空测试；每条测试有一行中文说明测的是哪条行为。

## 允许改动

`tests/test_calibration_pipeline_flow.py`、`tests/test_webui_edges.py`、`tests/test_calibration_cli_edges.py`、`.scratch/night-run/STATE.md`、`.scratch/night-run/reports/N3.md`。

## 出界

不改任何实现；不装依赖；不追求 100%，目标是把这三个模块补上去，补不上去的写清原因；不做变异测试。

## 不确定时

某条行为的设计依据找不到 → 不写那条测试，在 `reports/N3.md` 列出「缺依据的行为」。

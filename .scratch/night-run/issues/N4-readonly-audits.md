# N4：只读审计报告（webui 攻击面 / 导入器健壮性）

- blockers：N1
- 决策依据：ADR-0012（本地轻服务的既定安全边界：只绑回环地址、不做鉴权与并发——单用户本地工具）；ADR-0013 修订 1（上传护栏：仅 .xlsx、请求体上限、文件名白名单）

## 背景

webui 现在能接收上传、能保存企业主体、能触发引擎，是整个项目唯一对外（哪怕是本机）开口的地方；导入器直接吃客户给的 Excel。两处都没有经过系统性的对抗性检查。**本工单只出报告，不改代码。**

报告落在 `results/night-run/`（该目录不入 git，发布前由用户过目）。

## 任务

### N4a · webui 本地服务攻击面

读 `ipo_eval_lab/webui.py`、`ipo_eval_lab/ingest/`、`ui/app/js/api.js`、`ui/app/js/page-ingest.js`，逐项核对并写 `results/night-run/N4a-webui-attack-surface.md`：

- 每个端点：方法、路径、输入来源、校验、失败时的状态码与响应体。
- 上传护栏是否如 ADR-0013 修订 1 所述（扩展名、体积上限、文件名净化）；超限或畸形请求的失败方式。
- 静态文件服务的路径归一化（目录穿越）。
- 覆盖保护：`--overwrite` 语义在 webui 侧的等价物，能否被绕过。
- 本地服务的跨站风险：恶意网页向 `127.0.0.1` 发 POST（简单请求跨站）、DNS rebinding；服务端是否校验 `Origin` / `Host` / `Content-Type`。
- 错误响应是否泄漏本地路径或堆栈。

每条发现：严重度（高 / 中 / 低）、`文件:行号` 证据、为什么是问题、建议修法（一句话）。先对照 ADR-0012 判断是否属于「已接受的风险」，是则标注。

### N4b · 导入器对畸形 xlsx 的健壮性

在系统临时目录里生成一批畸形或边界输入，逐个喂给 `import_profile(xlsx_path, company_id, out_root=<临时目录>)`，记录结果（`ok` / `violations` / 抛异常及异常类型 / 耗时），写 `results/night-run/N4b-importer-robustness.md`。

至少覆盖：非 xlsx 内容改扩展名；截断的 zip；空工作簿；缺 sheet；单元格为公式、文本数字、科学计数法、超大整数、负数、日期；重复表头；合并单元格；远超模板的空行（如 5 万行）；恰好在体积上限附近的文件。

**必须传 `out_root`** 指向临时目录——默认落盘位置 `.scratch/ingest/` 是红线路径。判定标准：任何「未捕获异常且状态不是 `violations`」都算缺陷；正常返回 `violations` 不算。

## 验收

1. 两份报告存在，N4a 的每条发现有 `文件:行号`；N4b 有逐输入的结果表。
2. `git status --porcelain` 里除本工单的 STATE、`reports/N4.md` 外无变化；`git diff --name-only master...HEAD -- ipo_eval_lab/ ui/` 为空。
3. `.scratch/ingest/`、`.scratch/ingest-uploads/`、`enterprises/` 下没有新文件（记录运行前后的目录列表对比）。
4. `.venv/bin/python scripts/verify_repo.py` 退出码 0。
5. `reports/N4.md`：两份报告的路径，加各自最重要的 3 条发现（一句话一条）。

## 允许改动

`results/night-run/N4a-webui-attack-surface.md`、`results/night-run/N4b-importer-robustness.md`（不入 git）、`.scratch/night-run/STATE.md`、`.scratch/night-run/reports/N4.md`。

## 出界

不改代码；不启动浏览器；不起 webui 服务（只读代码，加直接调用 Python 函数）；模糊测试用的生成脚本放系统临时目录，不入库。

## 不确定时

某项无法在不启动服务的前提下核实 → 在报告里标「需运行时验证」，不要为了验证去起服务。

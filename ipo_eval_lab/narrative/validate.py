"""层④叙述校验器：result.json 契约的机械检查（纯 Python，零 AI / 零依赖 / 不碰盘）。

校验对象是**外部叙述 agent 的产物**（设计 0004 §6：agent 的全部输入是
result.json；本模块检查其输出是否守约）。规则（ADR-0014 草稿 / 工单 W1）：

- R1 禁语（硬）：`forbidden_claims` 的禁令主张不得出现在叙述里。条目形如
  「禁「符合发行条件」——只能说…」——**被禁的是 禁「…」 引号内的主张**；
  无 禁「…」 结构的条目按整条子串匹配（保守回退）。
- R2 免责声明（硬）：`disclaimers` 每条必须**逐字**出现（大小写/空白不归一）。
- R3 引用可解析（硬）：每个引用记号必须指向 citation_index 的 leaf_id 或
  units 的 unit_id。记号格式见 `REF_MARK`（模块级常量，改格式只动这里）。
- R4 数字有出处（硬）：叙述里的每个数字必须能由 facts.checks[] 与
  layers.gap 的数值字段变体得出（原值 / ÷1e4 / ÷1e8 保留 1~2 位小数 / ×100）。
  年份、日期、引用记号内、章节序号、标识符内、**已义务引用的免责声明内**的
  数字不计（免责声明是机器规定的义务文本，其数字来自 handoff 契约本身）。
- R5 进度不进叙述（警告）：含「进度/完成度/得分/分」的句子里出现与任一套
  `progress` 相同的整数 → 违例。警告级：不翻转 `ok`（分级处置，ADR-0014 Q4）。

`ok` = 无 R1~R4 硬违例；`violations[]` 元素形如 `{"rule", "message", "span"?}`。
局限（R4 误报/漏报示例）见 ADR-0014 与 reports/W1.md。
"""
from __future__ import annotations

import re
from typing import Any

# ── Q3 引用记号（模块级常量：改记号格式只动这三行）─────────────────

REF_MARK = "[[ref:{ident}]]"     # 推荐记号的文档形态
_REF_RE = re.compile(r"\[\[ref:([^\]\s]+)\]\]")

# ── 数字提取与排除 ──────────────────────────────────────────────

_NUM_RE = re.compile(r"-?\d{1,3}(?:,\d{3})+(?:\.\d+)?|-?\d+(?:\.\d+)?\s*(?:亿元|万元|亿|万|%|元)?")
_UNIT_MULT = {"亿": 1e8, "万元": 1e4, "万": 1e4, "亿元": 1e8, "元": 1.0}
# 「不计」类目（工单 R4：年份、日期、引用记号内、章节序号）
_DATE_RE = re.compile(r"\d{4}[-/.]\d{1,2}(?:[-/.]\d{1,2})?")   # 2026-06-30 / 2026/6/30
_YEAR_RE = re.compile(r"(?:19|20)\d{2}")                        # 年份（本域内 19xx/20xx 一律按年份）
_DOTTED_RE = re.compile(r"\d+(?:\.\d+){2,}")                    # 3.1.2 章节序号 / 法条号
_IDENT_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_.-]*")  # bse_g1_c0_l1 / rb-2026.11 等标识符
_BANNED_RE = re.compile(r"禁「([^」]+)」")                        # R1：禁「主张」的引号内主张
_R5_WORDS = ("进度", "完成度", "得分", "分")
_SENT_SPLIT_RE = re.compile(r"[。！？!?\n]")


def _norm(s: str) -> str:
    """R1 口径：去全部空白 + 小写（工单：忽略大小写与空白差异）。"""
    return re.sub(r"\s+", "", s).lower()


def _span_overlap(start: int, end: int, spans: list[tuple[int, int]]) -> bool:
    return any(s <= start and end <= e for s, e in spans)


def _number_variants(v: float) -> set[float]:
    """候选值的全部合法变体（工单 R4）：原值 + ÷1e4 / ÷1e8 保留 1~2 位小数 + ×100。"""
    out: set[float] = set()

    def add(x: float) -> None:
        if x == x and abs(x) != float("inf"):
            out.add(round(x, 12) + 0.0)  # 归一 -0.0

    add(v)
    for div in (1e4, 1e8):
        d = v / div
        add(d)
        add(round(d, 1))
        add(round(d, 2))
    p = v * 100
    add(p)
    add(round(p, 1))
    add(round(p, 2))
    return out


def _candidate_values(result: dict) -> set[float]:
    """R4 出处候选：facts.checks[] 与 layers.gap 的数值字段（工单指定范围）。"""
    vals: list[Any] = []
    for c in (result.get("facts") or {}).get("checks", []) or []:
        vals += [c.get("value"), c.get("diff"), c.get("gap_ratio")]
        thr = c.get("threshold") or {}
        if isinstance(thr, dict):
            vals.append(thr.get("value"))
    gap = ((result.get("layers") or {}).get("gap") or {})
    for s in gap.get("sets", []) or []:
        vals += [s.get("progress"), s.get("coverage")]
    for row in gap.get("key_checks", []) or []:
        vals.append(row.get("diff"))
    for row in gap.get("window_roll", []) or []:
        vals += [row.get("required"), row.get("recent_actual"), row.get("k")]
    for row in gap.get("growth_rows", []) or []:
        vals += [row.get("r_low"), row.get("r_high"),
                 row.get("years_low"), row.get("years_high"), row.get("hist_cagr")]
    out: set[float] = set()
    for v in vals:
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            continue
        out |= _number_variants(float(v))
    return out


def _exclusion_spans(result: dict, narrative: str, disclaimers: list[str]) -> list[tuple[int, int]]:
    """R4 不计区段：日期/年份/章节序号/标识符/引用记号/已义务引用的免责声明。"""
    spans: list[tuple[int, int]] = []
    for rex in (_DATE_RE, _YEAR_RE, _DOTTED_RE, _IDENT_RE):
        spans += [m.span() for m in rex.finditer(narrative)]
    spans += [m.span() for m in _REF_RE.finditer(narrative)]
    for d in disclaimers:
        i = narrative.find(d)  # R2 通过的义务文本，其内部数字不追出处
        if i >= 0:
            spans.append((i, i + len(d)))
    return spans


def _check_r4_numbers(
    result: dict, narrative: str, disclaimers: list[str],
) -> list[dict]:
    spans = _exclusion_spans(result, narrative, disclaimers)
    candidates = _candidate_values(result)
    violations: list[dict] = []
    for m in _NUM_RE.finditer(narrative):
        raw = m.group(0)
        if _span_overlap(m.start(), m.end(), spans):
            continue
        num_s, unit = raw.strip(), ""
        mm = re.search(r"(亿元|万元|亿|万|%|元)$", num_s)
        if mm:
            unit = mm.group(1)
            num_s = num_s[: mm.start()].strip()
        try:
            t = float(num_s.replace(",", ""))
        except ValueError:  # 纯单位/空串等
            continue
        if unit == "%":
            probe = t                      # % 记法对 ×100 变体
        else:
            probe = t * _UNIT_MULT.get(unit, 1.0)
        if not any(abs(probe - c) <= 1e-9 * max(1.0, abs(c)) for c in candidates):
            violations.append({
                "rule": "R4",
                "message": f"数字「{raw.strip()}」在 result 数值（facts.checks/layers.gap 及其亿/万/%变体）中找不到出处",
                "span": raw.strip(),
            })
    return violations


def validate(result: dict, narrative: str) -> dict:
    """入口：校验叙述文本。返回 {"ok": bool, "violations": [{"rule","message","span"?}]}。"""
    handoff = (result or {}).get("narrative_handoff") or {}
    forbidden = handoff.get("forbidden_claims") or []
    disclaimers = handoff.get("disclaimers") or []
    units = handoff.get("units") or []
    citation = handoff.get("citation_index") or []
    narrative = narrative or ""
    violations: list[dict] = []

    # R1 禁语（硬）：被禁的是「禁「…」」引号内的主张；无该结构则整条保守回退
    nnorm = _norm(narrative)
    for entry in forbidden:
        claims = _BANNED_RE.findall(entry) or [entry]
        for claim in claims:
            if _norm(claim) and _norm(claim) in nnorm:
                violations.append({
                    "rule": "R1",
                    "message": f"叙述出现禁语主张「{claim}」",
                    "span": claim,
                })

    # R2 免责声明（硬）：逐字出现
    for d in disclaimers:
        if d not in narrative:
            violations.append({
                "rule": "R2",
                "message": "免责声明未逐字出现",
                "span": d,
            })

    # R3 引用可解析（硬）：记号必须指向 citation_index.leaf_id 或 units.unit_id
    valid_ids = {u.get("unit_id") for u in units if u.get("unit_id")}
    valid_ids |= {c.get("leaf_id") for c in citation if c.get("leaf_id")}
    for m in _REF_RE.finditer(narrative):
        if m.group(1) not in valid_ids:
            violations.append({
                "rule": "R3",
                "message": f"引用记号 {m.group(0)} 指向的 id 不在 citation_index/units 中",
                "span": m.group(0),
            })

    # R4 数字有出处（硬）
    violations += _check_r4_numbers(result, narrative, disclaimers)

    hard = [v for v in violations if v["rule"] in ("R1", "R2", "R3", "R4")]

    # R5 进度不进叙述（警告级，不翻转 ok）
    progress_ints = {int(s["progress"]) for s in ((result.get("layers") or {})
                                                  .get("gap") or {}).get("sets", []) or []
                     if isinstance(s.get("progress"), (int, float))
                     and not isinstance(s.get("progress"), bool)}
    if progress_ints:
        for sentence in _SENT_SPLIT_RE.split(narrative):
            if not any(w in sentence for w in _R5_WORDS):
                continue
            for m in _NUM_RE.finditer(sentence):
                num_s = m.group(0).strip()
                if not re.fullmatch(r"-?\d+", num_s):
                    continue
                if int(num_s) in progress_ints:
                    violations.append({
                        "rule": "R5",
                        "message": f"句子含进度/完成度措辞且出现与某套 progress 相同的整数（{num_s}）"
                                   f"——进度不进叙述（E9 / ADR-0007）",
                        "span": sentence.strip()[:80],
                    })
                    break

    order = {"R1": 0, "R2": 1, "R3": 2, "R4": 3, "R5": 4}
    violations.sort(key=lambda v: order.get(v["rule"], 9))
    return {"ok": not hard, "violations": violations}

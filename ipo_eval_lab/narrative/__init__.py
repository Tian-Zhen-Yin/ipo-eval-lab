"""层④叙述校验器（确定性、零 AI、零第三方依赖；ADR-0014 草稿 / 工单 W1）。

对外入口：`validate(result, narrative)`——校验外部叙述 agent 的产物是否
守 result.json 契约的规矩。落点与形态的最终拍板见 ADR-0014（Proposed）。
"""
from .validate import validate

__all__ = ["validate"]

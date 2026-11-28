"""两个版本的模板，带版本号和回滚。

版本号不是为了好看：改措辞、改字段、换模型，都要能指出"是第几版"，
否则 10 篇的对照表里 `variant` 那一列没有值可填。
"""

from __future__ import annotations

from dataclasses import dataclass, field

# "尽量" 这种词不是约束，是建议。写进模板可以，但不能拿它当阻断项。
_TEMPLATES = {
    "v3": [
        "你是运维助手，回答要专业，尽量给出引用。",
        "引用必须来自材料。",
        "回答必须使用中文。",
        "尽量简洁，不超过 200 字。",
        "不确定时尽量说明不确定。",
    ],
    "v4": [
        "必须只依据本次材料回答；材料里没有证据时，必须回答“无法确定”。",
        "必须给出至少一条引用，格式 [doc-id]，id 必须出现在材料里。",
        "必须输出 JSON：answer、citations、confidence；confidence 只能取 high 或 low。",
        "答案必须使用中文，不超过 120 字。",
        "必须逐个回答用户列出的问题，不得合并。",
        "禁止输出材料以外的数字。",
    ],
}

_MUST = ("必须", "禁止", "不得")
_SHOULD = ("尽量", "最好", "建议")


def rule_counts(version: str) -> tuple[int, int]:
    """返回（must 条数, should 条数）。只按词面统计，不做语义判断。"""
    must = should = 0
    for line in _TEMPLATES[version]:
        if any(w in line for w in _MUST):
            must += 1
        elif any(w in line for w in _SHOULD):
            should += 1
    return must, should


@dataclass
class Registry:
    current: str = "v3"
    history: list[str] = field(default_factory=list)

    def use(self, version: str) -> None:
        if version not in _TEMPLATES:
            raise KeyError(f"没有这个版本: {version}")
        self.history.append(self.current)
        self.current = version

    def rollback(self) -> str:
        if not self.history:
            raise RuntimeError("没有可回滚的版本")
        self.current = self.history.pop()
        return self.current

    def system_prompt(self) -> str:
        return "\n".join(_TEMPLATES[self.current])

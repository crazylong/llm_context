"""跨会话记忆的准入：只允许明确类别，必须带来源，必须带期限。

会话内的滚动摘要是临时的，不会自动升级成长期记忆——这是两句边界里更重要的那句。
"""

from __future__ import annotations

from dataclasses import dataclass

ALLOWED = {"confirmed_fact", "task", "artifact"}


class Unauthorized(ValueError):
    """类别不在白名单，或者没有来源。"""


@dataclass
class Fact:
    category: str
    key: str
    text: str
    source: str
    ttl_days: int
    active: bool = True


class FactBook:
    def __init__(self) -> None:
        self._facts: dict[str, Fact] = {}

    def write(self, category: str, key: str, text: str, source: str, ttl_days: int = 30) -> Fact:
        if category not in ALLOWED:
            raise Unauthorized(f"类别 {category!r} 不在白名单 {sorted(ALLOWED)}")
        if not source:
            raise Unauthorized("没有来源的事实不允许写进长期记忆")
        f = Fact(category, key, text, source, ttl_days)
        self._facts[key] = f
        return f

    def forget(self, key: str) -> None:
        """删除要连带失效：摘要里引用它的条目一起不能再出现。"""
        if key in self._facts:
            self._facts[key].active = False

    def active(self) -> list[Fact]:
        return [f for f in self._facts.values() if f.active]


def summary_with(facts: list[Fact]) -> str:
    """把有效事实拼进摘要。已删除的条目不会进——这是"删除联动"的落点。"""
    items = [f"{f.key}={f.text}" for f in facts if f.active]
    return "长期记忆：" + ("；".join(items) if items else "（空）")

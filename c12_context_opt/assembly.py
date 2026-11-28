"""四种装配：全量、去重、裁剪、摘要。

它们不是"优化程度"的四个档位，而是四种不同的取舍：
前三种不丢证据，最后一种会丢，只是丢得便宜。
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Assembly:
    name: str
    tokens: int
    kept: tuple          # 这一轮窗口里还留着的材料 id


def variants() -> list[Assembly]:
    return [
        Assembly("全量", 9000, ("doc-2", "doc-6", "doc-9")),
        Assembly("去重", 7200, ("doc-2", "doc-6", "doc-9")),
        Assembly("裁剪", 4200, ("doc-2", "doc-6", "doc-9")),
        Assembly("摘要", 2600, ("doc-2",)),
    ]


def coverage(cases, kept: tuple) -> int:
    """材料 id 全在 kept 里的用例，算"证据还在"。"""
    return sum(1 for c in cases if set(c.material_ids) <= set(kept))

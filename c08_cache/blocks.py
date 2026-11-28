"""块级前缀模拟：只有完整相同的块能复用。

累积哈希的含义：第 k 块命中，说明 0..k 全都相同。改中间一个 token，
它后面的每一块的哈希都变——这就是"从该处起全废"的代码版。
"""

from __future__ import annotations

import hashlib

BLOCK = 16


def blocks(tokens: list[str], size: int = BLOCK) -> list[str]:
    out: list[str] = []
    acc = ""
    for i in range(0, len(tokens), size):
        chunk = "|".join(tokens[i:i + size])
        acc = hashlib.sha256((acc + "|" + chunk).encode("utf-8")).hexdigest()[:12]
        out.append(acc)
    return out


def hits(cached: list[str], fresh: list[str]) -> int:
    """最长公共前缀块数。只数到第一个不同的块为止。"""
    n = 0
    for a, b in zip(cached, fresh):
        if a != b:
            break
        n += 1
    return n


def tokens(n: int) -> list[str]:
    return [f"t{i}" for i in range(n)]

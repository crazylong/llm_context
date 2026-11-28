"""usage 归一：字段名各家不同，账要能算到同一张表上。

只归一三个数：输入、命中、输出。其余字段（思考 token、缓存写入）按接口说明
决定并入哪一栏——这一步是 08 篇和 04 篇的接口。
"""

from __future__ import annotations

ALIASES = {
    "input": ("prompt_tokens", "input_tokens"),
    "cached": ("cached_tokens", "cache_read_input_tokens", "prompt_cache_hit_tokens"),
    "output": ("completion_tokens", "output_tokens"),
}


def normalize(raw: dict) -> dict:
    out = {}
    for key, names in ALIASES.items():
        out[key] = next((raw[n] for n in names if n in raw), 0)
    return out


def relative_cost(hits: int, misses: int, read: float = 0.1, write: float = 1.25) -> float:
    """相对成本：未命中按 1.0 计，命中按 read，写入加 write 倍。

    倍率是参数。正文只引用相对比例，不把 0.1 / 1.25 当常量。
    """
    return round(misses * 1.0 + hits * read + misses * (write - 1.0), 2)

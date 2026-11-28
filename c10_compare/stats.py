"""统计：配对差值 + bootstrap 区间。

只回答一个问题：这 12 条用例上的 +1 条，能不能推广？答案通常是不能。
"""

from __future__ import annotations

import random

from .contract import Report


def _check_counts(r: Report) -> None:
    """passed、total、per_case 必须互相自洽，否则后面算出来的差没有意义。"""
    if len(r.per_case) != r.total:
        raise ValueError(
            f"{r.variant}：per_case 有 {len(r.per_case)} 条，total 写的是 {r.total}"
        )
    got = sum(bool(v) for v in r.per_case.values())
    if got != r.passed:
        raise ValueError(f"{r.variant}：per_case 合计 {got}，passed 写的是 {r.passed}")


def paired_diffs(a: Report, b: Report) -> list[int]:
    """按用例配对：B 通过 A 没过记 +1，反之 -1，同过同挂记 0。

    配对的意义：消掉"这条用例本身难不难"的差异。不配对就只能比通过率，
    而通过率把"哪条变好了"这件事抹掉了。

    两侧的 id 集合必须完全一致：任一侧多一条或少一条都抛错，不能静默当成失败。
    """
    _check_counts(a)
    _check_counts(b)
    only_a = sorted(set(a.per_case) - set(b.per_case))
    only_b = sorted(set(b.per_case) - set(a.per_case))
    if only_a or only_b:
        raise ValueError(f"用例集合不一致：仅 A 有 {only_a}，仅 B 有 {only_b}")
    # 按 A 的插入顺序取差：bootstrap 对 population 的顺序敏感，顺序也要可复现。
    return [
        int(b.per_case[cid]) - int(a.per_case[cid])
        for cid in a.per_case
    ]


def bootstrap_ci(diffs: list[int], seed: int = 0, rounds: int = 2000,
                 level: float = 0.95) -> tuple[float, float]:
    """有放回重采样，取经验分位。返回（下界, 上界）。

    区间随重采样变，不是向量的固定属性；seed、次数、分位口径都要写进报告。
    """
    rng = random.Random(seed)
    n = len(diffs)
    means = []
    for _ in range(rounds):
        s = rng.choices(diffs, k=n)
        means.append(sum(s) / n)
    means.sort()
    lo = means[int((1 - level) / 2 * rounds)]
    hi = means[int((1 + level) / 2 * rounds)]
    return lo, hi


def verdict(diffs: list[int], lo: float, hi: float) -> str:
    """三个分支：lo > 0 判 B，hi < 0 判 A，其余（含任一端为 0）不能下结论。"""
    if lo > 0:
        return "B 更好"
    if hi < 0:
        return "A 更好"
    return "不能下结论"


def fmt_pp(x: float) -> str:
    """率差：百分点，不带百分号。"""
    return f"{x * 100:+.1f} 个百分点"


def fmt(x: float) -> str:
    """成本：相对百分比。"""
    return f"{x * 100:+.1f}%"

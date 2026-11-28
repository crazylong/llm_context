"""四个陷阱的计算：都只用到加减乘除和组合数。

它们不需要模型参与——也就是说，这些错在跑模型之前就能避免。
"""

from __future__ import annotations

from math import comb


def pairs(k: int) -> int:
    """k 个变体两两比较，共有多少组。"""
    return comb(k, 2)


def family_wise(tests: int, alpha: float = 0.05) -> float:
    """tests 次独立比较里，至少出一次假阳性的概率。

    tests 既可以是两两组合数（6 个变体是 15），
    也可以是各自对基线的比较次数（6 个版本是 6）。
    """
    return 1 - (1 - alpha) ** tests


def granularity(n: int) -> float:
    """n 条用例里，一条占多少。"""
    return 1 / n


def judge_swing(a_first: float, b_first: float) -> float:
    """同一对输出，交换位置之后判 A 胜的比例变化。"""
    return abs(a_first - b_first)


def flip(width: float, strict: float) -> str:
    """同一批数据，两套判据给出相反方向。"""
    if width > 0 > strict:
        return "结论翻转"
    return "方向一致"

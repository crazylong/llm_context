"""10 篇演示：python -m llm_context.c10_compare.demo

12 条用例，两个变体，一次能站住的（其实是站不住的）对照。
"""

from __future__ import annotations

from .contract import Report, build_cases
from .stats import bootstrap_ci, fmt, fmt_pp, paired_diffs, verdict

# 12 条的逐条结果：B 比 A 多过 2 条，少过 1 条，9 条持平。
A_PASS = [0, 0, 1] + [1] * 9
B_PASS = [1, 1, 0] + [1] * 9
TOKENS = {"A": 4200, "B": 5100}


def show_vector(name: str, diffs: list[int]) -> None:
    lo, hi = bootstrap_ci(diffs, seed=0, rounds=2000)
    print(f"  {name}：[{fmt_pp(lo)}, {fmt_pp(hi)}]")


def main() -> None:
    cases = build_cases()
    a = Report("A", sum(A_PASS), len(cases), TOKENS["A"],
               {c.id: bool(v) for c, v in zip(cases, A_PASS)})
    b = Report("B", sum(B_PASS), len(cases), TOKENS["B"],
               {c.id: bool(v) for c, v in zip(cases, B_PASS)})
    print(f"用例：{len(cases)} 条；变体 A 通过 {a.passed}、B 通过 {b.passed}")

    diffs = paired_diffs(a, b)
    print(f"逐条差：{diffs.count(0)} 平，B 胜 {diffs.count(1)}，A 胜 {diffs.count(-1)}"
          f"（净差 {sum(diffs):+d} 条）")

    bare = b.rate - a.rate
    print(f"裸差：{fmt_pp(bare)}（{sum(diffs)} / {len(diffs)}）")

    lo, hi = bootstrap_ci(diffs, seed=0, rounds=2000)
    print(f"配对 bootstrap（seed 0，2000 次，百分位）：[{fmt_pp(lo)}, {fmt_pp(hi)}]")
    print(f"判定：{verdict(diffs, lo, hi)}")

    print("净差同为 +1 的三组向量（同口径）：")
    show_vector("一条 +1", [1] + [0] * 11)
    show_vector("两条 +1、一条 -1", [1, 1, -1] + [0] * 9)
    show_vector("三条 +1、两条 -1", [1, 1, 1, -1, -1] + [0] * 7)

    print(f"成本：A {a.tokens} tokens，B {b.tokens} tokens"
          f"（{fmt(b.tokens / a.tokens - 1)}）")

    # 逐条差：两个 +1、一个 -1、九个 0；净差 1 条不等于方向。
    assert (a.passed, b.passed) == (10, 11)
    assert diffs.count(1) == 2 and diffs.count(-1) == 1 and diffs.count(0) == 9
    assert sum(diffs) == 1 and abs(bare - 1 / 12) < 1e-9
    assert (lo, hi) == (-1 / 6, 1 / 3), "区间应与固定向量一致：[-1/6, +1/3]"
    assert verdict(diffs, lo, hi) == "不能下结论"

    # 三个分支：端点 0 不能滑到任何一侧。
    assert verdict(diffs, 0.0, 1 / 3) == "不能下结论", "下界为 0 仍不能下结论"
    assert verdict(diffs, -1 / 3, 0.0) == "不能下结论", "上界为 0 仍不能下结论"
    assert verdict(diffs, 1 / 6, 1 / 3) == "B 更好"
    assert verdict(diffs, -1 / 3, -1 / 6) == "A 更好"

    # passed / total / per_case 必须是同一份结果。
    assert a.passed == sum(a.per_case.values()) and len(a.per_case) == a.total
    assert b.passed == sum(b.per_case.values()) and len(b.per_case) == b.total

    # 任一侧多一条或少一条都抛错，不能静默记成失败。
    extra = Report("B", b.passed, b.total, b.tokens, {**b.per_case, "c13": True})
    try:
        paired_diffs(a, extra)
    except ValueError:
        pass
    else:
        raise AssertionError("B 多出一个 id 时应抛错")

    short = Report("B", b.passed - 1, b.total - 1, b.tokens,
                   {k: v for k, v in b.per_case.items() if k != "c1"})
    try:
        paired_diffs(a, short)
    except ValueError:
        pass
    else:
        raise AssertionError("B 少一个 id 时应抛错")

    assert b.tokens > a.tokens
    print("demo ok")


if __name__ == "__main__":
    main()

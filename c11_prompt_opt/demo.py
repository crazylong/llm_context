"""11 篇演示：python -m llm_context.c11_prompt_opt.demo

三个提示词版本，同一批 12 条用例。看通过率，也看 token。
三段区间都打出来：首尾差就是两段相邻差之和，不是新证据。
"""

from __future__ import annotations

from llm_context.c10_compare.contract import Report, build_cases
from llm_context.c10_compare.stats import bootstrap_ci, fmt, paired_diffs, verdict

CASES = build_cases()

# 逐条结果：p3 挂 3 条，p4 挂 2 条，p5 挂 1 条。
P3 = [1, 0, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1]
P4 = [1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1]
P5 = [1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1]
TOKENS = {"p3": 3800, "p4": 4200, "p5": 5800}


def report(name: str, flags: list[int]) -> Report:
    return Report(name, sum(flags), len(CASES), TOKENS[name],
                  {c.id: bool(v) for c, v in zip(CASES, flags)})


def pair(a: Report, b: Report) -> tuple[list[int], float, float]:
    diffs = paired_diffs(a, b)
    lo, hi = bootstrap_ci(diffs, seed=0, rounds=2000)
    print(f"{a.variant} → {b.variant}：裸差 {fmt(b.rate - a.rate)}，"
          f"区间 [{fmt(lo)}, {fmt(hi)}]，判定：{verdict(diffs, lo, hi)}")
    return diffs, lo, hi


def main() -> None:
    p3, p4, p5 = report("p3", P3), report("p4", P4), report("p5", P5)
    for r in (p3, p4, p5):
        print(f"{r.variant}：通过 {r.passed} / {r.total}，tokens {r.tokens}")

    # 相邻两步也打出来。它们只是同一条差分向量拆开的两个分量。
    d34, lo34, hi34 = pair(p3, p4)
    d45, lo45, hi45 = pair(p4, p5)

    diffs = paired_diffs(p3, p5)
    lo, hi = bootstrap_ci(diffs, seed=0, rounds=2000)
    print(f"p5 − p3：裸差 {fmt(p5.rate - p3.rate)}，区间 [{fmt(lo)}, {fmt(hi)}]，"
          f"判定：{verdict(diffs, lo, hi)}")
    print(f"成本：p5 比 p3 贵 {fmt(p5.tokens / p3.tokens - 1)}")

    assert (p3.passed, p4.passed, p5.passed) == (9, 10, 11)
    assert diffs == [x + y for x, y in zip(d34, d45)], "首尾差应等于两段相邻差之和"
    assert sum(d34) == sum(d45) == 1 and sum(diffs) == 2
    assert lo34 <= 0 <= hi34 and lo45 <= 0 <= hi45, "单步也只有 1 条，区间仍含 0"
    assert lo <= 0 <= hi, "12 条用例撑不起 +2 条的结论"
    assert p5.tokens / p3.tokens - 1 > 0.5, "通过率涨 2 条，成本涨一半——这才是决策点"

    print("demo ok")


if __name__ == "__main__":
    main()

"""13 篇演示：python -m llm_context.c13_eval_traps.demo

四个陷阱，加 n=12 能说的三条。全部可手算或用 10 的区间复算。
"""

from __future__ import annotations

from llm_context.c10_compare.stats import bootstrap_ci, verdict

from .traps import family_wise, flip, granularity, judge_swing, pairs


def ci(diffs: list[int]) -> tuple[float, float, str]:
    lo, hi = bootstrap_ci(diffs, seed=0, rounds=2000)
    return lo, hi, verdict(diffs, lo, hi)


def main() -> None:
    # 1. 多重比较：6 个变体两两比，是 15 组
    k = 6
    fw_pairs = family_wise(pairs(k))
    print(f"多重比较：{k} 个变体两两比 {pairs(k)} 组，α=0.05 → 至少一次假阳性 {fw_pairs * 100:.1f}%")
    assert pairs(6) == 15 and round(fw_pairs, 3) == 0.537

    # 2. 同一个场景换成对基线：6 个版本，6 次比较
    fw_base = family_wise(k)
    print(f"基线比较：{k} 个版本对同一条基线，α=0.05 → 至少一次假阳性 {fw_base * 100:.1f}%")
    assert round(fw_base, 3) == 0.265

    # 3. 判据漂移：同一批数据，宽判据 +8.3，严判据 -16.7
    width, strict = 1 / 12, -2 / 12
    print(f"判据漂移：同一批数据，宽判据 {width * 100:+.1f} 个百分点，"
          f"严判据 {strict * 100:+.1f} 个百分点 → {flip(width, strict)}")
    assert flip(width, strict) == "结论翻转"

    # 4. 裁判位置：示例值，换个顺序，判 A 胜的比例就变了
    swing = judge_swing(0.60, 0.45)
    print(f"裁判位置（示例值）：A 在前判 A 胜 60.0%，B 在前判 A 胜 45.0%，"
          f"摆动 {swing * 100:.1f} 个百分点")
    assert round(swing, 2) == 0.15 and swing * 100 > 10

    # 5. 最小刻度：12 条用例，一条就是 8.3 个百分点
    g = granularity(12)
    print(f"最小刻度：12 条里 1 条 = {g * 100:.1f} 个百分点；修一条就'显著'")
    assert abs(g - 1 / 12) < 1e-12

    # 6. 泄漏：两条测试原题进了 few-shot，最多虚高两条
    leaked = 2
    leak_pp = leaked * g
    print(f"泄漏：few-shot 里放了 {leaked} 条测试原题，通过率最多虚高 {leak_pp * 100:.1f} 个百分点")
    assert leaked == 2 and leaked <= 12
    assert f"{leak_pp * 100:.1f}" == "16.7", "断言绑打印值，不写 2/12 == 2/12"

    # 7. 崩坏：11 掉到 6，净差 -5 条，两种重叠的判定不同
    o1 = [-1] * 5 + [0] * 7
    o2 = [1] + [-1] * 6 + [0] * 5
    lo1, hi1, v1 = ci(o1)
    lo2, hi2, v2 = ci(o2)
    print(f"崩坏一：6 条全落在 A 已通过的 11 条内，"
          f"区间 [{lo1 * 100:+.1f}, {hi1 * 100:+.1f}] 个百分点 → {v1}")
    print(f"崩坏二：其中含 A 唯一挂掉的那条，"
          f"区间 [{lo2 * 100:+.1f}, {hi2 * 100:+.1f}] 个百分点 → {v2}")
    assert sum(o1) == sum(o2) == -5
    assert v1 == "A 更好" and hi1 < 0
    assert v2 == "不能下结论" and lo2 < 0 and hi2 == 0.0
    assert v1 != v2, "净差相同，判定可以不同"

    # 8. 方向：10 那组 +1 向量，区间压在 0 两侧
    direction = [1, 1, -1] + [0] * 9
    lo3, hi3, v3 = ci(direction)
    print(f"方向：净差 +1 条（9 平、B 胜 2、A 胜 1），"
          f"区间 [{lo3 * 100:+.1f}, {hi3 * 100:+.1f}] 个百分点 → {v3}")
    assert sum(direction) == 1 and lo3 < 0 and hi3 > 0
    assert v3 == "不能下结论"

    print("demo ok")


if __name__ == "__main__":
    main()

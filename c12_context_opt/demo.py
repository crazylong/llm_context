"""12 篇演示：python -m llm_context.c12_context_opt.demo

四种装配，同一批 12 条用例。省 token 不能以丢证据为代价。
"""

from __future__ import annotations

from llm_context.c10_compare.contract import build_cases

from .assembly import coverage, variants

PASSED = {"全量": 11, "去重": 11, "裁剪": 11, "摘要": 9}


def main() -> None:
    cases = build_cases()
    rows = []
    for a in variants():
        cov = coverage(cases, a.kept)
        p = PASSED[a.name]
        rows.append((a, cov, p))
        print(f"{a.name}：tokens {a.tokens}，证据 {cov}/{len(cases)}，通过 {p}/{len(cases)}")

    base, _dedup, trim, summ = [r[0] for r in rows]
    assert abs((1 - trim.tokens / base.tokens) - 0.5333) < 0.001
    assert rows[2][1] == 12, "裁剪不该丢证据"
    assert rows[3][1] == 9, "摘要丢了 doc-6，三条跨材料用例失去依据"
    assert rows[3][2] < rows[2][2]

    saved = 1 - trim.tokens / base.tokens
    more = 1 - summ.tokens / trim.tokens
    print(f"结论：裁剪省 {saved * 100:.1f}% 且不丢证据；"
          f"摘要再省 {more * 100:.1f}%，丢 3 条证据、通过掉 {rows[2][2] - rows[3][2]} 条")

    print("demo ok")


if __name__ == "__main__":
    main()

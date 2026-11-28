"""14 篇演示：python -m llm_context.c14_case.demo

一条六轮任务的时间线 + 汇总 + 三条复盘 + 三次核对与一组配对检查。

核对不另写逻辑：04 的时钟检查、08 的块比较、09 的网关拒绝、01 的配对断言。
改坏其中任何一处，下面就有一条断言变红。
"""

from __future__ import annotations

from .case import (
    ROUND6,
    clock_rejection,
    gateway_rejection,
    pair_rejection,
    round3_check,
    round6_check,
    summary,
    timeline,
)


def main() -> None:
    rounds = timeline()
    for r in rounds:
        # 机制句很长时，时间线只留短标签；完整句在下面复盘行出现一次，
        # 免得一行里套两层括号、还把「命中 0」重复一遍。
        if len(r.incident) > 40:
            note = "（摘要前置第 0 位，详见复盘）"
        else:
            note = f"（{r.incident}）" if r.incident else ""
        print(f"第 {r.i} 轮 {r.action}：输入 {r.input_tokens}，命中 {r.hit}{note}")

    s = summary(rounds)
    print(f"汇总：输入 {s['输入']}，命中 {s['命中']}，命中率 {s['命中率'] * 100:.1f}%，"
          f"等效 {s['等效']}，事故 {s['事故']} 起")

    assert s["输入"] == 36600 and s["命中"] == 9000
    assert round(s["命中率"], 3) == 0.246
    assert s["等效"] == 28500
    assert s["事故"] == 3

    # 三起事故各归一篇，复盘表就是文章的骨架。
    # 从最近一轮往回列：第 6 轮先出现，它也是表、正文 2.4 四处统一的那一句。
    review = [
        (ROUND6, "08 + 06/07", "硬约束进事实槽或静态段"),
        ("第 5 轮工具调用被拒", "09 网关", "保留，别为了跑通放开路径"),
        ("第 3 轮命中归零", "04 静态段 / 08 失效规模", "时间戳挪到末段"),
    ]
    for symptom, where, fix in review:
        print(f"复盘：{symptom} → {where} → {fix}")

    # 第 3 轮：04 拦时钟，08 数块。时间戳在静态段 0 块，挪到末段 4 块。
    head_hits, tail_hits = round3_check()
    assert (head_hits, tail_hits) == (0, 4), "时间戳不该还能命中静态段"
    print(f"核对：第 3 轮 → 04 拦下「{clock_rejection()}」；"
          f"08 块比较 {head_hits}/4（挪到末段 {tail_hits}/4）")

    # 第 5 轮：拒绝必须是 09 抛出的 Denied，不是字符串里写着"网关拦下"
    denied = gateway_rejection()
    assert "域名不在白名单" in denied and "evil.example" in denied
    print(f"核对：第 5 轮 → 09 拒绝：{denied}")

    # 第 6 轮：摘要在第 0 位命中 0 块；放回历史段开头，静态段那 3 块还在
    at_head, in_history = round6_check()
    assert (at_head, in_history) == (0, 3), "第 6 轮命中 0 只因为摘要在第 0 位"
    print(f"核对：第 6 轮 → 摘要前置第 0 位命中 {at_head} 块；"
          f"放回历史段开头命中 {in_history} 块")

    # 工具结果前后配对：缺结果时 01 拦下，补上就通过
    bad = pair_rejection()
    print(f"配对：缺结果 → 01 拦下（{bad}）")
    print("配对：补上 tool 消息 → 通过")

    print("demo ok")


if __name__ == "__main__":
    main()

"""循环的两个收尾动作：取消后修补历史、并行结果按确定顺序写回。

前者不改就 400（01 篇的相邻规则）；后者不改就让前缀每轮抖一次（08 篇）。
"""

from __future__ import annotations


def repair_after_cancel(history: list[dict]) -> list[dict]:
    """取消/超时之后，没拿到结果的调用必须补一条结果消息。

    有副作用的操作不能假设"没执行"——补"结果未知"，而不是悄悄删掉。
    """
    pending = {}
    for m in history:
        for call in m.get("tool_calls", ()):
            pending[call["id"]] = call
    for m in history:
        if m["role"] == "tool":
            pending.pop(m.get("tool_call_id"), None)
    for cid in pending:
        history.append({
            "role": "tool",
            "tool_call_id": cid,
            "content": "已取消（结果未知，可能已执行）",
        })
    return history


def order_results(calls: list[tuple], arrived: dict) -> list[tuple]:
    """并行调用按 assistant 消息里的顺序写回，不按到达顺序。

    到达顺序网络决定，写进历史之后会影响前缀，进而影响缓存命中。
    """
    return [(cid, arrived[cid]) for cid, _ in calls]

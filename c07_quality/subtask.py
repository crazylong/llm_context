"""子任务回传物：只回传一句带证据的结论。

回传原文是这类系统最常见的污染路径——子任务的猜测一旦以"原文"的形态
进入主任务，就再也没法跟事实区分开。本模块只约束回传物的形状；
真正开一个空历史由调用方负责，不是这个夹具证明的事。
"""

from __future__ import annotations


def fake_subtask(question: str, materials: list[dict], picked: list[str]) -> dict:
    """夹具：用 question 定向、用 picked 从 materials 里挑证据，只回结论。

    它不是隔离本身：隔离要求从空历史起步，那一步在调用方。
    """
    hits = [m for m in materials if m["id"] in picked]
    if not hits or "超时" not in question:
        return {"claim": "无法确定", "evidence": [], "tokens": 12}
    return {
        "claim": "读超时 30 秒",
        "evidence": [m["id"] for m in hits],
        "tokens": 40,
    }


def assert_compact(result: dict) -> None:
    """回传物不许带原文，不许超过一条结论的长度。

    白名单必须先于 result["tokens"]：缺键时要抛 ValueError，
    不能先撞 KeyError，让调用方的 except ValueError 接不住。
    """
    if "text" in result or "raw" in result or "raw_text" in result:
        raise ValueError("子任务回传了原文：污染的主入口")
    if set(result) != {"claim", "evidence", "tokens"}:
        raise ValueError(f"回传物字段应为 claim/evidence/tokens，实际 {sorted(result)}")
    if result["tokens"] > 120:
        raise ValueError(f"回传物 {result['tokens']} tokens，超过一条结论的量级")
    if result["claim"] != "无法确定" and not result["evidence"]:
        raise ValueError("有结论却没有证据")


def usable(facts: list[dict]) -> list[dict]:
    """摘要被改写时会把当时的错误写死：标 stale 的条目不再参与装配。"""
    return [f for f in facts if f.get("status", "fresh") == "fresh"]

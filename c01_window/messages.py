"""构造一次请求，并检查工具调用与结果是否成对、是否相邻。"""

from __future__ import annotations


class PairError(AssertionError):
    """工具调用与工具结果不成对，或者中间被打断。"""


def assert_pairs(messages: list[dict]) -> None:
    """工具调用和结果必须成对，而且这一组结果要紧跟在那条 assistant 后面。

    两条规则，别混：

    1. **按 id 配对。** 并行调用时一个 assistant 消息里可以带多个 tool_call，
       随后跟多个 tool 消息，组内顺序不要求和 call 的顺序一致。
    2. **这一组必须相邻。** 中间插入 user、system 或另一条 assistant，
       这一次请求就会被拒（OpenAI 兼容接口返回 400）。

    第 2 条不是第 1 条的加强版，是另一条规则：协议允许组内换序，
    但不允许组被打断。只查 id 集合会放过"夹一条 user"这种写法。
    """
    pending: set[str] = set()
    for i, m in enumerate(messages):
        role = m["role"]

        if role == "tool":
            cid = m.get("tool_call_id")
            if cid is None:
                raise PairError(f"#{i} tool 消息缺少 tool_call_id")
            if cid not in pending:
                raise PairError(f"#{i} 结果没有对应的调用: {cid}")
            pending.discard(cid)
            continue

        # 不是 tool。上一组还有没回的结果，说明它被这条打断了。
        if pending:
            raise PairError(
                f"#{i} 的 {role} 插在未回结果的工具调用中间: {sorted(pending)}"
            )
        if role == "assistant":
            for call in m.get("tool_calls", ()):
                if call["id"] in pending:
                    raise PairError(f"#{i} 重复的 tool_call id: {call['id']}")
                pending.add(call["id"])

    if pending:
        raise PairError(f"有调用没回结果: {sorted(pending)}")


def build_request() -> tuple[list[dict], list[dict]]:
    """一份最小但真实的请求：两个工具、一条 system、一问一答一工具。"""
    tools = [
        {"name": "read_file", "args": "path: str"},
        {"name": "search_repo", "args": "query: str, k: int = 5"},
    ]
    messages = [
        {"role": "system", "content": "你是代码助手。只依据工具返回的内容回答。"},
        {"role": "user", "content": "config 里超时是多少？"},
        {
            "role": "assistant",
            "content": "",
            "tool_calls": [{"id": "call_1", "name": "read_file", "args": {"path": "config.yaml"}}],
        },
        {"role": "tool", "tool_call_id": "call_1", "content": "timeout: 30"},
    ]
    return messages, tools

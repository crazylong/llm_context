"""伪渲染器：把 messages 渲染成"伪 token 流"，用来对照两家模板的差异。

它既不是 tokenizer，也不是任何厂商的真实模板。它只负责让"messages 数组
不是模型看到的文本"这件事可以被打印、被 diff、被断言。

两种顺序（都是教学用的，不代表某一家具体厂商）：

- tools_first  : 工具定义 → system → messages   （与 Anthropic 文档描述的前缀层级一致）
- system_first : system → 工具定义 → messages   （本篇用它证明顺序会改变前缀）
"""

from __future__ import annotations

ORDERS = ("tools_first", "system_first")


def _seg(seg: str, text: str) -> dict:
    return {"seg": seg, "text": text}


def _tools(tools: list[dict], sort: bool = True) -> list[dict]:
    if not tools:
        return []
    # 默认按名字排序：工具定义常由代码生成，顺序不稳就会让前缀抖动（08 篇展开）。
    # 关掉排序只是为了演示“不排序会怎样”，生产里应保持开启。
    items = sorted(tools, key=lambda x: x["name"]) if sort else list(tools)
    out = [_seg("tools.open", "<tools>")]
    for t in items:
        out.append(_seg("tools.item", f"{t['name']}({t.get('args', '')})"))
    out.append(_seg("tools.close", "</tools>"))
    return out


def _msgs(messages: list[dict], system_supported: bool) -> list[dict]:
    out: list[dict] = []
    for m in messages:
        role = m["role"]
        if role == "system" and not system_supported:
            # 有的模型没有 system 角色，模板会把这段降级成 user，且不报错
            out.append(_seg("downgraded", "[system→user]"))
            role = "user"
        out.append(_seg(f"{role}.open", f"<|{role}|>"))
        out.append(_seg(f"{role}.body", m["content"]))
        for call in m.get("tool_calls", ()):
            out.append(_seg("tool_call", f"<call id={call['id']} name={call['name']}>"))
        if "tool_call_id" in m:
            out.append(_seg("tool_result_id", f"<result id={m['tool_call_id']}>"))
        out.append(_seg(f"{role}.close", f"</|{role}|>"))
    return out


def render(
    messages: list[dict],
    tools: list[dict] = (),
    order: str = "tools_first",
    system_supported: bool = True,
    sort_tools: bool = True,
) -> list[dict]:
    """返回按段标注的伪 token 流。段名用来做“渲染前 / 渲染后”对照表。"""
    if order not in ORDERS:
        raise ValueError(f"unknown order: {order}")

    sys_part = [m for m in messages if m["role"] == "system"]
    rest = [m for m in messages if m["role"] != "system"]

    if order == "tools_first":
        seq = _tools(tools, sort_tools) + _msgs(sys_part + rest, system_supported)
    else:
        seq = _msgs(sys_part, system_supported) + _tools(tools, sort_tools) + _msgs(rest, system_supported)
    return seq


def pseudo_tokens(seq: list[dict]) -> list[str]:
    """把段切成伪 token：空的按空白切，中日韩字符按单字切。

    粗糙是故意的。01 篇要的是"顺序"和"位置"，不是精确 token 数。
    """
    toks: list[str] = []
    for s in seq:
        for word in s["text"].split():
            if all(ord(ch) < 0x2E80 for ch in word):
                toks.append(word)
            else:
                toks.extend(word)
    return toks


def seg_table(seq: list[dict]) -> list[tuple[str, str]]:
    """渲染前后对照表用：段名 → 文本（空文本折叠成一行）。"""
    return [(s["seg"], s["text"]) for s in seq if s["text"]]

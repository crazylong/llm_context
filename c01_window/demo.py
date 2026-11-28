"""01 篇演示：python -m llm_context.c01_window.demo

这里的每条检查都是断言：任意一条不成立，进程以非 0 退出，
也不会打印最后那行 demo ok。正文引用的数字都在这份断言里。
"""

from __future__ import annotations

from .fingerprint import fp
from .messages import PairError, assert_pairs, build_request
from .render import pseudo_tokens, render
from .tokenize import count

# 正文引用的三个数。改了代码就要一起改正文，别让它们悄悄漂。
EXPECTED_TOKENS = 53
EXPECTED_SYSTEM_POS = (10, 0)
EXPECTED_ESTIMATE = 92


def system_offset(seq: list[dict]) -> int:
    """system 段在伪 token 流里的起始位置。两种顺序下这个数不一样。"""
    n = 0
    for s in seq:
        if s["seg"] == "system.open":
            return n
        n += len(pseudo_tokens([s]))
    return -1


def _draws(fn, *args, **kwargs) -> tuple[bool, str]:
    """跑一次应当失败的操作，返回（是否真的抛了, 报错文本）。"""
    try:
        fn(*args, **kwargs)
    except PairError as e:
        return True, str(e)
    return False, ""


def main() -> None:
    messages, tools = build_request()
    assert_pairs(messages)  # 合法请求必须过

    seq_a = render(messages, tools, "tools_first")
    seq_b = render(messages, tools, "system_first")
    a, b = pseudo_tokens(seq_a), pseudo_tokens(seq_b)

    common = 0
    for x, y in zip(a, b):
        if x != y:
            break
        common += 1

    text_a, text_b = " ".join(a), " ".join(b)
    est_a = count(text_a)
    print(f"messages={len(messages)} tools={len(tools)}")
    print(f"伪 token: tools_first={len(a)}  system_first={len(b)}")
    print(f"估算 token: tools_first={est_a}  system_first={count(text_b)}")
    print(f"system 起始位置: tools_first={system_offset(seq_a)}  system_first={system_offset(seq_b)}")
    print(f"公共前缀: {common} / {len(a)}  第一个不同: {a[common] if common < len(a) else None}")
    print(f"指纹: tools_first={fp(text_a)}  system_first={fp(text_b)}")

    # 检查 1：两种顺序总长相同，公共前缀为 0 —— 顺序不改成本，只改前缀
    assert len(a) == len(b) == EXPECTED_TOKENS, f"总长变了: {len(a)} / {len(b)}"
    assert common == 0, f"公共前缀应为 0，实际 {common}"
    assert est_a == EXPECTED_ESTIMATE, f"估算值变了: {est_a}"

    # 检查 2：system 落在第 10 位还是第 0 位
    assert (system_offset(seq_a), system_offset(seq_b)) == EXPECTED_SYSTEM_POS

    # 检查 3：渲染器不支持 system 时多印一个 [system→user] 标记
    down = pseudo_tokens(render(messages, tools, "tools_first", system_supported=False))
    print(f"system 降级后长度: {len(down)}（原 {len(a)}）")
    assert len(down) == len(a) + 1

    # 检查 4：工具定义按名字排序，所以反序输入整段相同；关掉排序就不相同
    shuffled = list(reversed(tools))
    same_sorted = pseudo_tokens(render(messages, shuffled, "tools_first")) == a
    same_raw = pseudo_tokens(render(messages, shuffled, "tools_first", sort_tools=False)) == a
    print(f"工具反序，排序后整段相同: {same_sorted}　不排序则相同: {same_raw}")
    assert same_sorted, "排序后反序输入应得到同一段前缀"
    assert not same_raw, "关掉排序后反序输入应得到不同前缀"

    # 检查 5：删掉最后一条 tool
    raised, msg = _draws(assert_pairs, messages[:-1])
    print(f"缺结果时拦下: {msg}")
    assert raised, "删掉 tool 消息后应抛 PairError"

    # 检查 6：assistant 与 tool 之间夹一条 user —— 只查 id 集合会放过它
    interrupted = messages[:3] + [{"role": "user", "content": "等一下"}] + messages[3:]
    raised, msg = _draws(assert_pairs, interrupted)
    print(f"夹 user 时拦下: {msg}")
    assert raised, "夹一条 user 后应抛 PairError"

    print("demo ok")


if __name__ == "__main__":
    main()

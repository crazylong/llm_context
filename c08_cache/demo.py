"""08 篇演示：python -m llm_context.c08_cache.demo

五组失效规模 + 换序 + 追加式多轮 + usage 归一。所有数字都是相对的，不对账单。
"""

from __future__ import annotations

from .blocks import BLOCK, blocks, hits, tokens
from .usage import normalize, relative_cost

N = 160
STATIC = 30          # 多轮里的静态段
PER_ROUND = 22       # 每轮新增的历史


def line(name: str, cached, fresh) -> tuple[int, float]:
    h = hits(cached, fresh)
    m = len(fresh) - h
    c = relative_cost(h, m)
    print(f"{name}：命中 {h} / 未命中 {m}，相对成本 {c:.2f}")
    return h, c


def multiturn() -> list[int]:
    """纯追加：静态段不动，每轮在末尾加一段。

    块粒度下能复用的是上一轮最后一个整块之前的前缀，因此命中块数由
    floor(上一轮长度 / 16) / ceil(这一轮长度 / 16) 给出；比例不单调，
    这里只打印，断言锁块数。
    """
    prefix = tokens(STATIC)
    prev = None
    seq: list[int] = []
    print(f"追加式多轮（静态 {STATIC}，每轮加 {PER_ROUND}）：")
    for r in range(1, 8):
        prefix = prefix + [f"r{r}_{k}" for k in range(PER_ROUND)]
        cur = blocks(prefix)
        if prev is None:
            print(f"第 {r} 轮：{len(prefix)} tokens = {len(cur)} 块")
        else:
            h = hits(prev, cur)
            seq.append(h)
            print(f"第 {r} 轮：{len(prefix)} tokens = {len(cur)} 块，命中 {h} 块，{h / len(cur):.1%}")
        prev = cur
    return seq


def main() -> None:
    base = tokens(N)
    a = blocks(base)
    print(f"块大小 {BLOCK}，前缀 {N} tokens = {len(a)} 块")

    # 1. 冷启动
    h1, c1 = line("冷启动", [], a)
    # 2. 同前缀再发
    h2, c2 = line("同前缀再发", a, a)
    # 3. 中间改一个 token：从第 5 块起全废
    mid = list(base)
    mid[80] = "changed"
    h3, c3 = line("中段改 1 个词", a, blocks(mid))
    # 4. 末尾加盐：只废最后一块
    tail = list(base)
    tail[-1] = "salt-9f2c"
    h4, c4 = line("末尾加盐", a, blocks(tail))
    # 5. 开头改一个 token：全废
    head = list(base)
    head[3] = "tool-desc-changed"
    h5, c5 = line("开头改一个 token", a, blocks(head))

    assert (h1, h2, h3, h4, h5) == (0, 10, 5, 9, 0)
    assert c2 < c4 < c3 < c5 == c1
    assert round(c1 / c2, 1) == 12.5, "冷启动是同前缀的 12.5 倍（端点比）"

    # 6. 换序：同一串 token 交换中间两段，公共前缀停在交换点。
    swap = list(base)
    swap[64:96] = swap[80:96] + swap[64:80]
    h6, _ = line("换序（交换第 5、6 块）", a, blocks(swap))
    assert h6 == 4, "交换点在第 5 块之前，命中停在 4 块"

    # 7. 追加式多轮：命中块数递增，比例会回落，所以只断言块数。
    seq = multiturn()
    assert seq == [3, 4, 6, 7, 8, 10], "第 2 到 7 轮的命中块数"

    # usage：两种字段名归一到同一张表
    openai = {"prompt_tokens": 160, "cached_tokens": 144, "completion_tokens": 32}
    anthropic = {"input_tokens": 160, "cache_read_input_tokens": 144, "output_tokens": 32}
    n1, n2 = normalize(openai), normalize(anthropic)
    print(f"usage 归一：{n1}")
    assert n1 == n2 == {"input": 160, "cached": 144, "output": 32}

    print("demo ok")


if __name__ == "__main__":
    main()

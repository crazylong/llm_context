"""压缩：水位线 + 摘要 + 最近若干轮原文。

两条硬规矩：

1. 摘要读**存储层的原文**，不读已经降级过的窗口。读窗口会把"已省略 1800 tokens"
   抄进摘要，于是摘要里全是省略号，一条事实都没有。
2. 摘要没写完时，水位线没盖住的轮次仍用原文——宁可多花 token，也不要出现
   "既没有摘要、也没有原文"的洞。
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from llm_context.c01_window.tokenize import count

from .store import Store, Turn

FACT_RE = re.compile(r"([a-z_]+):\s*(\d+)")
RENDERED_RE = re.compile(r"([a-z_]+)=(\d+)")     # 摘要渲染后的形态：k=v


def summarize(turns: list[Turn]) -> str:
    """从原文抽事实。真实系统这里是模型调用；这里用正则，把"读哪里"这件事显出来。"""
    facts: list[str] = []
    for t in turns:
        for k, v in FACT_RE.findall(t.text):
            item = f"{k}={v}"
            if item not in facts:
                facts.append(item)
    head = f"前 {len(turns)} 轮摘要："
    return head + ("；".join(facts) if facts else "（无可抽取的事实）") + "。工具结果已省略。"


def merge(summary: str, slots: list[dict]) -> str:
    """事实槽覆盖摘要：同一个键只留事实槽的值。

    摘要里的旧值原地换掉，不把两个数都留下，也不回写旧值。否则装配出来的
    窗口文本里会同时出现 `read_timeout=60` 和 `read_timeout=30`，模型只能猜。
    事实槽里摘要没有的键，追加在句末。
    """
    pending = {s["key"]: s["value"] for s in slots}

    def repl(m: re.Match) -> str:
        key, value = m.group(1), m.group(2)
        return f"{key}={pending.pop(key, value)}"

    text = RENDERED_RE.sub(repl, summary)
    if pending:
        extra = "；".join(f"{k}={v}" for k, v in pending.items())
        text = text.replace("。工具结果已省略。", f"；{extra}。工具结果已省略。")
    return text


@dataclass
class Watermark:
    """水位线两段式：摘要先算出来，提交之后才生效。

    未提交时 `committed` 不动，窗口照旧用旧摘要，被新水位线盖住的轮次仍是原文。
    提交失败就整段回滚，不会出现"新摘要 + 旧原文"的半截状态。
    """

    committed: int = 0
    pending: int | None = None

    def stage(self, n: int) -> None:
        self.pending = n

    def commit(self) -> int:
        if self.pending is None:
            raise ValueError("没有待提交的水位线")
        self.committed, self.pending = self.pending, None
        return self.committed


def build_window(store: Store, summary: str, watermark: int, recent: int, cap: int):
    """返回（窗口轮次列表, 摘要文本, 总 tokens）。

    watermark：前多少轮已经进了摘要；recent：摘要之后再保留几轮原文。
    """
    kept = store.after(watermark)[-recent:]
    total = count(summary) + sum(t.tokens for t in kept)
    if total > cap:
        raise OverflowError(f"窗口 {total} 超过上限 {cap}：该减 recent，不是减水位线")
    return kept, summary, total

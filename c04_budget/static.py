"""静态段检查：拒绝时钟，拒绝请求号。

时间戳、请求号、用户标识写在静态段里，会让前缀每次都不同：
缓存一次也命中不了（08 篇），而且你看不出来——请求本身完全合法。
所以这一层要主动报错，而不是等账单来发现。
"""

from __future__ import annotations

import re

from llm_context.c01_window.fingerprint import fp

from .assemble import STATIC

CLOCK = re.compile(r"\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}")
REQ_ID = re.compile(r"\breq_[0-9a-f]{8}\b")


class ClockInStatic(ValueError):
    """静态段里出现了每请求都会变的内容。"""


def assert_no_clock(text: str, name: str = "static") -> None:
    m = CLOCK.search(text) or REQ_ID.search(text)
    if m:
        raise ClockInStatic(f"{name} 里有时钟或请求号: {m.group(0)}")


def static_text(segs) -> str:
    return "\n".join(s.text for s in segs if s.kind in STATIC)


def static_fp(segs) -> str:
    """只对静态段算指纹。它回答"前缀还是不是上一份"，不回答"请求是否合法"。"""
    return fp(static_text(segs))

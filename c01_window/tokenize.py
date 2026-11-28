"""近似计数：只用来回答"哪个更大"，不要拿去对账单。"""

from __future__ import annotations

import re
import unicodedata

_CJK = re.compile(r"[\u3400-\u9fff\uf900-\ufaff]")
_WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_NUM = re.compile(r"\d+")
_PUNCT = re.compile(r"[^\w\s]")


def count(text: str) -> int:
    """故意粗的估算：CJK 每字 1，英文词 1.3，数字 3 位 1 个，标点 0.5。

    真实 tokenizer 的切法各家不同，中文往往比这个更费。结论只在这条界内成立：
    **同一把尺子下比大小**，不跨模型对数字。
    """
    t = unicodedata.normalize("NFKC", text)
    cjk = len(_CJK.findall(t))
    rest = _CJK.sub(" ", t)
    words = len(_WORD.findall(rest))
    nums = len(_NUM.findall(rest))
    punct = len(_PUNCT.findall(rest))
    return int(cjk + words * 1.3 + nums / 3 + punct * 0.5 + 0.5)

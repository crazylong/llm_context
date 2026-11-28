"""指纹：先规范化，再哈希。顺序反了，测试就会自己抖。"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata


def canonical(obj) -> str:
    """把请求折成一个稳定字符串。

    三步，缺一步都会出现"代码没改、指纹变了"：
    1. 键序固定（sort_keys）；
    2. Unicode 归一到 NFKC（全角括号、兼容字符）；
    3. 空白折叠（缩进、换行、多余空格）。
    """
    s = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    s = unicodedata.normalize("NFKC", s)
    return re.sub(r"\s+", " ", s).strip()


def fp(obj) -> str:
    """16 位十六进制足够做测试对照，不要拿它当安全哈希。"""
    return hashlib.sha256(canonical(obj).encode("utf-8")).hexdigest()[:16]

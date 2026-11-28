"""输出协议：字段表写成 schema，而不是写在提示词里的一句"请返回 JSON"。

这是 JSON Schema 的一个子集，够用就好：type / required / properties /
additionalProperties / enum / items / minLength。
"""

from __future__ import annotations

MATERIAL_IDS = ("doc-1", "doc-2")

# confidence 是枚举，不是自由文本。自由文本没法校验，等于没规定。
ANSWER_SCHEMA = {
    "type": "object",
    "required": ["answer", "citations", "confidence"],
    "additionalProperties": False,
    "properties": {
        "answer": {"type": "string", "minLength": 1},
        "citations": {"type": "array", "items": {"type": "string"}, "minLength": 1},
        "confidence": {"type": "string", "enum": ["high", "low"]},
    },
}

# 四份假输出：一份合法，一份缺字段，一份引用是编的，一份是拒答形状。
FAKE_OUTPUTS = {
    "合法": {
        "answer": "读超时是 30 秒。",
        "citations": ["doc-1"],
        "confidence": "high",
    },
    "缺字段": {
        "answer": "读超时是 30 秒。",
        "confidence": "high",
    },
    "编造引用": {
        "answer": "读超时是 60 秒。",
        "citations": ["doc-1", "doc-9"],
        "confidence": "high",
    },
    # 拒答不能直接复用正常答案的 schema：answer 不能为空，citations 也至少要一项。
    "拒答形状": {
        "answer": "",
        "citations": [],
        "confidence": "low",
    },
}

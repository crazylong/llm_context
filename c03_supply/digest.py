"""长文件进窗口：窗口里放路径 + 摘要，原文留在存储层。

摘要可以被模型改写，路径不能。少了路径，模型说"我看了日志"你就没法核对。
"""

from __future__ import annotations


def digest(path: str, raw: str, aim: str, keep_chars: int = 180) -> dict:
    """返回一条可以进窗口的材料项。三样东西缺一不可：路径、目的、摘要。"""
    if not path:
        raise ValueError("材料项必须带路径：否则无法回读，也无法追责")
    body = raw.strip()
    return {
        "path": path,
        "aim": aim,
        "summary": body[:keep_chars].replace("\n", " "),
        "lines": body.count("\n") + 1,
        "raw_chars": len(raw),
    }


def assert_sourced(items) -> None:
    """每一条进窗口的材料都要能指回来源。没有来源的条目比没检索到更危险。"""
    missing = [i for i, it in enumerate(items) if not it.get("path")]
    if missing:
        raise ValueError(f"第 {missing} 条材料没有来源路径")

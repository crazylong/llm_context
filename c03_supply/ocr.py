"""OCR 页面的准入：低置信页可以被引用为"原文"，不能被引用为"事实"。

这是最隐蔽的一类污染源。文档版本旧，内容至少还是对的；OCR 读错一个字符，
后面每一轮都会拿这个错字当事实往下推，而且没有任何报错。
"""

from __future__ import annotations

from dataclasses import dataclass


class LowConfidenceError(ValueError):
    """引用了一页不能当事实用的 OCR 结果。"""


@dataclass
class Page:
    page: int
    conf: float
    text: str
    usable: bool = True


def mark(pages: list[Page], min_conf: float = 0.90) -> list[Page]:
    """低于阈值只标记，不删除——原文仍可用于"请人工核对"这类回答。"""
    for p in pages:
        p.usable = p.conf >= min_conf
    return pages


def assert_usable(pages: list[Page], page_no: int) -> None:
    for p in pages:
        if p.page == page_no and not p.usable:
            raise LowConfidenceError(f"page {page_no} OCR 置信度 {p.conf:.2f}，不能作为事实来源")


def build_pages() -> list[Page]:
    return [
        Page(3, 0.98, "读超时 30 秒。"),
        Page(7, 0.61, "读超时 3O 秒。"),  # 字母 O，不是数字 0
    ]

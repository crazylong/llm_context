"""检索包：先过滤，再谈相关性。

顺序不能反。先按相关性拿 top-k，再从里面筛掉别的租户，就会出现
"10 条里 8 条是别人的"——你补检索也补不回来，因为窗口额度已经花掉了。
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Doc:
    id: str
    family: str      # 同一份文档的不同版本共用 family
    tenant: str
    version: int
    updated: str     # ISO 日期，字符串比较即可
    text: str


@dataclass
class Selection:
    docs: list[Doc] = field(default_factory=list)
    trace: dict[str, int] = field(default_factory=dict)


def _content_key(text: str) -> str:
    return hashlib.sha256(" ".join(text.split()).encode("utf-8")).hexdigest()[:8]


def select(docs, tenant: str, cutoff: str, scores: dict[str, float] | None = None) -> Selection:
    """按四步收紧。scores 只影响最后一步的顺序，不影响集合。"""
    sel = Selection()
    sel.trace["候选"] = len(docs)

    pool = [d for d in docs if d.tenant == tenant and d.updated >= cutoff]
    sel.trace["租户/时效"] = len(pool)

    latest: dict[str, Doc] = {}
    for d in pool:
        cur = latest.get(d.family)
        if cur is None or (d.version, d.updated) > (cur.version, cur.updated):
            latest[d.family] = d
    kept = list(latest.values())
    sel.trace["同族取新"] = len(kept)

    seen: set[str] = set()
    unique: list[Doc] = []
    for d in kept:
        key = _content_key(d.text)
        if key in seen:
            continue
        seen.add(key)
        unique.append(d)
    sel.trace["内容去重"] = len(unique)

    if scores:
        # 相关性分数每轮都会变，所以这一段不能放进要缓存的前缀（08 篇）。
        unique.sort(key=lambda d: (-scores.get(d.id, 0.0), d.id))
    else:
        unique.sort(key=lambda d: d.id)
    sel.docs = unique
    return sel


def build_corpus() -> list[Doc]:
    """六条候选，覆盖四种要被丢掉的情况：别的租户、过期、旧版本、重复内容。"""
    return [
        Doc("doc-1", "timeout", "t1", 1, "2026-03-02", "读超时 60 秒。"),
        Doc("doc-2", "timeout", "t1", 2, "2026-11-01", "读超时 30 秒，写超时 60 秒。"),
        Doc("doc-3", "timeout", "t2", 3, "2026-11-10", "读超时 15 秒。"),
        Doc("doc-4", "retry", "t1", 1, "2024-12-20", "失败重试 3 次。"),
        Doc("doc-5", "timeout-copy", "t1", 1, "2026-11-05", "读超时 30 秒，写超时 60 秒。"),
        Doc("doc-6", "retry", "t1", 2, "2026-10-11", "失败重试 2 次，指数退避。"),
    ]

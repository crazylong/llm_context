"""事实槽与冲突裁决：同一话题只留一条，按（权威, 时间）字典序比较。

权威是本篇唯一需要产品拍板的东西，代码只负责不打折地执行它。
可核来源才占槽；推测与未知 kind 回 pending，不占槽。
"""

from __future__ import annotations

from dataclasses import dataclass, field

# 权威等级：数字越大越可信。等级由人定，不由模型定。
AUTHORITY = {"confirmed": 3, "official": 2, "document": 1, "guess": 0}


@dataclass(frozen=True)
class Claim:
    topic: str
    value: str
    source: str
    kind: str          # confirmed / official / document / guess
    updated: str       # ISO 日期，字符串比较
    scope: str = "project"

    @property
    def authority(self) -> int:
        return AUTHORITY.get(self.kind, 0)


@dataclass
class Slots:
    _slots: dict = field(default_factory=dict)
    log: list = field(default_factory=list)

    def admit(self, c: Claim) -> str:
        if not c.source:
            self.log.append((c.topic, "rejected", "无来源"))
            return "rejected"

        cur = self._slots.get(c.topic)

        # 推测与未知 kind 是同一类：来源不可核。空槽只回 pending，不占槽；
        # 已有槽时连比较都不做，直接拒绝，不能替换已核实来源。
        if c.kind == "guess":
            if cur is None:
                self.log.append((c.topic, "pending", "推测"))
                return "pending"
            self.log.append((c.topic, "rejected", "未经核实的来源不覆盖已核实来源"))
            return "rejected"

        if c.kind not in AUTHORITY:
            if cur is None:
                self.log.append((c.topic, "pending", "未知 kind"))
                return "pending"
            self.log.append((c.topic, "rejected", "未经核实的来源不覆盖已核实来源"))
            return "rejected"

        if cur is None:
            self._slots[c.topic] = c
            self.log.append((c.topic, "accepted", c.kind))
            return "accepted"
        if c.scope != cur.scope:
            self.log.append((c.topic, "rejected", f"作用域不同: {c.scope}"))
            return "rejected"
        if (c.authority, c.updated) > (cur.authority, cur.updated):
            self._slots[c.topic] = c
            self.log.append((c.topic, "replaced", f"{cur.kind} → {c.kind}"))
            return "replaced"
        self.log.append((c.topic, "rejected", "权威与时间都不占优"))
        return "rejected"

    def get(self, topic: str) -> Claim | None:
        return self._slots.get(topic)


def build_claims() -> list[Claim]:
    """同一话题三条说法：旧文档、用户确认、模型推测。"""
    return [
        Claim("read_timeout", "60", "docs/timeout.md", "document", "2025-03-02"),
        Claim("read_timeout", "30", "user:第 9 轮确认", "confirmed", "2026-11-21"),
        Claim("read_timeout", "45", "assistant:猜测", "guess", "2026-11-21"),
    ]

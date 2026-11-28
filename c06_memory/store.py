"""存储层：全量原文。窗口里能省，这里一个字都不能省。

没有这一层，"压缩"就变成了"删除"——而删除之后你连核对都做不到（03 篇的路径规则同源）。
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Turn:
    i: int
    role: str
    text: str
    tokens: int
    call_id: str | None = None
    calls: tuple = ()          # (id, 工具名) 的元组，assistant 消息上的调用


@dataclass
class Store:
    _turns: dict = field(default_factory=dict)

    def append(self, t: Turn) -> None:
        self._turns[t.i] = t

    def all(self) -> list[Turn]:
        return [self._turns[k] for k in sorted(self._turns)]

    def upto(self, n: int) -> list[Turn]:
        return [t for t in self.all() if t.i <= n]

    def after(self, n: int) -> list[Turn]:
        return [t for t in self.all() if t.i > n]


def call_index(turns: list[Turn]) -> dict[str, str]:
    """call_id → 工具名。

    工具名只挂在 assistant 轮的 calls 上；结果轮（role="tool"）只有 call_id，
    calls 是空元组。从结果轮找工具名，永远只能退回默认值。
    """
    index: dict[str, str] = {}
    for t in turns:
        for call_id, name in t.calls:
            index[call_id] = name
    return index


def build_store() -> Store:
    """十轮：查配置、改配置、确认。第 3 轮那条工具结果有 1800 token。"""
    s = Store()
    for t in [
        Turn(1, "user", "读超时是多少？", 120),
        Turn(2, "assistant", "我查一下配置。", 60, calls=(("call_1", "read_file"),)),
        Turn(3, "tool", "read_timeout: 60\n" + "…" * 900, 1800, call_id="call_1"),
        Turn(4, "user", "那写超时呢？", 110),
        Turn(5, "assistant", "写超时也是 60 秒。", 90),
        Turn(6, "user", "帮我把读超时改成 30。", 100),
        Turn(7, "assistant", "我来改。", 400, calls=(("call_2", "write_file"),)),
        Turn(8, "tool", "已写入 config.yaml", 1800, call_id="call_2"),
        Turn(9, "user", "确认一下现在的值。", 700),
        Turn(10, "assistant", "读超时 30 秒，写超时 60 秒。", 1100),
    ]:
        s.append(t)
    return s

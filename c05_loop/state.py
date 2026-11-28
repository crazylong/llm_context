"""任务状态：跨轮要活下来的东西，都不在窗口里。

窗口每轮重发、每轮可能被裁；确认过的参数、产物路径、试过的动作，必须放在外面。
"""

from __future__ import annotations

from dataclasses import dataclass, field

from llm_context.c01_window.fingerprint import canonical


@dataclass
class TaskState:
    task: str
    confirmed: dict = field(default_factory=dict)   # 人确认过的参数
    facts: dict = field(default_factory=dict)       # 已确认的事实，按键去重
    artifacts: list = field(default_factory=list)   # 写出去的产物路径
    actions: list = field(default_factory=list)     # 做过的动作签名
    steps: int = 0
    retries: int = 0
    result: dict | None = None

    def confirm(self, key: str, value, by: str = "user") -> None:
        self.confirmed[key] = {"value": value, "by": by}

    def add_fact(self, key: str, value: str) -> bool:
        """同键覆盖，返回这一步是否真的带来了新事实。"""
        if self.facts.get(key) == value:
            return False
        self.facts[key] = value
        return True

    def is_confirmed(self, key: str | None) -> bool:
        return bool(key) and key in self.confirmed

    def signature(self, name: str, args: dict) -> str:
        """动作签名用规范化后的参数，键序变了也算同一个动作。"""
        return f"{name}:{canonical(args)}"

    def saw(self, sig: str) -> bool:
        return sig in self.actions

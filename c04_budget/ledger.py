"""预算账本：一道减法，不是一个百分比。

思考 token 落在哪一栏，各家接口不同，所以这里给两种布局：
- A：思考算在输出预留里（接口把思考计入 completion 侧）
- B：思考单独预留（接口把思考计入上下文总长）

用错布局去对账单，会差出一整块思考预算。
"""

from __future__ import annotations

from dataclasses import dataclass

LAYOUTS = ("A", "B")


@dataclass
class Budget:
    limit: int = 32768          # 模型这一次请求的输入上限
    output_reserve: int = 4096  # 给输出留的位置
    thinking: int = 2048        # 思考预算；布局 A 下它已含在 output_reserve 里
    layout: str = "B"

    def __post_init__(self) -> None:
        if self.layout not in LAYOUTS:
            raise ValueError(f"unknown layout: {self.layout}")
        if self.output_reserve + (0 if self.layout == "A" else self.thinking) >= self.limit:
            raise ValueError("预留已经超过上限，请求必然发不出去")

    def input_cap(self) -> int:
        """这一次请求里，除输出之外能用的输入额度。"""
        reserved = self.output_reserve + (0 if self.layout == "A" else self.thinking)
        return self.limit - reserved

    def history_room(self, *, tools: int, materials: int, attachments: int) -> int:
        room = self.input_cap() - tools - materials - attachments
        if room < 0:
            raise OverflowError("固定开销已经吃满，历史没有任何额度")
        return room


def tool_tokens(count: int, per_tool: int = 240) -> int:
    """工具定义 ≈ 工具数 × 单工具描述长度。数一遍，别抄常数。"""
    return count * per_tool

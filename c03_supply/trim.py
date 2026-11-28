"""工具结果裁剪：能用程序抽的，就别整段贴进窗口。

裁剪不是"截断"。截断会丢掉结尾的错误行，而错误行通常正是要看的那一行。
这里保留头尾、把中间折叠成一行计数，并把原文的路径带上。
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Trimmed:
    head: list[str]
    tail: list[str]
    omitted: int
    path: str

    def text(self) -> str:
        lines = self.head + [f"... 已省略 {self.omitted} 行（原文见 {self.path}）"] + self.tail
        return "\n".join(lines)


def trim_lines(raw: str, path: str, head: int = 5, tail: int = 5) -> Trimmed:
    """头 5 行 + 尾 5 行 + 一行占位。中间的内容靠 path 回读，不留在窗口。"""
    lines = raw.splitlines()
    if len(lines) <= head + tail:
        return Trimmed(lines, [], 0, path)
    return Trimmed(lines[:head], lines[-tail:], len(lines) - head - tail, path)


def build_log() -> str:
    """造一份 1200 行的构建日志：开头是环境信息，中间是栈帧，结尾是错误。"""
    head = [f"[build] step {i} ok" for i in range(1, 6)]
    body = [f"  at module_{i}.py:{i} in handler_{i}()" for i in range(1, 1191)]
    tail = [
        "  at runner.py:88 in main()",
        "  at cli.py:12 in <module>",
        "[build] 42 files compiled",
        "[build] artifacts/ written",
        "ERROR build failed at step 42",
    ]
    return "\n".join(head + body + tail)

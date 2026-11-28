"""降级：先无损、后有损。顺序反了，用户的原话比工具栈帧先被压掉。

- 只读工具结果：换成占位，保留调用标识和工具名；结论不留在窗口里，按存储层回读。
- 写操作回执：进事实槽，不进摘要链——它最容易在改写摘要时丢掉。
- 用户原话：靠摘要和事实槽，不指望它还在窗口里。
"""

from __future__ import annotations

from dataclasses import replace

from .store import Turn

PLACEHOLDER_TOKENS = 24
READONLY = {"read_file", "git_diff", "grep", "list_dir"}
DEFAULT_TOOL = "read_file"


def placeholder(turn: Turn, tool: str | None = None) -> Turn:
    """占位不是删除：id、工具名、省略量都在，原文按存储层回读。

    工具名由调用方从 assistant 轮的 `calls` 里查好传进来（见 `store.call_index`）。
    结果轮自己的 `calls` 是空的，只能退回 `DEFAULT_TOOL`——写操作会被标成只读。

    刻意不写结论。写了结论，取摘要的人就会以为窗口里有事实——
    而占位里的结论迟早会跟原文不一致（原文改了、占位没改）。
    """
    text = f"[占位] {tool or DEFAULT_TOOL}({turn.call_id}) 结果已省略 {turn.tokens} tokens"
    return replace(turn, text=text, tokens=PLACEHOLDER_TOKENS)


def is_readonly(tool: str) -> bool:
    return tool in READONLY


def write_receipt(turn: Turn, facts: list) -> None:
    facts.append({"key": "written", "text": turn.text, "source": f"turn:{turn.i}"})

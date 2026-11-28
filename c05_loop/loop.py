"""循环本体：四件事——取材料、调模型、执行工具、判断停不停。

模型这里是一个按脚本返回的假模型（`script`）。真模型只换掉脚本，循环不变：
这也是本系列敢用离线断言的原因——要证明的是循环逻辑，不是模型多聪明。
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from llm_context.c01_window.messages import assert_pairs
from llm_context.c02_prompt.validate import validate

from .state import TaskState

MAX_STEPS = 8
MAX_RETRIES = 2
STALL_K = 2

_FACT = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)\s*[:=]\s*(.+)$")


def _split_fact(obs: str) -> tuple[str, str] | None:
    """从工具结果里抽一条 key=value；冒号写法也认（read_file 返回的就是冒号）。"""
    m = _FACT.match(obs.strip())
    return (m.group(1), m.group(2).strip()) if m else None


class ToolCrash(RuntimeError):
    """工具执行到一半连接断了：这次调用没有结果。"""


class Denied(PermissionError):
    """没拿到确认就写外部状态。"""


@dataclass
class Run:
    history: list
    state: TaskState
    reason: str
    ok: bool


def execute(name: str, args: dict, state: TaskState) -> str:
    """假执行器。真实系统这里是工具网关，也是 09 篇的边界。"""
    if name == "read_file":
        return "read_timeout: 60"
    if name == "ask_user":
        key = args["key"]
        state.confirm(key, args.get("value", True), "user")
        return f"{key}={args.get('value', True)}"
    if name == "write_file":
        guard = args.get("guard")
        if not state.is_confirmed(guard):
            raise Denied(f"{args['path']} 需要先确认 {guard}")
        state.artifacts.append(args["path"])
        return f"已写入 {args['path']}"
    if name == "deploy":
        raise ToolCrash("deploy 连接被重置")
    raise ValueError(f"未知工具: {name}")


def _fmt(args: dict) -> str:
    return ", ".join(f"{k}={v}" for k, v in args.items())


def run(script, state: TaskState, materials, max_steps: int = MAX_STEPS,
        max_retries: int = MAX_RETRIES, stall_k: int = STALL_K) -> Run:
    history: list[dict] = []
    stall = 0

    for turn, out in enumerate(script, 1):
        if turn > max_steps:
            return Run(history, state, f"步数上限 {max_steps}", False)
        state.steps = turn

        # 1. 输出：先过校验层，再决定算不算"完成"
        if "final" in out:
            errs = validate(out["final"], materials=materials)
            if errs:
                state.retries += 1
                if state.retries >= max_retries:
                    return Run(history, state, "校验重试到上限", False)
                # 失败的原文不进历史，只回一条可执行的纠错说明
                history.append({"role": "user", "content": "未通过校验：" + "；".join(errs)})
                continue
            state.result = out["final"]
            history.append({"role": "assistant", "content": out["final"]["answer"]})
            return Run(history, state, "完成判据", True)

        # 2. 工具调用：重复动作先拦，别等窗口满
        name, args = out["tool"], out.get("args", {})
        sig = state.signature(name, args)
        if state.saw(sig):
            return Run(history, state, f"重复动作（第 {turn} 步）", False)
        state.actions.append(sig)

        cid = f"call_{turn}"
        history.append({"role": "assistant", "content": "",
                        "tool_calls": [{"id": cid, "name": name, "args": args}]})
        before_artifacts = len(state.artifacts)
        try:
            obs = execute(name, args, state)
        except ToolCrash as e:
            # 没拿到结果的调用不许留在历史里：下一轮发出去就是 400（01 篇）
            history.pop()
            print(f"第 {turn} 轮 {name}({_fmt(args)}) 崩溃：{e}；该轮消息整条丢弃")
            stall += 1
            if stall >= stall_k:
                return Run(history, state, f"无进展（连续 {stall} 步）", False)
            continue
        except Denied as e:
            obs = f"拒绝：{e}"

        history.append({"role": "tool", "tool_call_id": cid, "content": obs})
        print(f"第 {turn} 轮 {name}({_fmt(args)}) → {obs}")
        assert_pairs(history)   # 每轮都查：不等下一轮 400 才发现

        # 3. 写回状态并判有无进展：同键同值不算新事实，产物按条数算
        fact = _split_fact(obs)
        gained = state.add_fact(*fact) if fact else False
        gained = gained or len(state.artifacts) > before_artifacts
        if gained:
            stall = 0
        else:
            stall += 1
            if stall >= stall_k:
                return Run(history, state, f"无进展（连续 {stall} 步）", False)

    return Run(history, state, "步数用完", False)

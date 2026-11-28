"""05 篇演示：python -m llm_context.c05_loop.demo

四组主场景（正常路径、校验重试、重复动作、工具崩溃），另加拒绝、
步数上限与无进展三组停止条件的探针。demo 在进入循环前调用 03 / 04；
run() 只做校验、执行、写回与停止，输出每一轮的动作与停止原因。
"""

from __future__ import annotations

import contextlib
import io

from llm_context.c01_window.messages import assert_pairs
from llm_context.c03_supply.retrieve import build_corpus, select
from llm_context.c04_budget.ledger import Budget, tool_tokens

from .loop import STALL_K, run
from .state import TaskState

TASK = "把 read_timeout 从 60 改到 30"
MATERIAL_TOKENS = 1200

# 只读脚本：三个不同路径，假执行器每次都返回同一行；靠去重才判得出"无进展"
READONLY = [
    {"tool": "read_file", "args": {"path": "config.yaml"}},
    {"tool": "read_file", "args": {"path": "backup.yaml"}},
    {"tool": "read_file", "args": {"path": "legacy.yaml"}},
]


def main() -> None:
    # 03：材料先过四道闸；04：算这一轮还能放多少
    sel = select(build_corpus(), tenant="t1", cutoff="2025-11-21")
    ids = [d.id for d in sel.docs]
    room = Budget(32768, 4096, 2048, "B").history_room(
        tools=tool_tokens(4), materials=MATERIAL_TOKENS, attachments=0
    )
    print(f"任务：{TASK}")
    print(f"材料：{len(ids)} 条（{'、'.join(ids)}），{MATERIAL_TOKENS} tokens；历史余量 {room}")
    assert room == 24464 and ids == ["doc-2", "doc-6"]

    # 场景 1：正常路径。写之前必须拿到确认，确认落在状态里而不是窗口里
    happy = [
        {"tool": "read_file", "args": {"path": "config.yaml"}},
        {"tool": "ask_user", "args": {"key": "apply_patch", "value": "读超时改 30"}},
        {"tool": "write_file", "args": {"path": "config.yaml", "guard": "apply_patch"}},
        {"final": {"answer": "读超时已改为 30 秒。", "citations": ["doc-2"], "confidence": "high"}},
    ]
    r1 = run(happy, TaskState(TASK), ids)
    assert_pairs(r1.history)
    print(f"停止：{r1.reason}（{r1.state.steps} 步）")
    assert r1.ok and r1.reason == "完成判据" and r1.state.steps == 4
    assert r1.state.confirmed["apply_patch"]["by"] == "user", "确认要落进状态"
    assert r1.state.artifacts == ["config.yaml"]
    print(f"确认记录：apply_patch by={r1.state.confirmed['apply_patch']['by']}")
    print(f"事实：{len(r1.state.facts)} 条（{'、'.join(r1.state.facts)}）")

    # 场景 2：校验一直不过。失败原文不进历史，只回一条纠错说明，到上限就停
    bad = {"answer": "改了。", "confidence": "high"}   # 缺 citations
    r2 = run([{"final": bad}, {"final": bad}], TaskState(TASK), ids)
    print(f"重试场景：失败 {r2.state.retries} 次 → 停止：{r2.reason}")
    assert not r2.ok and r2.reason == "校验重试到上限" and r2.state.retries == 2

    # 场景 3：同一个动作做第二遍，说明它在转圈
    same = {"tool": "read_file", "args": {"path": "config.yaml"}}
    r3 = run([same, dict(same)], TaskState(TASK), ids)
    print(f"重复场景：{r3.reason}")
    assert not r3.ok and r3.reason.startswith("重复动作") and r3.state.steps == 2

    # 场景 4：工具崩了。整条 assistant 消息丢弃，历史里不留没有结果的调用
    r4 = run([
        {"tool": "deploy", "args": {"target": "prod"}},
        {"final": {"answer": "读超时已改为 30 秒。", "citations": ["doc-2"], "confidence": "high"}},
    ], TaskState(TASK), ids)
    assert_pairs(r4.history)
    dangling = [m for m in r4.history if m.get("tool_calls")]
    assert dangling == [], "崩溃那一轮的调用不许留在历史里"
    assert r4.state.artifacts == [] and r4.ok
    print(f"崩溃后：悬挂调用 {len(dangling)} 条；{r4.reason}")

    # 场景 5：没确认就写，执行器拒绝；拒绝行进输出，产物仍是空的
    r5 = run([
        {"tool": "write_file", "args": {"path": "config.yaml", "guard": "apply_patch"}},
        {"final": {"answer": "读超时已改为 30 秒。", "citations": ["doc-2"], "confidence": "high"}},
    ], TaskState(TASK), ids)
    print(f"拒绝后：artifacts {len(r5.state.artifacts)} 条；{r5.reason}")
    assert r5.state.artifacts == [] and r5.ok

    # 场景 6：步数上限。max_steps=1 时第 2 轮一开始就撞上限
    r6 = run(happy, TaskState(TASK), ids, max_steps=1)
    print(f"上限场景：{r6.reason}")
    assert r6.reason == "步数上限 1"

    # 场景 7：只读重复。先证明同一事实不会把列表撑长，再证明会停在无进展
    assert 2 <= STALL_K <= len(READONLY)
    with contextlib.redirect_stdout(io.StringIO()):
        r_two = run(READONLY[:2], TaskState(TASK), ids)
    assert len(r_two.state.facts) == 1, "第二次读入同一事实，条数不能变"
    print(f"只读两次：事实 {len(r_two.state.facts)} 条")
    r7 = run(READONLY, TaskState(TASK), ids)
    print(f"只读重复：{r7.reason}，共 {r7.state.steps} 步")
    assert not r7.ok and r7.reason.startswith("无进展") and r7.state.steps == 3

    # 场景 8：K 大于只读脚本长度 N，循环先走"步数用完"，无进展等不到
    r8 = run(READONLY, TaskState(TASK), ids, stall_k=4)
    print(f"K 大于脚本长度：{r8.reason}")
    assert r8.reason == "步数用完"

    # 场景 9：K=1 时正常路径仍以完成判据结束（ask_user 现在返回一条新事实）
    with contextlib.redirect_stdout(io.StringIO()):
        r9 = run(happy, TaskState(TASK), ids, stall_k=1)
    print(f"K=1 正常路径：{r9.reason}（{r9.state.steps} 步）")
    assert r9.ok and r9.reason == "完成判据" and r9.state.steps == 4

    print("demo ok")


if __name__ == "__main__":
    main()

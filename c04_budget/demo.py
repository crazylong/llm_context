"""04 篇演示：python -m llm_context.c04_budget.demo

账本两种布局、两种裁剪场景、静态段时钟检查，以及一组超大的 rules
用来说明：静态段不进可截序列，可截段用尽时必须抛 OverflowError。
"""

from __future__ import annotations

from dataclasses import replace

from .assemble import build_segments, fit, total
from .ledger import Budget, tool_tokens
from .static import ClockInStatic, assert_no_clock, static_fp, static_text

LIMIT, OUT, THINK = 32768, 4096, 2048
CAP_B = LIMIT - OUT - THINK          # 26624：布局 B 下除输出与思考之外的输入额度
CAP_A = LIMIT - OUT                  # 28672：布局 A 把思考算在输出预留里


def _find(segs, kind):
    return next(s for s in segs if s.kind == kind)


def main() -> None:
    b = Budget(LIMIT, OUT, THINK, layout="B")
    a = Budget(LIMIT, OUT, THINK, layout="A")
    assert (b.input_cap(), a.input_cap()) == (CAP_B, CAP_A)

    room_b = b.history_room(tools=tool_tokens(13), materials=9000, attachments=3200)
    room_a = a.history_room(tools=tool_tokens(13), materials=9000, attachments=3200)
    print(f"账本 布局B：上限 {LIMIT} − 输出 {OUT} − 思考 {THINK} − 工具 {tool_tokens(13)} "
          f"− 材料 9000 − 附件 3200 = 历史 {room_b}")
    print(f"账本 布局A：历史 {room_a}（思考含在输出预留里，差 {room_a - room_b}）")
    assert room_b == 11304 and room_a == 13352

    # 场景 1：历史很长。三步裁到位，不需要截断。
    segs = build_segments()
    assert total(segs) == 44000
    kept, steps, after = fit(segs, CAP_B)
    detail = "、".join(f"{n} {v}" for n, v in steps)
    print(f"长会话裁剪：44000 → {after}；{detail}")
    assert after == CAP_B
    assert [n for n, _ in steps] == ["材料去重", "工具减配", "历史降级"]
    assert len([s for s in kept if s.kind == "tools"]) == 9, "工具应减到 9 个"

    # 场景 2：有人把整个 diff 贴进来，历史很短。三步之后仍然超，只能截断。
    wide = build_segments(history_tokens=3000, materials=[
        ("diff 片段 A", 12000), ("旧设计文档", 8000),
        ("diff 片段 A", 12000), ("测试日志摘要", 8000),
    ])
    assert total(wide) == 52000
    kept2, steps2, after2 = fit(wide, CAP_B)
    detail2 = "、".join(f"{n} {v}" for n, v in steps2)
    print(f"贴大 diff：52000 → {after2}；{detail2}")
    assert after2 == CAP_B and len(steps2) == 4
    cut = next(s for s in kept2 if "[截断" in s.text)
    print(f"截断留痕：{cut.text}")
    assert "[截断 9416 tokens]" in cut.text, cut.text
    # 截断只落在可再生段；规则、示例这些静态段不能带留痕。
    assert all(s.kind in ("materials", "history") for s in kept2 if "[截断" in s.text)

    # 场景 3：规则段超大。规则属于静态段，不在可截序列里；可截段用尽仍超，必须报错。
    heavy = build_segments()
    _find(heavy, "rules").tokens = 30000
    try:
        fit(heavy, CAP_B)
    except OverflowError:
        print(f"规则超限：抛 OverflowError；rules 仍 {_find(heavy, 'rules').tokens}")
    else:
        raise AssertionError("静态段不可截，超限必须抛 OverflowError")
    assert _find(heavy, "rules").tokens == 30000, "静态段不该被截断"

    # 静态段：时间戳放在末段，值不同也不改静态指纹；写进规则段就变了。
    r1 = build_segments()
    _find(r1, "input").text += "  2026-11-21T18:40"
    r2 = build_segments()
    _find(r2, "input").text += "  2026-11-21T19:02"
    r3 = build_segments()
    _find(r3, "rules").text += "  2026-11-21T19:02"

    for r in (r1, r2):
        assert_no_clock(static_text(r))  # 末段的时钟不进静态指纹
    assert static_fp(r1) == static_fp(r2), "时间戳在末段时，静态指纹不该变"
    assert static_fp(r1) != static_fp(r3), "时间戳进了规则段，静态指纹必须变"

    print(f"静态指纹：时间戳在末段 {static_fp(r1)} / {static_fp(r2)}（相同）；"
          f"写进系统段 {static_fp(r3)}（不同）")

    try:
        assert_no_clock(static_text(r3), "rules")
    except ClockInStatic as e:
        print(f"系统段含时钟被拦下：{e}")
    else:
        raise AssertionError("规则段里的时间戳应被拦下")

    print("demo ok")


if __name__ == "__main__":
    main()

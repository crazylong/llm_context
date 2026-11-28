"""07 篇演示：python -m llm_context.c07_quality.demo

四组：同一话题的准入裁决、同权威两向与同时间、不可核来源的 pending、
子任务回传物与 stale 过滤。
"""

from __future__ import annotations

from .slots import Claim, Slots, build_claims
from .subtask import assert_compact, fake_subtask, usable


def main() -> None:
    # 1. 同一话题三条说法，只有一条能留在槽里
    slots = Slots()
    for c in build_claims():
        verdict = slots.admit(c)
        print(f"准入 {c.kind:<9} {c.value:>2}（{c.updated}）→ {verdict}")
    winner = slots.get("read_timeout")
    assert winner is not None and winner.value == "30" and winner.kind == "confirmed"
    assert [v for _, v, _ in slots.log] == ["accepted", "replaced", "rejected"]
    print(f"槽里留下：{winner.value}（{winner.kind}，来源 {winner.source}）")

    # 2. 同权威时由时间决定。两个方向各起一个 Slots，别碰主实例的整表断言
    print("同权威、时间更新：")
    newer = Slots()
    for c in [
        Claim("read_timeout", "60", "ops/runbook.md", "official", "2026-01-01"),
        Claim("read_timeout", "30", "ops/runbook.md", "official", "2026-02-01"),
    ]:
        print(f"  准入 {c.kind:<9} {c.value:>2}（{c.updated}）→ {newer.admit(c)}")
    assert newer.log[-1][1] == "replaced" and newer.get("read_timeout").value == "30"

    print("同权威、时间更旧：")
    older = Slots()
    for c in [
        Claim("read_timeout", "30", "ops/runbook.md", "official", "2026-02-01"),
        Claim("read_timeout", "60", "ops/runbook.md", "official", "2026-01-01"),
    ]:
        print(f"  准入 {c.kind:<9} {c.value:>2}（{c.updated}）→ {older.admit(c)}")
    assert older.log[-1][1] == "rejected" and older.get("read_timeout").value == "30"

    print("同权威、同时间：")
    tie = Slots()
    for c in [
        Claim("read_timeout", "60", "ops/runbook.md", "official", "2026-02-01"),
        Claim("read_timeout", "30", "docs/old.md", "official", "2026-02-01"),
    ]:
        print(f"  准入 {c.kind:<9} {c.value:>2}（{c.updated}）→ {tie.admit(c)}")
    assert tie.log[-1][1] == "rejected" and tie.get("read_timeout").value == "60"

    # 3. 不可核来源：空槽只回 pending，不占槽；已有槽直接拒绝
    print("空槽遇不可核来源：")
    pending = Slots()
    guess = Claim("read_timeout", "45", "assistant:猜测", "guess", "2026-11-21")
    print(f"  空槽 guess → {pending.admit(guess)}；get()={pending.get('read_timeout')}")
    unknown = Claim("read_timeout", "99", "vendor:handbook", "vendor_doc", "2026-11-21")
    print(f"  空槽 vendor_doc → {pending.admit(unknown)}；get()={pending.get('read_timeout')}")
    assert pending.get("read_timeout") is None

    occupied = Slots()
    occupied.admit(Claim("read_timeout", "30", "user:第 9 轮确认", "confirmed", "2026-11-21"))
    print(f"  已有槽 vendor_doc → {occupied.admit(unknown)}；槽里 {occupied.get('read_timeout').value}")
    assert occupied.get("read_timeout").value == "30"

    # 4. 子任务从空历史起步是调用方的事；这里只约束回传物的形状
    materials = [{"id": "doc-2", "text": "读超时 30 秒，写超时 60 秒。" * 20},
                 {"id": "doc-6", "text": "失败重试 2 次，指数退避。" * 20}]
    out = fake_subtask("读超时多少？", materials, ["doc-2"])
    assert_compact(out)
    assert "text" not in out and out["evidence"] == ["doc-2"]
    print(f"子任务回传：{out}")

    negatives = [
        ("raw_text", {"claim": "读超时 30 秒", "evidence": ["doc-2"],
                      "raw_text": "读超时 30 秒。原始日志：……"}),
        ("缺 tokens", {"claim": "读超时 30 秒", "evidence": ["doc-2"]}),
        ("超长", {"claim": "读超时 30 秒", "evidence": ["doc-2"], "tokens": 999}),
    ]
    for label, bad in negatives:
        try:
            assert_compact(bad)
        except ValueError as e:
            print(f"负例 {label}：{e}")
        else:
            raise AssertionError(f"{label} 应被拒绝")

    # 5. 摘要里被写死的旧结论：标 stale 之后不参与装配
    facts = [
        {"key": "read_timeout", "value": "60", "turn": 5, "status": "stale"},
        {"key": "read_timeout", "value": "30", "turn": 9, "status": "fresh"},
    ]
    live = usable(facts)
    print(f"脏样本：可用事实 {len(live)} 条，值 {[f['value'] for f in live]}")
    assert live == [facts[1]], "stale 的旧结论不能进窗口"

    print("demo ok")


if __name__ == "__main__":
    main()

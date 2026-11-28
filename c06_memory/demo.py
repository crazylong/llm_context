"""06 篇演示：python -m llm_context.c06_memory.demo

六件事：摘要读原文、事实槽合并、水位线提交、占位降级、取消修补、长期记忆准入与删除。
"""

from __future__ import annotations

from llm_context.c01_window.messages import assert_pairs
from llm_context.c01_window.tokenize import count

from .compact import Watermark, build_window, merge, summarize
from .degrade import PLACEHOLDER_TOKENS, is_readonly, placeholder, write_receipt
from .histfix import order_results, repair_after_cancel
from .memory import FactBook, Unauthorized, summary_with
from .store import build_store, call_index

CAP = 11304          # 04 篇那张账本里的历史额度
WATERMARK = 6
RECENT = 4


def main() -> None:
    store = build_store()
    total = sum(t.tokens for t in store.all())
    print(f"存储层：{len(store.all())} 轮，原文 {total} tokens（窗口里最后只留 {RECENT} 轮）")
    assert total == 6280

    # 工具名只在 assistant 轮上；结果轮只有 call_id。
    index = call_index(store.all())
    print(f"工具索引：call_1 → {index['call_1']}，call_2 → {index['call_2']}")
    assert index["call_2"] == "write_file"

    # 1. 摘要读原文 vs 读窗口。读窗口会把事实压没。
    summary = summarize(store.upto(WATERMARK))
    print(f"原文摘要：{summary}")
    assert "read_timeout=60" in summary

    window_turns = []
    for t in store.upto(WATERMARK):
        tool = index.get(t.call_id) if t.call_id else None
        window_turns.append(placeholder(t, tool) if tool and is_readonly(tool) else t)
    window_summary = summarize(window_turns)
    print(f"窗口摘要：{window_summary}")
    assert "read_timeout" not in window_summary, "读窗口的摘要会丢事实"

    # 2. 事实槽优先：摘要说 60，回执说 30，窗口里只能留一个数。
    slots = [{"key": "read_timeout", "value": "30", "source": "turn:8"}]
    merged = merge(summary, slots)
    print(f"事实槽合并：{merged}")
    assert "read_timeout=30" in merged and "read_timeout=60" not in merged

    kept, _, used = build_window(store, merged, WATERMARK, RECENT, CAP)
    window_text = merged + "".join(t.text for t in kept)
    print(f"窗口：摘要 {count(merged)} + 原文 {sum(t.tokens for t in kept)} = {used} / 上限 {CAP}")
    assert used == 4015 and used <= CAP
    assert "read_timeout=60" not in window_text

    # 3. 水位线未提交：新摘要已生成，窗口仍用旧水位线，turn 7 的原文还在。
    wm = Watermark(committed=WATERMARK)
    wm.stage(WATERMARK + 2)
    before, _, _ = build_window(store, merged, wm.committed, RECENT, CAP)
    assert 7 in [t.i for t in before], "水位线没提交，被盖住的原文不能消失"
    wm.commit()
    after, _, _ = build_window(store, merged, wm.committed, RECENT, CAP)
    print(f"水位线：预提交 8 时仍含 turn 7；提交后 {wm.committed}，窗口剩 {[t.i for t in after]}")
    assert 7 not in [t.i for t in after]

    # 4. 占位：1800 → 24，调用标识还在，工具名不写死
    turn3 = store.upto(3)[-1]
    ph = placeholder(turn3, index[turn3.call_id])
    print(f"占位：turn {ph.i} 从 {turn3.tokens} → {ph.tokens} tokens，保留 {ph.call_id}")
    assert ph.tokens == PLACEHOLDER_TOKENS and ph.call_id == "call_1"
    assert "read_file" in ph.text

    # 写操作的回执不进摘要链，进事实槽；写结果也不进占位。
    receipts: list = []
    turn8 = store.after(7)[0]
    tool8 = index[turn8.call_id]
    assert tool8 == "write_file" and not is_readonly(tool8)
    write_receipt(turn8, receipts)
    print(f"写回执：{receipts[0]['text']}（来源 {receipts[0]['source']}）")
    assert receipts[0]["source"] == "turn:8"
    print(f"turn 8：工具 {tool8}，不走占位")

    # 5. 取消修补：写操作不能假设没执行
    hist = [{"role": "assistant", "content": "",
             "tool_calls": [{"id": "call_2", "name": "write_file", "args": {"path": "config.yaml"}}]}]
    repair_after_cancel(hist)
    assert_pairs(hist)
    print(f"取消修补：补 1 条结果，{hist[-1]['content']}")

    # 6. 并行结果按调用顺序写回，不按到达顺序
    calls = [("call_1", "read_file"), ("call_2", "read_file"), ("call_3", "read_file")]
    arrived = {"call_3": "c", "call_2": "b", "call_1": "a"}
    ordered = order_results(calls, arrived)
    print(f"并行写回：到达 {list(arrived)} → 写回 {[cid for cid, _ in ordered]}")
    assert [cid for cid, _ in ordered] == ["call_1", "call_2", "call_3"]

    # 7. 长期记忆：只允许三类，必须有来源；删除要联动摘要，且只删一条。
    book = FactBook()
    f = book.write("confirmed_fact", "read_timeout", "30", "user:第 9 轮确认", ttl_days=30)
    book.write("task", "next_step", "回归用例补完", "user:第 10 轮", ttl_days=7)
    assert f.active
    snapshot = summary_with(book.active())
    assert snapshot == "长期记忆：read_timeout=30；next_step=回归用例补完"
    refused = 0
    for bad in [("闲聊", "今天天气不错"), ("confirmed_fact", "")]:
        category = bad[0]
        source = "user" if bad[1] else ""
        try:
            book.write(category, "x", "y", source)
        except Unauthorized as e:
            refused += 1
            print(f"写入被拒：{e}")
    assert refused == 2, "两条非法写入都必须抛 Unauthorized"
    assert len(book.active()) == 2, "被拒的写入不能留在库里"
    book.forget("read_timeout")
    left = summary_with(book.active())
    print(f"删除后：{left}；剩 {len(book.active())} 条")
    assert left == "长期记忆：next_step=回归用例补完"
    assert left != snapshot and "read_timeout" not in left and "next_step" in left

    print("demo ok")


if __name__ == "__main__":
    main()

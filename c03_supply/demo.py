"""03 篇演示：python -m llm_context.c03_supply.demo

四件事各跑一遍：材料漏斗、两轮排序的指纹、日志裁剪、OCR 低置信页；
末尾再加一个没有 path 的反例，证明来源检查不是恒真。
"""

from __future__ import annotations

from llm_context.c01_window.fingerprint import fp

from .digest import assert_sourced, digest
from .ocr import LowConfidenceError, assert_usable, build_pages, mark
from .retrieve import build_corpus, select
from .trim import build_log, trim_lines

EXPECTED_TRACE = {"候选": 6, "租户/时效": 4, "同族取新": 3, "内容去重": 2}


def main() -> None:
    docs = build_corpus()

    # 第一轮：相关性排序 A。第二轮：同样的集合，分数变了，顺序也就变了。
    round1 = select(docs, tenant="t1", cutoff="2025-11-21", scores={"doc-2": 0.9, "doc-6": 0.4})
    round2 = select(docs, tenant="t1", cutoff="2025-11-21", scores={"doc-2": 0.3, "doc-6": 0.8})

    trace = " → ".join(f"{k} {v}" for k, v in round1.trace.items())
    print(f"材料漏斗：{trace}")
    assert round1.trace == EXPECTED_TRACE, round1.trace

    ids1 = [d.id for d in round1.docs]
    ids2 = [d.id for d in round2.docs]
    print(f"两轮集合相同：{set(ids1) == set(ids2)}；顺序 {ids1} vs {ids2}")
    print(f"前缀指纹：{fp(''.join(ids1))} vs {fp(''.join(ids2))}")
    assert set(ids1) == set(ids2), "两轮应召回到同一批材料"
    assert ids1 != ids2, "分数变了，顺序应该变——这正是它不能进缓存前缀的原因"
    assert fp("".join(ids1)) != fp("".join(ids2))

    # 日志：1200 行进窗口前裁成 11 行，错误行必须留在尾部。
    raw = build_log()
    t = trim_lines(raw, "build/app.log")
    out = t.text()
    print(f"日志裁剪：{len(raw.splitlines())} 行 → {len(out.splitlines())} 行（省略 {t.omitted} 行）")
    assert len(raw.splitlines()) == 1200
    assert t.omitted == 1190 and len(out.splitlines()) == 11
    assert "ERROR build failed at step 42" in out, "裁剪不能把结尾的错误行丢掉"
    assert "module_600.py" not in out, "中间的栈帧不该留在窗口里"

    # 长文件：窗口里只放路径、目的和摘要。
    item = digest("build/app.log", raw, aim="定位第 42 步失败原因")
    assert_sourced([item])
    print(f"长文件进窗口：{item['raw_chars']} 字符 → 摘要 {len(item['summary'])} 字符 + 路径")
    assert item["raw_chars"] > 20000 and len(item["summary"]) == 180

    # 反例：没有 path 的条目必须被拦下。
    # 用 raised 标志而不是 try 完就算过：删掉 assert_sourced 里的 raise，这条断言会失败。
    raised = False
    try:
        assert_sourced([{"summary": "没有路径的摘要"}])
    except ValueError:
        raised = True
    assert raised, "没有来源路径的条目必须被 assert_sourced 拦下"

    # OCR：低置信页只标记，引用时才报错。
    pages = mark(build_pages())
    bad = [p.page for p in pages if not p.usable]
    print(f"OCR 低置信页：{bad}（阈值 0.90）")
    assert bad == [7]
    assert_usable(pages, 3)  # 第 3 页可以引用
    try:
        assert_usable(pages, 7)
    except LowConfidenceError as e:
        print(f"引用第 7 页被拦下：{e}")
    else:
        raise AssertionError("第 7 页置信度 0.61，不应通过")

    print("demo ok")


if __name__ == "__main__":
    main()

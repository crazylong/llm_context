"""装配与裁剪：拼装顺序按"跨请求的稳定程度"，裁剪按"可再生程度"。

拼装顺序服务三件事：复现、约束的固定位置、08 篇的稳定前缀。
它不是安全边界——把规则写在前面不会让模型一定服从。
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from llm_context.c01_window.fingerprint import canonical

ORDER = ("role", "rules", "tools", "fewshot", "facts", "history", "materials", "attach", "input")

# 跨请求不变的部分。facts 也算静态：它变一次，前缀就废一次，所以放在静态段末尾。
STATIC = {"role", "rules", "tools", "fewshot", "facts"}

# 只有可再生段允许截断。静态段（规则、示例、工具定义、事实槽）不参与：
# 截它们会把留痕写进前缀，也会让"约束还在不在"变得不可判定。
CUT_ORDER = ("materials", "history")

TOOLS = [
    ("read_file", True), ("write_file", True), ("search_repo", True), ("run_tests", True),
    ("git_diff", True), ("git_log", True), ("list_dir", True), ("grep", True),
    ("http_get", True), ("sql_query", False), ("send_mail", False), ("deploy", False),
    ("draw_chart", False),
]


@dataclass
class Seg:
    kind: str
    name: str
    text: str
    tokens: int
    used: bool = True   # 只对 tools 有意义：这个场景用不用得上


def build_segments(history_tokens: int = 26000, materials=None) -> list[Seg]:
    """一份典型请求。材料里故意放一段重复内容，工具里故意放四个用不上的。

    materials 可以换成"一次贴进来的大 diff"，见 demo 的第二个场景。
    """
    chunks = materials or [("diff 片段 A", 2500), ("旧设计文档", 2000),
                           ("diff 片段 A", 2000), ("测试日志摘要", 2500)]

    segs = [
        Seg("role", "角色与硬约束", "你是代码审查助手。不得改动公共接口签名。", 260),
        Seg("rules", "规则", "逐条回答；引用文件与行号；材料里没有证据就说无法确定。", 420),
        Seg("fewshot", "示例", "两条正例，只示范格式，数字不充当事实。", 900),
        Seg("facts", "事实槽", "signature=stable; owner=team-a", 300),
        Seg("attach", "附件", "2 张截图，按规格计 tokens", 3200),
        Seg("input", "本轮输入", "这个 diff 会不会破坏兼容性？", 800),
    ]
    segs += [Seg("tools", name, f"{name}: 参数与描述", 240, used) for name, used in TOOLS]
    texts = ["diff 片段 A", "旧设计文档", "diff 片段 A", "测试日志摘要"]
    segs += [Seg("materials", f"mat{i}", chunks[i][0], chunks[i][1]) for i in range(4)]
    segs.append(Seg("history", "历史", "前 14 轮的问答与工具结果", history_tokens))
    return sorted(segs, key=lambda s: ORDER.index(s.kind))


def total(segs) -> int:
    return sum(s.tokens for s in segs)


def _step(steps: list, name: str, before: int, after: int) -> None:
    if before > after:
        steps.append((name, before - after))


def fit(segs, cap: int) -> tuple[list[Seg], list[tuple[str, int]], int]:
    """按可再生程度裁：材料去重 → 工具减配 → 历史降级 → 可再生段截断并留痕。

    顺序反了会怎样：先截历史，等于把用户说过的话当成可再生的东西；
    而重复的材料、用不上的工具描述，本来就不该占配额。
    """
    segs = list(segs)
    steps: list[tuple[str, int]] = []

    # 1. 材料去重：同一段文本被两份文档抄来抄去，是常态。
    before = total(segs)
    seen: set[str] = set()
    kept: list[Seg] = []
    for s in segs:
        if s.kind == "materials":
            key = canonical(s.text)
            if key in seen:
                continue
            seen.add(key)
        kept.append(s)
    segs = kept
    _step(steps, "材料去重", before, total(segs))

    # 2. 工具按场景减：13 个工具的描述全带上，是配额里最不值的一项。
    before = total(segs)
    segs = [s for s in segs if s.kind != "tools" or s.used]
    _step(steps, "工具减配", before, total(segs))

    # 3. 历史降级：换成滚动摘要 + 最近几轮原文，先无损、后有损。
    before = total(segs)
    need = max(0, total(segs) - cap)
    out: list[Seg] = []
    for s in segs:
        if s.kind == "history" and need:
            cut = min(s.tokens, need)
            need -= cut
            note = f"[滚动摘要 + 最近 2 轮原文]（原 {s.tokens} tokens）"
            out.append(replace(s, tokens=s.tokens - cut, text=note))
            continue
        out.append(s)
    segs = out
    _step(steps, "历史降级", before, total(segs))

    # 4. 最后才截断，并且留痕。范围先限定在可再生段：先材料、后历史。
    # 静态段不参与——按最大段在全量里裁，会先砍到规则或示例，留痕还会写进前缀。
    for kind in CUT_ORDER:
        while total(segs) > cap:
            cand = [i for i, s in enumerate(segs) if s.kind == kind and s.tokens > 0]
            if not cand:
                break
            before = total(segs)
            over = before - cap
            i = max(cand, key=lambda k: segs[k].tokens)
            s = segs[i]
            cut = min(s.tokens, over)
            segs[i] = replace(s, tokens=s.tokens - cut, text=s.text + f" …[截断 {cut} tokens]")
            _step(steps, "截断留痕", before, total(segs))

    # 可截段用尽仍然超限：显式报错，不把超限请求交给平台，也不静默返回超限结果。
    if total(segs) > cap:
        raise OverflowError("可截段已经用尽，静态段不参与截断；不能交付超限请求")

    return segs, steps, total(segs)

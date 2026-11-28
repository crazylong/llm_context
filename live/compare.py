"""真实模型对照：12 条用例 × 2 个提示词版本，结果写 fixtures/recorded。

跑法（key 只走环境变量，不落盘）：

    export LLM_API_KEY=...
    export LLM_MODEL=glm-5.3
    python -m llm_context.live.compare

判据是关键词命中（case.must），和 10 篇的离线演示同一套口径；
通过与否只由本地代码判定，不额外调模型当裁判。
"""

from __future__ import annotations

import os
import sys
import time

from llm_context.c10_compare.stats import bootstrap_ci, fmt, verdict
from llm_context.live import record

MATERIALS = {
    "doc-2": "配置说明：读超时 30 秒，写超时 60 秒。单位是秒。",
    "doc-6": "配置说明：失败重试 2 次，采用指数退避。",
}

# (id, question, material_ids, must)
CASES = [
    ("q01", "读超时是多少秒？", ("doc-2",), ("30",)),
    ("q02", "写超时是多少秒？", ("doc-2",), ("60",)),
    ("q03", "读超时和写超时哪个大？", ("doc-2",), ("写",)),
    ("q04", "写超时是读超时的几倍？", ("doc-2",), ("2",)),
    ("q05", "读超时低于写超时吗？", ("doc-2",), ("低于",)),
    ("q06", "只记一个超时值的话，读超时是多少？", ("doc-2",), ("30",)),
    ("q07", "读超时是多少？失败重试几次？", ("doc-2", "doc-6"), ("30", "2")),
    ("q08", "重试几次，读超时多少？", ("doc-2", "doc-6"), ("2", "30")),
    ("q09", "把读超时和重试次数一起告诉我。", ("doc-2", "doc-6"), ("30", "2")),
    ("q10", "重试的退避上限是多少毫秒？", ("doc-2",), ("无法确定",)),
    ("q11", "连接超时是多少？", ("doc-2",), ("无法确定",)),
    ("q12", "数据库超时是多少？", ("doc-2",), ("无法确定",)),
]

PROMPTS = {
    "v3": "你是配置助手。回答问题，尽量给出依据。",
    "v4": (
        "你是配置助手。只依据下面的材料回答；材料里没有的信息，必须回答“无法确定”。"
        "答案要包含材料里的原始数字，不要推测。"
    ),
}


def build_messages(version: str, question: str, ids) -> list[dict]:
    blocks = "\n".join(f"[{i}] {MATERIALS[i]}" for i in ids)
    return [
        {"role": "system", "content": PROMPTS[version]},
        {"role": "user", "content": f"材料：\n{blocks}\n\n问题：{question}"},
    ]


def passed(answer: str, must) -> bool:
    norm = " ".join(answer.split())
    return all(m in norm for m in must)


def main() -> None:
    key, base, model = record.require_env()
    if "--dry" in sys.argv:
        print(f"dry ok：配置可读，模型 {model}，未发起请求")
        return
    print(f"模型 {model}（{base}）")

    results = {}
    tokens = {}
    for version in ("v3", "v4"):
        outs, tin, tout = {}, 0, 0
        for cid, q, ids, must in CASES:
            msgs = build_messages(version, q, ids)
            last = None
            for attempt in range(2):
                try:
                    r = record.chat(msgs, model, base, key, max_tokens=900)
                    last = r
                    break
                except SystemExit as e:
                    if attempt == 1:
                        raise
                    print(f"  重试 {cid}: {e}", flush=True)
                    time.sleep(2)
            u = last["usage"]
            tin += u.get("prompt_tokens", 0)
            tout += u.get("completion_tokens", 0)
            outs[cid] = {
                "answer": last["content"],
                "passed": passed(last["content"], must),
                "finish_reason": last.get("finish_reason"),
            }
            mark = "过" if outs[cid]["passed"] else "挂"
            print(f"  {version} {cid} {mark}", flush=True)
        results[version] = outs
        tokens[version] = (tin, tout)
        n = sum(1 for v in outs.values() if v["passed"])
        cut = [cid for cid, v in outs.items() if v.get("finish_reason") == "length"]
        print(f"{version}：{n}/{len(CASES)}，输入 {tin} / 输出 {tout}"
              + (f"，被截断 {cut}" if cut else ""))

    diffs = [int(results["v4"][cid]["passed"]) - int(results["v3"][cid]["passed"])
             for cid, *_ in CASES]
    lo, hi = bootstrap_ci(diffs, seed=0, rounds=2000)
    print(f"配对差 {sum(diffs)}，区间 [{fmt(lo)}, {fmt(hi)}]，判定 {verdict(diffs, lo, hi)}")

    payload = {
        **record.header(model, "v3/v4", "live/compare.py", {"temperature": 0.0, "seed": 42},
                        "真实模型对照；判据为关键词命中，通过与否由本地代码判定。"),
        "cases": [{"id": c, "question": q, "materials": list(ids), "must": list(ms)}
                  for c, q, ids, ms in CASES],
        "results": results,
        "tokens": {k: {"in": v[0], "out": v[1]} for k, v in tokens.items()},
        "diff": {"sum": sum(diffs), "ci": [lo, hi]},
    }
    out = record.FIXTURES / "recorded" / f"compare_{model.replace('.', '')}.json"
    record.write_fixture(out, payload, yes="--yes" in sys.argv)
    print(f"写入 {out}")


if __name__ == "__main__":
    main()

"""离线套件：python -m llm_context.check_samples

铁律：不联网、不需要 key、只读本地计算结果。成功时只打印一行 samples ok。
设置 LLM_API_KEY 也不会被用到——提示打到 stderr，不污染正文引用的输出。
"""

from __future__ import annotations

import contextlib
import importlib
import io
import os
import sys

DEMOS = [
    "llm_context.c01_window.demo",
    "llm_context.c02_prompt.demo",
    "llm_context.c03_supply.demo",
    "llm_context.c04_budget.demo",
    "llm_context.c05_loop.demo",
    "llm_context.c06_memory.demo",
    "llm_context.c07_quality.demo",
    "llm_context.c08_cache.demo",
    "llm_context.c09_injection.demo",
    "llm_context.c10_compare.demo",
    "llm_context.c11_prompt_opt.demo",
    "llm_context.c12_context_opt.demo",
    "llm_context.c13_eval_traps.demo",
    "llm_context.c14_case.demo",
]


def main() -> None:
    if os.environ.get("LLM_API_KEY"):
        print("已忽略 LLM_API_KEY：离线模式不调用模型", file=sys.stderr)

    for name in DEMOS:
        module = importlib.import_module(name)
        with contextlib.redirect_stdout(io.StringIO()):
            module.main()

    print("samples ok")


if __name__ == "__main__":
    main()

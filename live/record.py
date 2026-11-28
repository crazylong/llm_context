"""录制：唯一会联网的一层。需要 key，写 fixtures/recorded；golden 只读。

规矩（见 needs 7.3）：
- 只发 OpenAI 兼容请求，标准库 urllib，不引 SDK。
- 每个 fixture 带记录头：recorded_on / model / params / prompt_version / template / operator / note。
- 覆盖已有文件必须显式 --yes。
- 手改即失效：要改就重录。
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "fixtures"

BASE_DEFAULT = "https://dashscope.aliyuncs.com/compatible-mode/v1"
MODEL_DEFAULT = "glm-5.3"


def chat(messages, model, base, key, temperature=0.0, max_tokens=400, seed=42, timeout=90):
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if seed is not None:
        payload["seed"] = seed
    timeout = int(os.environ.get("LLM_TIMEOUT", timeout))
    req = urllib.request.Request(
        f"{base.rstrip('/')}/chat/completions",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = json.loads(r.read())
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:400]
        raise SystemExit(f"HTTP {e.code}: {detail}") from None
    choice = body["choices"][0]
    return {
        "content": choice["message"]["content"],
        "finish_reason": choice.get("finish_reason"),
        "usage": body.get("usage", {}),
        "model": body.get("model", model),
    }


def header(model, prompt_version, template, params, note):
    return {
        "recorded_on": dt.date.today().isoformat(),
        "model": model,
        "params": params,
        "prompt_version": prompt_version,
        "template": template,
        "operator": os.environ.get("USER", "unknown"),
        "note": note,
    }


def write_fixture(path: Path, payload: dict, yes: bool) -> None:
    if path.exists() and not yes:
        raise SystemExit(f"{path} 已存在；确认覆盖请加 --yes")
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    if "sk-" in text:
        raise SystemExit("拒绝写入：内容里出现了疑似密钥")
    path.write_text(text + "\n", encoding="utf-8")


def require_env():
    """配置优先级：环境变量 > llm_context/.env > 代码默认值。"""
    from .env import load, mask

    load()
    key = os.environ.get("LLM_API_KEY") or os.environ.get("DASHSCOPE_API_KEY")
    if not key or key.startswith("sk-your"):
        raise SystemExit("缺 LLM_API_KEY：填 llm_context/.env，或 export 一个")
    base = os.environ.get("LLM_BASE_URL", BASE_DEFAULT)
    model = os.environ.get("LLM_MODEL", MODEL_DEFAULT)
    print(f"配置：base={base} model={model} key={mask(key)}", file=sys.stderr)
    return key, base, model


if __name__ == "__main__":
    print("这是被 live/compare.py import 的模块；直接运行时只做一次连通性检查。", file=sys.stderr)
    k, b, m = require_env()
    print(json.dumps(chat([{"role": "user", "content": "只回两个字：收到"}], m, b, k), ensure_ascii=False))

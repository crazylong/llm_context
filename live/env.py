"""读取 llm_context/.env，不引 python-dotenv。

优先级：已有环境变量 > .env > 代码里的默认值。
这样 CI 里 export 的变量不会被本地文件覆盖，本地也不用手动 export。
"""

from __future__ import annotations

import os
from pathlib import Path

ENV_PATH = Path(__file__).resolve().parents[1] / ".env"


def parse(text: str) -> dict:
    out = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        key, val = key.strip(), val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in "'\"":
            val = val[1:-1]
        out[key] = val
    return out


def load(path: Path | None = None) -> dict:
    """把 .env 里的键塞进 os.environ（已存在的不覆盖），返回文件里的键值。"""
    p = path or ENV_PATH
    if not p.exists():
        return {}
    values = parse(p.read_text(encoding="utf-8"))
    for k, v in values.items():
        os.environ.setdefault(k, v)
    return values


def mask(secret: str) -> str:
    """打印用：只留前 6 位和后 4 位。"""
    if not secret:
        return "(空)"
    if len(secret) <= 12:
        return secret[:3] + "***"
    return f"{secret[:6]}…{secret[-4:]}"

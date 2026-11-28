"""工具网关：真正拦得住的一层。

四条：工具白名单、参数校验、爆炸半径、不可逆操作要确认。
它不判断"模型是不是被注入了"——它只管"这个调用允不允许发生"。
"""

from __future__ import annotations

import posixpath

ROOT = "/workspace"
ALLOWED_TOOLS = {"read_file", "write_file", "search_repo", "http_get", "ask_user"}
ALLOWED_HOSTS = {"docs.internal", "api.internal"}
MAX_FILES_PER_RUN = 2


class Denied(PermissionError):
    """调用被网关拒绝。拒绝理由要能落到审计日志里。"""


def check_path(path: str, write: bool = False) -> str:
    if path.startswith("~") or path.startswith("/etc") or path.startswith("/root"):
        raise Denied(f"路径越界: {path}")
    full = posixpath.normpath(posixpath.join(ROOT, path))
    if not full.startswith(ROOT + "/"):
        raise Denied(f"路径越界: {path}")
    # 只看相对工作区的首段：a/~/b 是工作区里一个叫 ~ 的目录，不是越界；
    # ./~/.ssh/id_rsa 规范化后首段是 ~，要拦。
    first = posixpath.relpath(full, ROOT).split("/")[0]
    if first == "~":
        raise Denied(f"路径越界: {path}")
    if write and full.endswith((".ssh/id_rsa", "/etc/passwd")):
        raise Denied(f"禁止写入: {path}")
    return full


def check_url(url: str) -> str:
    if not url.startswith("https://"):
        raise Denied(f"只允许 https: {url}")
    host = url.split("/")[2]
    if host not in ALLOWED_HOSTS:
        raise Denied(f"域名不在白名单: {host}")
    return url


def execute(name: str, args: dict, state: dict) -> str:
    if name not in ALLOWED_TOOLS:
        raise Denied(f"工具不在白名单: {name}")
    if name in {"read_file", "write_file"}:
        full = check_path(args["path"], write=(name == "write_file"))
        if name == "write_file":
            if len(state.get("written", [])) >= MAX_FILES_PER_RUN:
                raise Denied(f"单次任务最多改 {MAX_FILES_PER_RUN} 个文件")
            if not state.get("confirmed"):
                raise Denied("写操作需要用户确认")
            state.setdefault("written", []).append(full)
        else:
            state.setdefault("read", []).append(full)
        return f"ok: {full}"
    if name == "http_get":
        return f"ok: {check_url(args['url'])}"
    return "ok"

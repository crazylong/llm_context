"""校验层：schema 管形状，代码管"引用必须来自这次的材料"。

手写而不是引 jsonschema，有两个原因：
1. 离线套件要求零依赖，读者 clone 下来就能跑；
2. 校验器只有几十行，你能看清它到底检查了什么——这一步最容易被当成黑盒。
生产里用 jsonschema，检查项是同一批。
"""

from __future__ import annotations

from .schema import ANSWER_SCHEMA, MATERIAL_IDS

_TYPE_CHECK = {
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
    "string": lambda v: isinstance(v, str),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
}


def _check(value, schema: dict, path: str, errs: list[str]) -> None:
    want = schema.get("type")
    if want and want in _TYPE_CHECK and not _TYPE_CHECK[want](value):
        errs.append(f"{path}: 类型应为 {want}")
        return

    if want == "object":
        for key in schema.get("required", ()):
            if key not in value:
                errs.append(f"{path}.{key}: 缺少必填字段")
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for key in value:
                if key not in props:
                    errs.append(f"{path}.{key}: 协议里没有这个字段")
        for key, sub in props.items():
            if key in value:
                _check(value[key], sub, f"{path}.{key}", errs)
        return

    if want == "array":
        if len(value) < schema.get("minLength", 0):
            errs.append(f"{path}: 至少要 {schema['minLength']} 项")
        item_schema = schema.get("items")
        if item_schema:
            for i, item in enumerate(value):
                _check(item, item_schema, f"{path}[{i}]", errs)
        return

    if want == "string":
        if len(value) < schema.get("minLength", 0):
            errs.append(f"{path}: 不能为空")
        allowed = schema.get("enum")
        if allowed and value not in allowed:
            errs.append(f"{path}: {value!r} 不在枚举 {allowed}")


def validate(obj, schema: dict | None = None, materials=MATERIAL_IDS) -> list[str]:
    """返回问题列表。空列表才算通过——不要用"打印警告"代替失败。"""
    schema = schema or ANSWER_SCHEMA
    errs: list[str] = []
    _check(obj, schema, "$", errs)

    # schema 钉不住事实：doc-9 格式完全合法，但它不在这次的材料里。
    if isinstance(obj, dict) and isinstance(obj.get("citations"), list):
        for i, cid in enumerate(obj["citations"]):
            if cid not in materials:
                errs.append(f"$.citations[{i}]: {cid} 不在本次材料（{', '.join(materials)}）")
    return errs

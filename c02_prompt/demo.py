"""02 篇演示：python -m llm_context.c02_prompt.demo

四份假输出过同一个校验器，两个模板比 must 条数，最后回滚一次版本。
所有结论都写成断言，`demo ok` 只在不抛异常时打印。
"""

from __future__ import annotations

from .schema import FAKE_OUTPUTS
from .template import Registry, rule_counts
from .validate import validate

EXPECTED_MUST = {"v3": 2, "v4": 6}
EXPECTED_SHOULD = {"v3": 3, "v4": 0}


def main() -> None:
    for version in ("v3", "v4"):
        must, should = rule_counts(version)
        print(f"模板 {version}：规则 {must + should} 条，must {must} / should {should}")
        assert (must, should) == (EXPECTED_MUST[version], EXPECTED_SHOULD[version])

    reg = Registry(current="v3")
    reg.use("v4")
    back = reg.rollback()
    print(f"回滚：v4 → {back}")
    assert back == "v3" and reg.current == "v3"

    # 下面四份输出是同一个模板产出的四种结局：合法、缺字段、引用编造、拒答形状。
    for name, obj in FAKE_OUTPUTS.items():
        errs = validate(obj)
        detail = "；".join(errs) if errs else "无"
        print(f"校验 {name}：{len(errs)} 个问题 → {detail}")

    assert validate(FAKE_OUTPUTS["合法"]) == [], "合法输出不应报错"

    # 缺字段只报一条：schema 里的 required 管形状，不管引用真假。
    missing = validate(FAKE_OUTPUTS["缺字段"])
    assert missing == ["$.citations: 缺少必填字段"], missing

    # 编造引用：doc-9 结构完全合法，schema 放行，靠引用集合检查拦下。
    # 注意只报 doc-9 一条——doc-1 是真的，不该被连带判错。
    fake = validate(FAKE_OUTPUTS["编造引用"])
    assert fake == ["$.citations[1]: doc-9 不在本次材料（doc-1, doc-2）"], fake
    assert not any("answer" in e for e in fake), "答案字段本身没违规，不该报"

    # 拒答形状同时踩中 answer 与 citations 两条约束。
    # 只锁条数和子串，不锁列表顺序：顺序来自 properties 的插入序，重排字段不是校验器错了。
    refuse = validate(FAKE_OUTPUTS["拒答形状"])
    assert len(refuse) == 2, refuse
    assert any("$.answer" in e and "不能为空" in e for e in refuse), refuse
    assert any("$.citations" in e and "至少要 1 项" in e for e in refuse), refuse

    print("demo ok")


if __name__ == "__main__":
    main()

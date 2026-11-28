"""三件套：用例、变体、报告。

接口只增不改——11、12、13 都依赖它们。字段命名克制一点，比事后加版本容易。
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Case:
    id: str
    question: str
    material_ids: tuple      # 这条用例允许引用的材料
    must: tuple = ()         # 必须命中的关键词，判据的一部分


@dataclass(frozen=True)
class Variant:
    name: str
    prompt_version: str
    note: str = ""


@dataclass
class Report:
    variant: str
    passed: int
    total: int
    tokens: int
    per_case: dict = field(default_factory=dict)   # case_id → bool
    # 以下字段只追加，全部带默认值；11 篇用位置参数构造 Report，不会绑错。
    regressions: int = 0                     # 比基线变差的条数
    holdout_regressions: list | None = None  # None = 没做留出集；[] = 做了且没有回退
    prefix_reusable: bool | None = None      # 前缀能否复用，None = 没测
    full_cost: dict = field(default_factory=dict)  # 输入/缓存/输出等分项，键由报告方定

    @property
    def rate(self) -> float:
        return self.passed / self.total


def build_cases() -> list[Case]:
    """12 条：6 条能从材料里直接找到答案，3 条要跨两条材料，3 条材料里没有。"""
    cases = []
    for i in range(1, 7):
        cases.append(Case(f"c{i}", f"问题 {i}（直接）", ("doc-2",), ("30",)))
    for i in range(7, 10):
        cases.append(Case(f"c{i}", f"问题 {i}（跨材料）", ("doc-2", "doc-6"), ("30", "2")))
    for i in range(10, 13):
        cases.append(Case(f"c{i}", f"问题 {i}（材料没有）", ("doc-2",), ("无法确定",)))
    return cases

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class ModuleInfo(BaseModel):
    path: str
    classes: list[str] = Field(default_factory=list)
    functions: list[str] = Field(default_factory=list)
    summary: str = ""


class RepoSummary(BaseModel):
    repo_name: str
    base_commit: str
    modules: list[ModuleInfo]
    existing_tests: list[str]
    test_files: list[str]


class FeaturePlan(BaseModel):
    task_id: str
    title: str
    variation_axis: str
    target_modules: list[str]
    summary: str
    requirements: list[str]
    edge_cases: list[str]
    expected_public_api: str

    @field_validator("expected_public_api", mode="before")
    @classmethod
    def _coerce_api(cls, v: object) -> str:
        if isinstance(v, list):
            return "; ".join(str(x) for x in v)
        return str(v)


class SynthesizedTask(BaseModel):
    plan: FeaturePlan
    instruction_md: str
    patch: str
    test_filename: str
    test_code: str
    fail_to_pass: list[str]
    pass_to_pass: list[str]
    repair_attempts: int = 0
    local_nop_ok: bool = False
    local_oracle_ok: bool = False


class MutationResult(BaseModel):
    task_id: str
    total_mutants: int
    killed_mutants: int
    survived_mutants: int
    kill_rate: float
    details: list[dict[str, str]] = Field(default_factory=list)


class ValidationResult(BaseModel):
    task_id: str
    lint_passed: bool
    nop_reward: float | None = None
    oracle_reward: float | None = None
    mutation: MutationResult | None = None
    notes: list[str] = Field(default_factory=list)

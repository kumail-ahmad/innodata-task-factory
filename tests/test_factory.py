from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from factory.config import FactoryConfig
from factory.models import FeaturePlan, SynthesizedTask
from factory.packager import package_harbor_task
from factory.validator import run_harbor_lint


def test_harbor_packaging_and_lint(tmp_path: Path) -> None:
    cfg = FactoryConfig(output_dir=tmp_path)
    plan = FeaturePlan(
        task_id="sample_smoke_task",
        title="Sample Smoke Task",
        variation_axis="parameter_rules",
        target_modules=["src/click/core.py"],
        summary="Smoke test for Harbor 0.25 packaging.",
        requirements=["Req 1"],
        edge_cases=["Edge 1"],
        expected_public_api="Option(..., mutually_exclusive=...)",
    )
    task = SynthesizedTask(
        plan=plan,
        instruction_md="# Sample Smoke Task\n\nImplement the feature.\n",
        patch="diff --git a/src/click/core.py b/src/click/core.py\n--- a/src/click/core.py\n+++ b/src/click/core.py\n",
        test_filename="test_feature_sample_smoke_task.py",
        test_code="def test_placeholder():\n    assert False\n",
        fail_to_pass=["tests/test_feature_sample_smoke_task.py::test_placeholder"],
        pass_to_pass=["tests/test_basic.py::test_basic"],
    )
    task_dir = package_harbor_task(task, cfg, "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1")

    assert (task_dir / "instruction.md").exists()
    assert (task_dir / "task.toml").exists()
    assert (task_dir / "environment" / "Dockerfile").exists()
    assert (task_dir / "solution" / "solution.patch").exists()
    assert (task_dir / "solution" / "solve.sh").exists()
    assert (task_dir / "tests" / "fail_to_pass.json").exists()
    assert (task_dir / "tests" / "pass_to_pass.json").exists()
    assert (task_dir / "tests" / "test.sh").exists()

    f2p = json.loads((task_dir / "tests" / "fail_to_pass.json").read_text(encoding="utf-8"))
    assert len(f2p) == 1

    lint_ok, lint_out = run_harbor_lint(task_dir)
    assert lint_ok, f"harbor lint failed:\n{lint_out}"

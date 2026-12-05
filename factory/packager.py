from __future__ import annotations

import json
from pathlib import Path

from factory.config import FactoryConfig
from factory.models import SynthesizedTask

DOCKERFILE_TEMPLATE = """FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends git less && rm -rf /var/lib/apt/lists/*

WORKDIR /app
RUN git clone {repo_url} /app && git checkout {base_commit}
RUN pip install --no-cache-dir -e . pytest==9.2.0
"""

TASK_TOML_TEMPLATE = """schema_version = "1.4"

[metadata]
task_id = "{task_id}"
title = "{title}"
repo = "{repo_name}"
base_commit = "{base_commit}"
license = "{license}"
variation_axis = "{variation_axis}"

[verifier]
timeout_sec = 900.0

[agent]
timeout_sec = 900.0

[environment]
build_timeout_sec = 600.0
"""

SOLVE_SH_TEMPLATE = """#!/bin/bash
set -euo pipefail
cd /app
git apply /solution/solution.patch
"""

TEST_SH_TEMPLATE = """#!/bin/bash
set -u
mkdir -p /logs/verifier
cp /tests/{test_filename} /app/tests/{test_filename}
python /tests/score_reward.py /app /tests/fail_to_pass.json /tests/pass_to_pass.json /logs/verifier/reward.txt
"""

SCORE_REWARD_PY = """import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def run_suite(app_dir: Path, junit_path: Path, targets: list[str] | None = None) -> dict[str, str]:
    cmd = [sys.executable, "-m", "pytest", f"--junitxml={junit_path}", "-q"]
    if targets:
        cmd.extend(targets)
    subprocess.run(cmd, cwd=app_dir, capture_output=True, text=True)
    results: dict[str, str] = {}
    if not junit_path.exists():
        return results
    tree = ET.parse(junit_path)
    for tc in tree.iter("testcase"):
        classname = tc.attrib.get("classname", "")
        name = tc.attrib.get("name", "")
        failed = tc.find("failure") is not None or tc.find("error") is not None
        skipped = tc.find("skipped") is not None
        status = "skip" if skipped else ("fail" if failed else "pass")
        results[f"{classname}::{name}"] = status
        results[name] = status
    return results


def main() -> None:
    app_dir = Path(sys.argv[1])
    f2p_nodes: list[str] = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
    p2p_nodes: list[str] = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
    reward_file = Path(sys.argv[4])

    # Run all tests in a single pytest invocation for speed and accuracy
    all_results = run_suite(app_dir, Path("/logs/verifier/junit.xml"))

    def passed(node_id: str, allow_missing: bool = False) -> bool:
        test_name = node_id.split("::")[-1]
        if test_name not in all_results:
            return allow_missing
        st = all_results[test_name]
        return st == "pass" or (allow_missing and st == "skip")

    p2p_ok = all(passed(n, allow_missing=True) for n in p2p_nodes) if p2p_nodes else True
    if not p2p_ok:
        reward = 0.0
    elif not f2p_nodes:
        reward = 0.0
    else:
        f2p_passed = sum(1 for n in f2p_nodes if passed(n))
        reward = 1.0 if f2p_passed == len(f2p_nodes) else round(f2p_passed / len(f2p_nodes), 4)

    reward_file.write_text(f"{reward}\\n", encoding="utf-8")


if __name__ == "__main__":
    main()
"""


def _write_lf(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def package_harbor_task(
    task: SynthesizedTask,
    cfg: FactoryConfig,
    base_commit: str,
) -> Path:
    """Write a complete Harbor 0.25.x task package directory."""
    task_dir = cfg.output_dir / task.plan.task_id
    task_dir.mkdir(parents=True, exist_ok=True)

    _write_lf(task_dir / "instruction.md", task.instruction_md.rstrip() + "\n")
    _write_lf(
        task_dir / "task.toml",
        TASK_TOML_TEMPLATE.format(
            task_id=task.plan.task_id,
            title=task.plan.title.replace('"', '\\"'),
            repo_name=cfg.repo_name,
            base_commit=base_commit,
            license=cfg.repo_license,
            variation_axis=task.plan.variation_axis,
        ),
    )
    _write_lf(
        task_dir / "environment" / "Dockerfile",
        DOCKERFILE_TEMPLATE.format(repo_url=cfg.repo_url, base_commit=base_commit),
    )
    _write_lf(task_dir / "solution" / "solution.patch", task.patch)
    _write_lf(task_dir / "solution" / "solve.sh", SOLVE_SH_TEMPLATE)

    _write_lf(task_dir / "tests" / task.test_filename, task.test_code)
    _write_lf(
        task_dir / "tests" / "fail_to_pass.json",
        json.dumps(task.fail_to_pass, indent=2) + "\n",
    )
    _write_lf(
        task_dir / "tests" / "pass_to_pass.json",
        json.dumps(task.pass_to_pass, indent=2) + "\n",
    )
    _write_lf(task_dir / "tests" / "score_reward.py", SCORE_REWARD_PY)
    _write_lf(
        task_dir / "tests" / "test.sh",
        TEST_SH_TEMPLATE.format(test_filename=task.test_filename),
    )

    return task_dir

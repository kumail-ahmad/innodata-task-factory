from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

from factory.models import ValidationResult


def _harbor_exe() -> str:
    venv_harbor = Path(sys.executable).parent / ("harbor.exe" if sys.platform == "win32" else "harbor")
    if venv_harbor.exists():
        return str(venv_harbor)
    found = shutil.which("harbor")
    if found:
        return found
    raise FileNotFoundError("harbor CLI not found in venv or PATH")


def run_harbor_lint(task_dir: Path) -> tuple[bool, str]:
    proc = subprocess.run(
        [_harbor_exe(), "lint", "--ignore", "shared-verifier", str(task_dir)],
        capture_output=True,
        text=True,
    )
    return proc.returncode == 0, (proc.stdout + "\n" + proc.stderr).strip()


def _extract_reward_from_out(out_dir: Path) -> float | None:
    reward_files = sorted(
        out_dir.rglob("reward.txt"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    for reward_file in reward_files:
        text = reward_file.read_text(encoding="utf-8").strip()
        try:
            return float(text)
        except ValueError:
            pass
    result_files = sorted(
        out_dir.rglob("result.json"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    for result_file in result_files:
        try:
            data = json.loads(result_file.read_text(encoding="utf-8"))
            if isinstance(data, dict) and "reward" in data and data["reward"] is not None:
                return float(data["reward"])
        except Exception:
            pass
    return None


def run_harbor_check(task_dir: Path, agent: str, out_dir: Path) -> tuple[float | None, str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        _harbor_exe(),
        "run",
        "-p",
        str(task_dir),
        "-a",
        agent,
        "-k",
        "1",
        "-o",
        str(out_dir),
        "--no-delete",
        "-y",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    reward = _extract_reward_from_out(out_dir)
    return reward, (proc.stdout + "\n" + proc.stderr).strip()


def validate_task_with_harbor(
    task_dir: Path,
    reports_dir: Path,
    run_docker: bool = True,
) -> ValidationResult:
    task_id = task_dir.name
    lint_ok, lint_out = run_harbor_lint(task_dir)
    notes = []
    if not lint_ok:
        notes.append(f"harbor lint failed:\n{lint_out}")

    nop_reward = None
    oracle_reward = None
    if run_docker:
        nop_out_dir = reports_dir / "harbor_runs" / task_id / "nop"
        oracle_out_dir = reports_dir / "harbor_runs" / task_id / "oracle"
        nop_reward, nop_log = run_harbor_check(task_dir, "nop", nop_out_dir)
        oracle_reward, oracle_log = run_harbor_check(task_dir, "oracle", oracle_out_dir)
        if nop_reward != 0.0:
            notes.append(f"Unexpected nop reward={nop_reward}\n{nop_log[-1000:]}")
        if oracle_reward != 1.0:
            notes.append(f"Unexpected oracle reward={oracle_reward}\n{oracle_log[-1000:]}")

    return ValidationResult(
        task_id=task_id,
        lint_passed=lint_ok,
        nop_reward=nop_reward,
        oracle_reward=oracle_reward,
        notes=notes,
    )

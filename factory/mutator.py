from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

from factory.analyzer import ensure_clean_commit
from factory.models import MutationResult

MUTATION_RULES: list[tuple[str, str, str]] = [
    ("eq_to_neq", r" == ", " != "),
    ("neq_to_eq", r" != ", " == "),
    ("true_to_false", r"\bTrue\b", "False"),
    ("false_to_true", r"\bFalse\b", "True"),
    ("is_none_to_is_not", r"\bis None\b", "is not None"),
    ("is_not_none_to_is", r"\bis not None\b", "is None"),
    ("negate_if", r"^(\s*if )(.+):$", r"\1not (\2):"),
]


def run_mutation_testing(
    task_dir: Path,
    repo_path: Path,
    base_commit: str,
    max_mutants: int = 12,
) -> MutationResult:
    """Apply solution.patch, mutate added lines one by one, and verify fail_to_pass tests catch them."""
    task_id = task_dir.name
    patch_path = task_dir / "solution" / "solution.patch"
    test_files = list((task_dir / "tests").glob("test_feature_*.py"))
    if not patch_path.exists() or not test_files:
        return MutationResult(
            task_id=task_id, total_mutants=0, killed_mutants=0, survived_mutants=0, kill_rate=0.0
        )

    test_file = test_files[0]
    ensure_clean_commit(repo_path, base_commit)

    # Apply solution patch and copy feature test
    subprocess.run(
        ["git", "apply", "--ignore-whitespace", str(patch_path.resolve())],
        cwd=repo_path,
        check=True,
        capture_output=True,
        text=True,
    )
    target_test = repo_path / "tests" / test_file.name
    target_test.write_text(test_file.read_text(encoding="utf-8"), encoding="utf-8")

    # Find modified files from git diff --name-only
    changed = subprocess.run(
        ["git", "diff", "--name-only", "--", "src/"],
        cwd=repo_path,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()

    # Identify added/changed lines from git diff
    diff_text = patch_path.read_text(encoding="utf-8")
    added_snippets = {
        line[1:].strip()
        for line in diff_text.splitlines()
        if line.startswith("+") and not line.startswith("+++") and len(line[1:].strip()) > 6
    }

    mutants_tested = 0
    killed = 0
    details: list[dict[str, str]] = []

    for rel in changed:
        abs_file = repo_path / rel
        if not abs_file.exists() or abs_file.suffix != ".py":
            continue
        original = abs_file.read_text(encoding="utf-8")
        lines = original.splitlines()

        for idx, line in enumerate(lines):
            if mutants_tested >= max_mutants:
                break
            if line.strip() not in added_snippets or line.strip().startswith("#"):
                continue

            for rule_name, pattern, repl in MUTATION_RULES:
                if mutants_tested >= max_mutants:
                    break
                mutated_line, count = re.subn(pattern, repl, line, count=1)
                if count == 0 or mutated_line == line:
                    continue

                mutants_tested += 1
                new_lines = lines.copy()
                new_lines[idx] = mutated_line
                abs_file.write_text("\n".join(new_lines) + "\n", encoding="utf-8")

                proc = subprocess.run(
                    [sys.executable, "-m", "pytest", "-q", f"tests/{test_file.name}"],
                    cwd=repo_path,
                    capture_output=True,
                    text=True,
                )
                is_killed = proc.returncode != 0
                if is_killed:
                    killed += 1
                details.append(
                    {
                        "file": rel,
                        "line": str(idx + 1),
                        "rule": rule_name,
                        "status": "KILLED" if is_killed else "SURVIVED",
                    }
                )
                # Restore file
                abs_file.write_text(original, encoding="utf-8")

    ensure_clean_commit(repo_path, base_commit)
    survived = mutants_tested - killed
    kill_rate = round(killed / mutants_tested, 4) if mutants_tested else 0.0
    return MutationResult(
        task_id=task_id,
        total_mutants=mutants_tested,
        killed_mutants=killed,
        survived_mutants=survived,
        kill_rate=kill_rate,
        details=details,
    )

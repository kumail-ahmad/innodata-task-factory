from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path

from factory.models import ModuleInfo, RepoSummary


def run_git(repo_path: Path, *args: str) -> str:
    """Run a git command in repo_path and return stdout."""
    proc = subprocess.run(
        ["git", *args],
        cwd=repo_path,
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout.strip()


def ensure_clean_commit(repo_path: Path, base_commit: str) -> str:
    """Reset repo_path to a clean state at base_commit and return full 40-char SHA."""
    run_git(repo_path, "reset", "--hard", "HEAD")
    run_git(repo_path, "clean", "-fd")
    run_git(repo_path, "checkout", base_commit)
    return run_git(repo_path, "rev-parse", "HEAD")


def _extract_module_info(py_file: Path, repo_root: Path) -> ModuleInfo:
    source = py_file.read_text(encoding="utf-8")
    tree = ast.parse(source)
    classes: list[str] = []
    functions: list[str] = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and not node.name.startswith("_"):
            classes.append(node.name)
        elif isinstance(node, ast.FunctionDef) and not node.name.startswith("_"):
            functions.append(node.name)
    doc = ast.get_docstring(tree) or ""
    first_line = doc.splitlines()[0].strip() if doc else ""
    rel = py_file.relative_to(repo_root).as_posix()
    return ModuleInfo(path=rel, classes=classes, functions=functions, summary=first_line)


def collect_pytest_nodes(repo_path: Path) -> list[str]:
    """Collect existing pytest node IDs in the repository."""
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q"],
        cwd=repo_path,
        capture_output=True,
        text=True,
    )
    nodes: list[str] = []
    for line in proc.stdout.splitlines():
        line = line.strip()
        if "::" in line and not line.startswith("<") and not line.startswith("="):
            nodes.append(line)
    return nodes


def analyze_repository(repo_path: Path, repo_name: str, base_commit: str) -> RepoSummary:
    """Inspect source modules and collect baseline pytest test nodes."""
    sha = ensure_clean_commit(repo_path, base_commit)
    src_dir = repo_path / "src" / "click"
    modules = [
        _extract_module_info(p, repo_path)
        for p in sorted(src_dir.glob("*.py"))
        if p.name != "__init__.py"
    ]
    tests_dir = repo_path / "tests"
    test_files = sorted(
        p.relative_to(repo_path).as_posix()
        for p in tests_dir.rglob("test_*.py")
    )
    existing_tests = collect_pytest_nodes(repo_path)
    return RepoSummary(
        repo_name=repo_name,
        base_commit=sha,
        modules=modules,
        existing_tests=existing_tests,
        test_files=test_files,
    )

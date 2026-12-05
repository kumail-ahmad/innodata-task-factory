from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from pathlib import Path

import litellm

from factory.analyzer import ensure_clean_commit, run_git
from factory.models import FeaturePlan, RepoSummary, SynthesizedTask

litellm.drop_params = True


def _completion_with_retry(model: str, messages: list[dict[str, str]], temperature: float):
    for attempt in range(4):
        try:
            return litellm.completion(model=model, messages=messages, temperature=temperature)
        except litellm.RateLimitError:
            if attempt == 3:
                raise
            time.sleep(42)


def _extract_json(text: str) -> dict:
    match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.DOTALL)
    raw = match.group(1) if match else text.strip()
    return json.loads(raw)


def _run_pytest(repo_path: Path, targets: list[str] | None = None) -> tuple[bool, str]:
    cmd = [sys.executable, "-m", "pytest", "-q"]
    if targets:
        cmd.extend(targets)
    proc = subprocess.run(cmd, cwd=repo_path, capture_output=True, text=True)
    output = (proc.stdout + "\n" + proc.stderr).strip()
    return proc.returncode == 0, output


def _collect_file_nodes(repo_path: Path, test_rel_path: str) -> list[str]:
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", test_rel_path],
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


def _apply_edits(repo_path: Path, edits: list[dict[str, str]]) -> str | None:
    """Apply search-and-replace edits to files. Return error message or None on success."""
    for i, edit in enumerate(edits):
        rel = edit.get("file", "")
        search = edit.get("search", "")
        replace = edit.get("replace", "")
        target = repo_path / rel
        if not target.exists():
            return f"Edit {i}: file '{rel}' does not exist."
        content = target.read_text(encoding="utf-8")
        if search not in content:
            return f"Edit {i}: search block not found verbatim in '{rel}':\n{search[:300]}"
        target.write_text(content.replace(search, replace, 1), encoding="utf-8")
    return None


def synthesize_task_llm(
    plan: FeaturePlan,
    summary: RepoSummary,
    repo_path: Path,
    model: str,
    max_repair_attempts: int = 3,
    temperature: float = 0.2,
) -> SynthesizedTask:
    """Synthesize instruction.md, reference implementation, and tests with local pytest self-repair."""
    ensure_clean_commit(repo_path, summary.base_commit)

    target_contents = {}
    modules_to_read = list(dict.fromkeys([*plan.target_modules, "src/click/__init__.py"]))
    for rel in modules_to_read:
        p = repo_path / rel
        if p.exists():
            lines = p.read_text(encoding="utf-8").splitlines()
            # Include line numbers so the model can see exact context cleanly
            numbered = "\n".join(f"{idx+1}: {line}" for idx, line in enumerate(lines))
            target_contents[rel] = numbered

    files_context = "\n\n".join(
        f"=== {rel} ===\n{code}" for rel, code in target_contents.items()
    )

    test_filename = f"test_feature_{plan.task_id}.py"
    test_rel_path = f"tests/{test_filename}"

    base_prompt = f"""You are building a Harbor coding benchmark task for `{summary.repo_name}` (commit `{summary.base_commit}`).

Feature Plan:
{plan.model_dump_json(indent=2)}

Relevant Source Files (line numbers shown as `N: ` for reference only — do NOT include line numbers in your search/replace blocks):
{files_context}

Produce ONLY valid JSON with these exact keys:
1. "instruction_md": Complete markdown specification for the AI coding agent being evaluated.
   - Describe the exact public API, parameters, types, error types/messages, and edge cases.
   - Do NOT mention internal file paths or give away the solution code.
2. "edits": List of search-and-replace objects to implement the feature cleanly:
   `[{{"file": "src/click/...", "search": "<exact existing snippet>", "replace": "<updated snippet>"}}]`
   - Keep each `search` block concise (5-25 lines) and verbatim from the file (WITHOUT line-number prefixes).
   - If you need to export a new symbol in `src/click/__init__.py`, include an edit for `src/click/__init__.py`.
3. "test_code": Complete pytest file content for `{test_rel_path}` with 4-6 thorough tests covering core behavior and all edge cases.
   - Must FAIL on the unmodified base commit.
   - Must PASS once `edits` are applied.
   - Must NOT require network access or external credentials.
"""

    messages = [{"role": "user", "content": base_prompt}]
    repair_attempts = 0
    last_error = ""

    for _attempt in range(max_repair_attempts + 1):
        resp = _completion_with_retry(model=model, messages=messages, temperature=temperature)
        raw_reply = resp.choices[0].message.content or ""
        try:
            payload = _extract_json(raw_reply)
            instruction_md = payload["instruction_md"]
            edits: list[dict[str, str]] = payload["edits"]
            test_code: str = payload["test_code"]
        except Exception as exc:
            last_error = f"JSON parse error: {exc}"
            repair_attempts += 1
            messages.append({"role": "assistant", "content": raw_reply[-1500:]})
            messages.append({
                "role": "user",
                "content": f"Your output could not be parsed as valid JSON ({exc}). Return ONLY valid JSON with keys instruction_md, edits, test_code.",
            })
            continue

        # 1. Verify NOP locally (base commit + new tests must FAIL)
        ensure_clean_commit(repo_path, summary.base_commit)
        test_abs = repo_path / test_rel_path
        test_abs.write_text(test_code, encoding="utf-8")

        nop_passed, nop_out = _run_pytest(repo_path, [test_rel_path])
        if nop_passed:
            last_error = "Feature tests passed on unmodified base commit (expected failure)."
            repair_attempts += 1
            messages.append({"role": "assistant", "content": raw_reply})
            messages.append({
                "role": "user",
                "content": f"ERROR: Your feature tests PASSED on the unmodified base commit. They must FAIL before the feature is implemented. Output:\n{nop_out[-1500:]}",
            })
            continue

        # 2. Apply edits and verify ORACLE locally (feature tests + regression tests must PASS)
        edit_err = _apply_edits(repo_path, edits)
        if edit_err:
            last_error = edit_err
            repair_attempts += 1
            messages.append({"role": "assistant", "content": raw_reply})
            messages.append({
                "role": "user",
                "content": f"ERROR applying edits: {edit_err}\nFix the search block to match the file verbatim and return valid JSON.",
            })
            continue

        feat_passed, feat_out = _run_pytest(repo_path, [test_rel_path])
        if not feat_passed:
            last_error = f"Feature tests failed with solution applied:\n{feat_out[-1500:]}"
            repair_attempts += 1
            messages.append({"role": "assistant", "content": raw_reply})
            messages.append({
                "role": "user",
                "content": f"ERROR: Feature tests failed after applying edits. Fix the implementation or tests and return valid JSON.\n{feat_out[-2000:]}",
            })
            continue

        reg_passed, reg_out = _run_pytest(repo_path)
        if not reg_passed:
            last_error = f"Regression tests failed:\n{reg_out[-1500:]}"
            repair_attempts += 1
            messages.append({"role": "assistant", "content": raw_reply})
            messages.append({
                "role": "user",
                "content": f"ERROR: Existing regression tests failed after applying edits. Fix backwards compatibility and return valid JSON.\n{reg_out[-2000:]}",
            })
            continue

        # 3. Capture clean git diff for src/ only (preserve trailing context whitespace/newlines!)
        patch_proc = subprocess.run(
            ["git", "diff", "--", "src/"],
            cwd=repo_path,
            capture_output=True,
            text=True,
            check=True,
        )
        patch = patch_proc.stdout
        if not patch.strip():
            last_error = "Generated patch was empty."
            repair_attempts += 1
            continue

        fail_to_pass = _collect_file_nodes(repo_path, test_rel_path)
        ensure_clean_commit(repo_path, summary.base_commit)

        return SynthesizedTask(
            plan=plan,
            instruction_md=instruction_md,
            patch=patch,
            test_filename=test_filename,
            test_code=test_code,
            fail_to_pass=fail_to_pass,
            pass_to_pass=summary.existing_tests,
            repair_attempts=repair_attempts,
            local_nop_ok=True,
            local_oracle_ok=True,
        )

    ensure_clean_commit(repo_path, summary.base_commit)
    raise RuntimeError(f"Failed to synthesize {plan.task_id} after {max_repair_attempts} repairs: {last_error}")

from __future__ import annotations

import json
import re

import litellm

litellm.drop_params = True

from factory.models import FeaturePlan, RepoSummary

VARIATION_AXES = [
    {
        "axis": "parameter_rules",
        "label": "Parameter & Option Interaction Rules",
        "target_modules": ["src/click/core.py", "src/click/decorators.py", "src/click/exceptions.py"],
        "guidance": "New declarative constraint or interaction rule between CLI options/arguments (e.g., mutually exclusive groups, conditional requirements, or deprecation/alias warnings).",
    },
    {
        "axis": "type_parsing",
        "label": "ParamType Parsing & Coercion",
        "target_modules": ["src/click/types.py", "src/click/exceptions.py"],
        "guidance": "New ParamType or enhanced parsing/validation behavior for structured CLI values (e.g., key-value pairs, duration/size parsing, or strict range/pattern coercion).",
    },
    {
        "axis": "context_lifecycle",
        "label": "Context & Command Lifecycle",
        "target_modules": ["src/click/core.py", "src/click/globals.py"],
        "guidance": "New Context propagation, command invocation hook, or Group subcommand resolution/fallback behavior.",
    },
    {
        "axis": "formatting_ux",
        "label": "Help & Error Formatting UX",
        "target_modules": ["src/click/formatting.py", "src/click/core.py", "src/click/exceptions.py"],
        "guidance": "New help-text organization, usage error hint/suggestion mechanism, or structured help/metadata rendering behavior.",
    },
    {
        "axis": "testing_completion",
        "label": "CliRunner & Shell Completion",
        "target_modules": ["src/click/testing.py", "src/click/shell_completion.py"],
        "guidance": "New testing utility capability in CliRunner (e.g., structured result/timing/env capture) or shell completion filtering/metadata behavior.",
    },
]


def _extract_json(text: str) -> dict:
    match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    raw = match.group(1) if match else text.strip()
    return json.loads(raw)


def plan_features_llm(
    summary: RepoSummary,
    model: str,
    num_tasks: int = 5,
    temperature: float = 0.4,
) -> list[FeaturePlan]:
    """Use an LLM to plan substantively different feature tasks across 5 variation axes."""
    modules_text = "\n".join(
        f"- {m.path}: classes={m.classes}, functions={m.functions}"
        for m in summary.modules
    )
    axes = VARIATION_AXES[:num_tasks]
    axes_text = "\n".join(
        f"{i+1}. axis={a['axis']} ({a['label']}): modules={a['target_modules']} | {a['guidance']}"
        for i, a in enumerate(axes)
    )

    prompt = f"""You are a senior maintainer of `{summary.repo_name}` (base commit {summary.base_commit[:12]}).
Design {num_tasks} realistic, substantively different NEW FEATURE tasks (not bug fixes) for this repository.
Each task MUST map to its assigned variation axis and MUST NOT already exist in `{summary.repo_name}`.

Repository modules:
{modules_text}

Assigned Variation Axes:
{axes_text}

Return ONLY valid JSON with key "tasks" containing a list of {num_tasks} objects, each with:
- "task_id": short snake_case slug (e.g. "click_mutually_exclusive_options")
- "title": concise feature title
- "variation_axis": exact axis string from above
- "target_modules": list of 1-2 relative file paths from the repository
- "summary": 2-3 sentence feature summary
- "requirements": list of 3-5 concrete behavioral requirements
- "edge_cases": list of 2-4 edge cases to test
- "expected_public_api": exact public class/function/parameter signature(s) to add or extend
"""

    resp = litellm.completion(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=temperature,
    )
    content = resp.choices[0].message.content or ""
    data = _extract_json(content)
    return [FeaturePlan(**item) for item in data["tasks"][:num_tasks]]

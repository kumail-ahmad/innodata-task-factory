# Technical Explanation — Team VINCERE (Track 1: Coding Task Factory)

## 1. Overview & Repository Selection
Team **VINCERE** built an automated **Coding Task Factory** targeting **`pallets/click`** (release `8.5.1`, commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`).

We selected `pallets/click` for three engineering reasons:
1. **Zero-compile iteration speed:** Pure Python (`pip install -e .` + `pytest`) enables fast local self-repair loops and ~15-second Harbor Docker verification runs.
2. **Modular architecture:** `src/click/` cleanly separates core parameter/command logic (`core.py`), types (`types.py`), formatting (`formatting.py`), exceptions (`exceptions.py`), shell completion (`shell_completion.py`), and test utilities (`testing.py`), making orthogonal feature generation natural.
3. **Strong baseline regression suite:** 2,459 existing `pytest` test cases provide high-confidence `pass_to_pass` coverage.

## 2. Pipeline Architecture
The factory (`factory/`) operates in five automated stages:

1. **Repository Analyzer (`factory/analyzer.py`)**
   - Resets the local clone to the pinned `base_commit`, parses module ASTs to extract public classes and functions, and runs `pytest --collect-only` to record all baseline `pass_to_pass` node IDs.
2. **5-Axis Task Variation Planner (`factory/planner.py`)**
   - Enforces substantive behavioral diversity by assigning each generated task to one of five orthogonal axes:
     1. `parameter_rules` — Parameter & option interaction constraints
     2. `type_parsing` — `ParamType` parsing & coercion
     3. `context_lifecycle` — Context & command invocation lifecycle hooks
     4. `formatting_ux` — Help & error formatting UX
     5. `testing_completion` — `CliRunner` & shell completion utilities
3. **Self-Repairing Synthesizer (`factory/synthesizer.py`)**
   - Generates `instruction.md`, targeted search-and-replace source edits, and a `pytest` feature test suite.
   - Runs a local verification loop before packaging:
     - Verifies feature tests **fail** on the unmodified `base_commit` (`nop` check).
     - Applies edits, verifies feature tests **pass**, and verifies all 2,459 existing regression tests **pass** (`oracle` check).
     - Captures a clean `git diff` for `solution/solution.patch` and feeds any failure output back to the model for up to 3 repair iterations.
4. **Harbor `0.25.x` Packager & Validator (`factory/packager.py`, `factory/validator.py`)**
   - Emits compliant Harbor `0.25.0` task packages (`instruction.md`, `task.toml`, `environment/Dockerfile`, `solution/solution.patch` + `solve.sh`, and `tests/` with `fail_to_pass.json`, `pass_to_pass.json`, `score_reward.py`, and `test.sh`).
   - Executes `harbor lint`, `harbor run -a nop`, and `harbor run -a oracle` inside isolated Docker containers.
5. **Automated Mutation Testing (`factory/mutator.py`)**
   - Injects single-line faults into added/modified lines of `solution.patch` (negating conditionals, flipping booleans/comparisons, inverting `is None` checks) and verifies `fail_to_pass` tests kill the mutants.

## 3. Model & Tool Declarations
- **LLM Model:** `gemini/gemini-3.5-flash-lite` via `litellm` (`GEMINI_API_KEY` read from `.env`).
- **Frameworks & Tools:** Python 3.12, Harbor `0.25.0`, Docker `29.8.2`, `pytest`, `pydantic`, `typer`, `rich`, `git`.

## 4. Key Engineering Lessons & Documented Fixes
- **Search-and-replace edits over full-file rewrites:** Generating full 3,000-line files like `core.py` inside JSON caused token-limit truncation; switching to concise `search`/`replace` blocks + `git diff` eliminated truncation and preserved exact formatting.
- **Preserving trailing context in `git diff`:** Stripping stdout from `git diff` removed trailing blank context lines and caused `git apply` corrupt-patch errors; preserving raw `stdout` fixed patch integrity.
- **Docker environment parity (`less` & platform skips):** `click`'s `test_echo_via_pager.py` invokes `less`, which is absent in `python:3.12-slim`. Installing `less` in `Dockerfile` and allowing platform-specific `pass_to_pass` skips in `score_reward.py` aligned Linux Docker results with local Windows runs.
- **Rate-limit resilience:** Added automatic 42s backoff on `429 RateLimitError` for Gemini Free Tier 250k TPM limits.

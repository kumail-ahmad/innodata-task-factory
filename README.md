# Innodata AI Hackathon — Track 1: Coding Task Factory

Automated Harbor `0.25.x` feature-development task factory targeting **`pallets/click`** (`8.5.1`, commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`).

## Setup

1. Activate the virtual environment and install the package:
   ```powershell
   .\.venv\Scripts\Activate.ps1
   pip install -e .
   ```
2. Ensure `repos/click` is installed in editable mode in the environment (or let `analyze` / `run` use it):
   ```powershell
   pip install -e repos/click
   ```
3. Copy `.env.example` to `.env` and set your LLM API key (e.g. `GEMINI_API_KEY`, `OPENAI_API_KEY`, or `ANTHROPIC_API_KEY`).
4. Start **Docker Desktop** if running Harbor container validation (`--docker`).

## Usage

### 1. Inspect Repository & Collect Baseline Tests
```powershell
python -m factory.cli analyze
```

### 2. Run End-to-End Task Factory (5 Distinct Tasks)
```powershell
# Local verification + Harbor lint + Mutation testing:
python -m factory.cli run --num-tasks 5 --mutate

# With full Harbor Docker nop (0.0) & oracle (1.0) validation:
python -m factory.cli run --num-tasks 5 --mutate --docker
```

### 3. Validate a Single Harbor Task Package
```powershell
python -m factory.cli validate generated_tasks/<task_id> --docker --mutate
```

## Architecture
- **5-Axis Variation Planner** (`factory/planner.py`): Generates 5 substantively different feature tasks across `parameter_rules`, `type_parsing`, `context_lifecycle`, `formatting_ux`, and `testing_completion`.
- **Self-Repairing Synthesizer** (`factory/synthesizer.py`): Generates `instruction.md`, reference implementation, and `pytest` suite, then verifies locally (`nop` fails on base commit, `oracle` passes both new tests and full regression suite) with automatic repair retries.
- **Harbor `0.25.x` Packager** (`factory/packager.py`): Emits `instruction.md`, `task.toml`, `environment/Dockerfile`, `solution/solution.patch` + `solve.sh`, and `tests/` (`fail_to_pass.json`, `pass_to_pass.json`, `score_reward.py`, `test.sh`).
- **Mutation Tester** (`factory/mutator.py`): Injects single-line faults into the reference patch to verify `fail_to_pass` tests catch broken implementations.
- **Harbor Validator** (`factory/validator.py`): Runs `harbor lint`, `harbor run -a nop`, and `harbor run -a oracle`, exporting `reports/VALIDATION.md` and `reports/validation_report.json`.

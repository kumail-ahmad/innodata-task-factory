# Innodata AI Hackathon — Track 1: Coding Task Factory

**Team VINCERE** (Musa Gani, Kumail Ahmad)

Automated **Harbor `0.25.x`** feature-development task factory targeting **`pallets/click`** (`8.5.1`, commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`).

---

## Validation & Mutation Results

All **5 distinct tasks** pass `harbor lint`, Harbor Docker `nop` (`0.0`), and Harbor Docker `oracle` (`1.0`) with **0** regression failures across **2,459** existing `click` tests:

| Task ID | Variation Axis | Harbor Lint | NOP Reward | Oracle Reward | Mutation Kill Rate |
|---|---|---|---|---|---|
| `cli_runner_execution_metrics` | `testing_completion` | PASS | **0.0** | **1.0** | 0/0 |
| `context_command_hooks` | `context_lifecycle` | PASS | **0.0** | **1.0** | **12/12 (100%)** |
| `key_value_param_type` | `type_parsing` | PASS | **0.0** | **1.0** | **7/12 (58%)** |
| `mutually_exclusive_options` | `parameter_rules` | PASS | **0.0** | **1.0** | **8/8 (100%)** |
| `similar_command_suggestions` | `formatting_ux` | PASS | **0.0** | **1.0** | **4/4 (100%)** |

---

## Pipeline Architecture

```
pallets/click (8.5.1)
   │
   ▼
[1. Repo Analyzer]         ──► AST inspection + 2,459 baseline pass_to_pass tests
   │
   ▼
[2. 5-Axis Planner]        ──► 5 orthogonal feature specs (no upstream duplicates)
   │
   ▼
[3. Self-Repair Synthesizer] ─► instruction.md + search/replace edits + pytest suite
   │                            (auto-repairs against local nop & oracle pytest)
   ▼
[4. Harbor 0.25 Packager]  ──► instruction.md, task.toml, Dockerfile, solve.sh, tests/
   │
   ▼
[5. Docker & Mutator]      ──► harbor lint + nop (0.0) + oracle (1.0) + mutation kill rate
```

---

## Quickstart

### Prerequisites
- Python 3.11+
- Git
- Docker Desktop (running)
- An LLM API key (`GEMINI_API_KEY`, `OPENAI_API_KEY`, or `ANTHROPIC_API_KEY`)

### 1. Setup
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
git clone https://github.com/pallets/click.git repos/click
git -C repos/click checkout cf19179e8e2fd54c601378cec9e0d21bb12b6fb1
pip install -e repos/click
Copy-Item .env.example .env   # Add your API key in .env
```

### 2. Inspect Baseline Repository
```powershell
python -m factory.cli analyze
```

### 3. Generate & Validate 5 Tasks End-to-End
```powershell
python -m factory.cli run --num-tasks 5 --mutate --docker
```

### 4. Re-Validate All Packaged Tasks
```powershell
python -m factory.cli validate-all --docker --mutate
```

---

## Repository Structure

| Path | Purpose |
|---|---|
| `factory/` | Automated pipeline (`cli.py`, `analyzer.py`, `planner.py`, `synthesizer.py`, `packager.py`, `mutator.py`, `validator.py`) |
| `generated_tasks/` | 5 Harbor `0.25.0` task packages (`instruction.md`, `task.toml`, `environment/`, `solution/`, `tests/`) |
| `reports/VALIDATION.md` | Harbor Docker & mutation testing summary |
| `reports/validation_report.json` | Machine-readable validation & mutation metrics |
| `TECHNICAL_EXPLANATION.md` | Architecture decisions, model declarations, and engineering fixes |
| `Team_VINCERE_Solution_Deck.pdf` | Solution presentation deck |
| `tests/test_factory.py` | Factory packaging & `harbor lint` self-test |

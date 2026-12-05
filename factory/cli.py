from __future__ import annotations

import json
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from factory.analyzer import analyze_repository
from factory.config import FactoryConfig, detect_available_llm_env
from factory.models import ValidationResult
from factory.mutator import run_mutation_testing
from factory.packager import package_harbor_task
from factory.planner import VARIATION_AXES, plan_features_llm
from factory.synthesizer import synthesize_task_llm
from factory.validator import validate_task_with_harbor

app = typer.Typer(help="Automated Harbor 0.25.x Coding Task Factory")
console = Console()


def _write_markdown_report(results: list[ValidationResult], out_path: Path) -> None:
    lines = [
        "# Validation & Mutation Testing Report",
        "",
        "| Task ID | Harbor Lint | NOP Reward | Oracle Reward | Mutation Kill Rate |",
        "|---|---|---|---|---|",
    ]
    for r in results:
        mut = (
            f"{r.mutation.killed_mutants}/{r.mutation.total_mutants} ({r.mutation.kill_rate * 100:.0f}%)"
            if r.mutation
            else "N/A"
        )
        nop = str(r.nop_reward) if r.nop_reward is not None else "Not run"
        oracle = str(r.oracle_reward) if r.oracle_reward is not None else "Not run"
        lines.append(
            f"| `{r.task_id}` | {'PASS' if r.lint_passed else 'FAIL'} | {nop} | {oracle} | {mut} |"
        )
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


@app.command()
def analyze(
    repo_path: Path = typer.Option(Path("repos/click"), help="Path to local git clone"),
    base_commit: str = typer.Option(
        "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1", help="40-char starting commit SHA"
    ),
    out: Path = typer.Option(Path("reports/repo_summary.json"), help="Output summary JSON"),
) -> None:
    """Inspect the repository and collect baseline pytest regression tests."""
    cfg = FactoryConfig(repo_path=repo_path, base_commit=base_commit)
    summary = analyze_repository(cfg.repo_path, cfg.repo_name, cfg.base_commit)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(summary.model_dump_json(indent=2), encoding="utf-8")
    console.print(
        f"[green]Analyzed {summary.repo_name} @ {summary.base_commit[:12]}:[/green] "
        f"{len(summary.modules)} modules, {len(summary.existing_tests)} existing tests."
    )


@app.command()
def run(
    model: str = typer.Option(None, help="LiteLLM model name (overrides FACTORY_MODEL)"),
    num_tasks: int = typer.Option(5, help="Number of distinct tasks to generate"),
    axes: str = typer.Option(None, help="Comma-separated variation axes to run (optional)"),
    docker: bool = typer.Option(False, help="Run Harbor Docker nop/oracle validation"),
    mutate: bool = typer.Option(True, help="Run mutation testing on generated tasks"),
) -> None:
    """Run the end-to-end automated task factory pipeline."""
    cfg = FactoryConfig(num_tasks=num_tasks)
    if model:
        cfg.model = model

    keys = detect_available_llm_env()
    if not keys:
        console.print(
            "[red]No LLM API key found.[/red] Set GEMINI_API_KEY, OPENAI_API_KEY, "
            "ANTHROPIC_API_KEY, or OPENROUTER_API_KEY in .env or environment variables."
        )
        raise typer.Exit(code=1)

    console.print(f"[bold]Stage 1:[/bold] Analyzing {cfg.repo_name} @ {cfg.base_commit[:12]}...")
    summary = analyze_repository(cfg.repo_path, cfg.repo_name, cfg.base_commit)
    console.print(f"  Found {len(summary.modules)} modules and {len(summary.existing_tests)} baseline tests.")

    console.print(f"[bold]Stage 2:[/bold] Planning {cfg.num_tasks} tasks across variation axes via {cfg.model}...")
    plans = plan_features_llm(summary, model=cfg.model, num_tasks=cfg.num_tasks, temperature=cfg.temperature)
    if axes:
        wanted = {a.strip() for a in axes.split(",") if a.strip()}
        plans = [p for p in plans if p.variation_axis in wanted]
    for p in plans:
        console.print(f"  - [{p.variation_axis}] {p.task_id}: {p.title}")

    results: list[ValidationResult] = []
    for plan in plans:
        console.print(f"\n[bold]Stage 3:[/bold] Synthesizing & locally verifying [cyan]{plan.task_id}[/cyan]...")
        try:
            task = synthesize_task_llm(
                plan=plan,
                summary=summary,
                repo_path=cfg.repo_path,
                model=cfg.model,
                max_repair_attempts=cfg.max_repair_attempts,
            )
            console.print(
                f"  [green]Local NOP+ORACLE passed[/green] (repairs={task.repair_attempts}, "
                f"f2p={len(task.fail_to_pass)}, p2p={len(task.pass_to_pass)})"
            )

            console.print(f"[bold]Stage 4:[/bold] Packaging Harbor 0.25 task...")
            task_dir = package_harbor_task(task, cfg, summary.base_commit)

            val = validate_task_with_harbor(task_dir, cfg.reports_dir, run_docker=docker)
            if mutate:
                console.print(f"[bold]Stage 5:[/bold] Running mutation testing on {plan.task_id}...")
                val.mutation = run_mutation_testing(task_dir, cfg.repo_path, summary.base_commit)
            results.append(val)
        except Exception as exc:
            console.print(f"  [red]Task {plan.task_id} failed:[/red] {exc}")
            results.append(ValidationResult(task_id=plan.task_id, lint_passed=False, notes=[str(exc)]))

    cfg.reports_dir.mkdir(parents=True, exist_ok=True)
    report_json = cfg.reports_dir / "validation_report.json"
    report_md = cfg.reports_dir / "VALIDATION.md"
    report_json.write_text(
        json.dumps([r.model_dump() for r in results], indent=2), encoding="utf-8"
    )
    _write_markdown_report(results, report_md)

    table = Table(title="Task Factory Summary")
    table.add_column("Task ID")
    table.add_column("Harbor Lint")
    table.add_column("NOP")
    table.add_column("Oracle")
    table.add_column("Mutation Kill Rate")
    for r in results:
        mut = f"{r.mutation.killed_mutants}/{r.mutation.total_mutants}" if r.mutation else "N/A"
        table.add_row(
            r.task_id,
            "PASS" if r.lint_passed else "FAIL",
            str(r.nop_reward) if r.nop_reward is not None else "-",
            str(r.oracle_reward) if r.oracle_reward is not None else "-",
            mut,
        )
    console.print(table)
    console.print(f"\nSaved report to [bold]{report_md}[/bold]")


@app.command()
def validate(
    task_dir: Path = typer.Argument(..., help="Path to a Harbor task package directory"),
    docker: bool = typer.Option(True, help="Run Harbor Docker nop/oracle checks"),
    mutate: bool = typer.Option(True, help="Run mutation testing"),
) -> None:
    """Validate an existing Harbor task package (lint, nop, oracle, mutation)."""
    cfg = FactoryConfig()
    val = validate_task_with_harbor(task_dir, cfg.reports_dir, run_docker=docker)
    if mutate:
        val.mutation = run_mutation_testing(task_dir, cfg.repo_path, cfg.base_commit)
    console.print_json(val.model_dump_json(indent=2))


@app.command(name="validate-all")
def validate_all(
    tasks_dir: Path = typer.Option(Path("generated_tasks"), help="Directory of Harbor task packages"),
    docker: bool = typer.Option(True, help="Run Harbor Docker nop/oracle checks"),
    mutate: bool = typer.Option(True, help="Run mutation testing"),
) -> None:
    """Validate all generated Harbor task packages and export VALIDATION.md."""
    cfg = FactoryConfig()
    results: list[ValidationResult] = []
    for task_dir in sorted(p for p in tasks_dir.iterdir() if p.is_dir()):
        console.print(f"[bold]Validating[/bold] [cyan]{task_dir.name}[/cyan]...")
        val = validate_task_with_harbor(task_dir, cfg.reports_dir, run_docker=docker)
        if mutate:
            val.mutation = run_mutation_testing(task_dir, cfg.repo_path, cfg.base_commit)
        results.append(val)

    cfg.reports_dir.mkdir(parents=True, exist_ok=True)
    report_json = cfg.reports_dir / "validation_report.json"
    report_md = cfg.reports_dir / "VALIDATION.md"
    report_json.write_text(
        json.dumps([r.model_dump() for r in results], indent=2), encoding="utf-8"
    )
    _write_markdown_report(results, report_md)

    table = Table(title="Task Factory Summary")
    table.add_column("Task ID")
    table.add_column("Harbor Lint")
    table.add_column("NOP")
    table.add_column("Oracle")
    table.add_column("Mutation Kill Rate")
    for r in results:
        mut = f"{r.mutation.killed_mutants}/{r.mutation.total_mutants}" if r.mutation else "N/A"
        table.add_row(
            r.task_id,
            "PASS" if r.lint_passed else "FAIL",
            str(r.nop_reward) if r.nop_reward is not None else "-",
            str(r.oracle_reward) if r.oracle_reward is not None else "-",
            mut,
        )
    console.print(table)
    console.print(f"\nSaved report to [bold]{report_md}[/bold]")


if __name__ == "__main__":
    app()

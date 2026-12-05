from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass
class FactoryConfig:
    """Configuration for the automated task factory pipeline."""

    repo_url: str = "https://github.com/pallets/click.git"
    repo_name: str = "pallets/click"
    repo_license: str = "BSD-3-Clause"
    repo_path: Path = Path("repos/click")
    base_commit: str = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"  # click 8.5.1
    output_dir: Path = Path("generated_tasks")
    reports_dir: Path = Path("reports")
    model: str = field(
        default_factory=lambda: os.getenv("FACTORY_MODEL", "gemini/gemini-3.5-flash-lite")
    )
    max_repair_attempts: int = 3
    num_tasks: int = 5
    temperature: float = 0.4


def detect_available_llm_env() -> list[str]:
    """Return names of LLM API key environment variables that are currently set."""
    candidates = [
        "GEMINI_API_KEY",
        "GOOGLE_API_KEY",
        "OPENAI_API_KEY",
        "ANTHROPIC_API_KEY",
        "OPENROUTER_API_KEY",
    ]
    return [name for name in candidates if os.getenv(name)]

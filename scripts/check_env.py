#!/usr/bin/env python3
"""Verify AI development environment is correctly configured."""

import importlib.util
import os
import sys
from pathlib import Path

from rich.console import Console
from rich.table import Table

console = Console()
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def check(name: str, ok: bool, detail: str = "") -> tuple[str, bool, str]:
    return (name, ok, detail)


def _ollama_has_model(base_url: str, model_name: str) -> bool:
    import httpx

    r = httpx.get(f"{base_url.rstrip('/')}/api/tags", timeout=3)
    if r.status_code != 200:
        return False
    models = [m.get("name", "") for m in r.json().get("models", [])]
    return any(model_name in m for m in models)


def main() -> int:
    results: list[tuple[str, bool, str]] = []

    v = sys.version_info
    results.append(check("Python", v >= (3, 10), f"{v.major}.{v.minor}.{v.micro}"))

    env_path = ROOT / ".env"
    results.append(check(".env file", env_path.exists(), str(env_path) if env_path.exists() else "Run: cp .env.example .env"))

    in_venv = sys.prefix != sys.base_prefix
    results.append(check("Virtual env", in_venv, sys.prefix if in_venv else "Run: python3 -m venv .venv"))

    for pkg in ["openai", "tiktoken", "dotenv", "pydantic", "pydantic_settings", "rich"]:
        mod = "dotenv" if pkg == "dotenv" else pkg
        found = importlib.util.find_spec(mod) is not None
        results.append(check(f"  {pkg}", found, "pip install -r requirements/base.txt" if not found else "OK"))

    # Stage 3 packages (optional but recommended)
    stage3_pkgs = ["langchain", "langgraph", "chromadb", "fastapi", "mcp"]
    for pkg in stage3_pkgs:
        found = importlib.util.find_spec(pkg) is not None
        results.append(check(f"  {pkg}", found, "./scripts/setup.sh stage3" if not found else "OK"))

    try:
        from config.settings import settings

        provider_ok = settings.has_provider_key()
        results.append(check("API key configured", provider_ok, f"provider={settings.default_provider.value}"))
        results.append(check("Chat model", True, settings.get_active_model()))
        results.append(check("Tool model", True, settings.ollama_tool_model))
    except Exception as e:
        results.append(check("Settings load", False, str(e)))
        settings = None

    # Ollama models
    try:
        import httpx

        base = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        if settings and settings.default_provider.value == "ollama":
            chat_model = settings.ollama_model
            tool_model = settings.ollama_tool_model
            if _ollama_has_model(base, chat_model):
                results.append(check("Ollama chat model", True, chat_model))
            else:
                results.append(check("Ollama chat model", False, f"ollama pull {chat_model}"))
            if _ollama_has_model(base, tool_model):
                results.append(check("Ollama tool model", True, tool_model))
            else:
                results.append(check("Ollama tool model", False, f"ollama pull {tool_model}"))
        else:
            r = httpx.get(f"{base}/api/tags", timeout=3)
            ok = r.status_code == 200
            results.append(check("Ollama (optional)", ok, "local dev" if ok else "install from ollama.com"))
    except Exception:
        results.append(check("Ollama (optional)", False, "install from ollama.com"))

    table = Table(title="AI Engineer – Environment Check")
    table.add_column("Check", style="cyan")
    table.add_column("Status")
    table.add_column("Detail", style="dim")

    failed = 0
    for name, ok, detail in results:
        optional = any(x in name for x in ("Ollama", "langchain", "langgraph", "chromadb", "fastapi", "mcp"))
        if ok:
            status = "[green]PASS[/green]"
        elif optional and "Ollama" in name:
            status = "[dim]SKIP[/dim]"
        elif not ok and optional:
            status = "[yellow]WARN[/yellow]"
        else:
            status = "[red]FAIL[/red]"
            failed += 1
        table.add_row(name, status, detail)

    console.print(table)

    if settings:
        console.print("\n[bold]Model profiles (2026):[/bold]")
        console.print("  Learning (free):  DEFAULT_PROVIDER=ollama")
        console.print("  Job demo:         DEFAULT_PROVIDER=openai + gpt-4o-mini")
        console.print("  Agents/code:      DEFAULT_PROVIDER=anthropic + claude-sonnet-4-6")
        console.print("  High volume:      DEFAULT_PROVIDER=google + gemini-2.5-flash")

    if failed:
        console.print("\n[yellow]Fix FAIL items, then re-run:[/yellow] python scripts/check_env.py")
        return 1

    console.print("\n[green bold]Environment ready.[/green bold]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""
ReconX Stage 11 — Subdomain Permutation CLI Subsystem.
Provides operators with commands to generate, score, preview, and validate
subdomain permutations, inspect transformation rules, and query semantic token vocabularies.
"""

from __future__ import annotations

import asyncio
import json
from typing import Optional

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
import typer

from reconx.core.permutations.coordinator import permutation_coordinator
from reconx.core.permutations.models import PermutationBudget, TokenCategory
from reconx.core.permutations.rules import permutation_rule_registry
from reconx.core.permutations.tokens import token_registry

app = typer.Typer(
    name="permutation",
    help="Subdomain permutation, alteration & intelligent candidate generation",
    no_args_is_help=True,
)
console = Console()


@app.command("generate")
def generate_cmd(
    target: str = typer.Argument(..., help="Target domain (e.g. example.com)"),
    seeds: Optional[str] = typer.Option(None, "--seeds", "-s", help="Comma-separated discovered seed hostnames"),
    rules: Optional[str] = typer.Option(None, "--rules", "-r", help="Comma-separated rule IDs to apply"),
    validate_dns: bool = typer.Option(True, "--validate-dns/--no-validate-dns", help="Perform async DNS resolution"),
    filter_wildcards: bool = typer.Option(True, "--filter-wildcards/--no-filter-wildcards", help="Tag and isolate wildcard DNS responses"),
    max_candidates: int = typer.Option(200, "--max-candidates", "-m", help="Total candidate budget ceiling"),
    max_per_seed: int = typer.Option(25, "--max-per-seed", help="Max candidates generated per seed hostname"),
    persist: bool = typer.Option(False, "--persist", "-p", help="Persist verified assets to Stage 7 intelligence graph"),
    project_id: str = typer.Option("default-project", "--project", help="Project workspace identifier"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Generate, score, and optionally validate subdomain permutations and alterations."""
    seed_list = [s.strip().lower() for s in seeds.split(",") if s.strip()] if seeds else []
    rule_list = [r.strip().lower() for r in rules.split(",") if r.strip()] if rules else None

    budget = PermutationBudget(
        max_total_candidates=max_candidates,
        max_candidates_per_seed=max_per_seed,
    )

    try:
        result = asyncio.run(
            permutation_coordinator.generate_and_validate(
                target=target,
                seeds=seed_list,
                budget=budget,
                active_rules=rule_list,
                validate_dns=validate_dns,
                filter_wildcards=filter_wildcards,
                persist=persist,
                project_id=project_id,
            )
        )
    except Exception as exc:
        console.print(f"[bold red]Permutation Error:[/bold red] {exc}")
        raise typer.Exit(code=1)

    if as_json:
        console.print_json(result.model_dump_json(indent=2))
        return

    # Visual Presentation
    console.print(Panel(f"[bold cyan]Subdomain Permutation Dossier:[/bold cyan] [bold yellow]{result.target}[/bold yellow]"))

    # Summary Table
    t_stats = Table(title="Generation & Validation Telemetry", show_header=True)
    t_stats.add_column("Metric", style="cyan")
    t_stats.add_column("Value", style="green")

    t_stats.add_row("Root Domain", result.root_domain)
    t_stats.add_row("Total Generated", str(result.total_generated))
    t_stats.add_row("Total Validated", str(result.total_validated))
    t_stats.add_row("DNS Resolvable Discoveries", str(result.resolvable_count))
    t_stats.add_row("Unresolved Candidates", str(result.unresolved_count))
    t_stats.add_row("Wildcard-Associated Hostnames", str(result.wildcard_count))
    t_stats.add_row("Restricted Scope Filtered", str(result.out_of_scope_count))
    t_stats.add_row("Execution Duration", f"{result.execution_duration_ms:.2f} ms")
    console.print(t_stats)

    # Rule breakdown table
    if result.rule_breakdown:
        t_rules = Table(title="Rule Contribution Breakdown", show_header=True)
        t_rules.add_column("Rule Identifier", style="yellow")
        t_rules.add_column("Candidates Produced", style="white")
        for r_id, count in result.rule_breakdown.items():
            t_rules.add_row(r_id, str(count))
        console.print(t_rules)

    # Confirmed Discoveries Table
    if result.confirmed_discoveries:
        t_conf = Table(title=f"Confirmed Resolvable Discoveries ({len(result.confirmed_discoveries)})", show_header=True)
        t_conf.add_column("Discovered Hostname", style="bold green")
        t_conf.add_column("Seed Lineage", style="cyan")
        t_conf.add_column("Rule", style="yellow")
        t_conf.add_column("Score", style="magenta")
        t_conf.add_column("Resolved IPs", style="white")

        for c in result.confirmed_discoveries[:25]:
            ips_str = ", ".join(c.resolved_ips) if c.resolved_ips else "CNAME"
            t_conf.add_row(
                c.candidate_domain,
                c.source_hostname or "-",
                c.rule_id,
                f"{c.score:.2f}",
                ips_str,
            )
        console.print(t_conf)


@app.command("preview")
def preview_cmd(
    target: str = typer.Argument(..., help="Target domain (e.g. example.com)"),
    seeds: Optional[str] = typer.Option(None, "--seeds", "-s", help="Comma-separated discovered seed hostnames"),
    rules: Optional[str] = typer.Option(None, "--rules", "-r", help="Comma-separated rule IDs to preview"),
    max_candidates: int = typer.Option(100, "--max-candidates", "-m", help="Preview budget limit"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Generate dry-run preview of permutations, extracted patterns, and candidate estimates."""
    seed_list = [s.strip().lower() for s in seeds.split(",") if s.strip()] if seeds else []
    rule_list = [r.strip().lower() for r in rules.split(",") if r.strip()] if rules else None

    budget = PermutationBudget(max_total_candidates=max_candidates)

    try:
        preview = asyncio.run(
            permutation_coordinator.preview(
                target=target,
                seeds=seed_list,
                budget=budget,
                active_rules=rule_list,
            )
        )
    except Exception as exc:
        console.print(f"[bold red]Preview Error:[/bold red] {exc}")
        raise typer.Exit(code=1)

    if as_json:
        console.print_json(preview.model_dump_json(indent=2))
        return

    console.print(Panel(f"[bold cyan]Permutation Dry-Run Preview:[/bold cyan] [bold yellow]{preview.target}[/bold yellow]"))

    t_info = Table(show_header=True)
    t_info.add_column("Parameter", style="cyan")
    t_info.add_column("Value", style="green")
    t_info.add_row("Root Domain", preview.root_domain)
    t_info.add_row("Seed Hostnames Provided", str(preview.seed_count))
    t_info.add_row("Estimated Candidates", str(preview.estimated_candidate_count))
    t_info.add_row("Active Rules", ", ".join(preview.active_rules))
    console.print(t_info)

    if preview.tokens_extracted:
        t_tokens = Table(title="Extracted Semantic Tokens", show_header=True)
        t_tokens.add_column("Category", style="yellow")
        t_tokens.add_column("Observed Tokens", style="white")
        for cat, toks in preview.tokens_extracted.items():
            t_tokens.add_row(cat, ", ".join(toks[:12]))
        console.print(t_tokens)

    if preview.sample_candidates:
        t_samples = Table(title=f"Sample Candidates ({len(preview.sample_candidates)})", show_header=True)
        t_samples.add_column("Candidate FQDN", style="bold green")
        for sc in preview.sample_candidates[:20]:
            t_samples.add_row(sc)
        console.print(t_samples)


@app.command("rules")
def rules_cmd(
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """List all registered permutation transformation rules and configuration."""
    rule_defs = permutation_rule_registry.list_rules()

    if as_json:
        console.print_json(json.dumps([r.model_dump() for r in rule_defs], indent=2))
        return

    t = Table(title="Registered Permutation Transformation Rules", show_header=True)
    t.add_column("Rule ID", style="bold yellow")
    t.add_column("Name", style="cyan")
    t.add_column("Category", style="magenta")
    t.add_column("Weight", style="green")
    t.add_column("Status", style="white")
    t.add_column("Description", style="italic")

    for r in rule_defs:
        status_str = "[green]ENABLED[/green]" if r.enabled else "[red]DISABLED[/red]"
        t.add_row(
            r.rule_id,
            r.name,
            r.category.value,
            f"{r.weight:.1f}",
            status_str,
            r.description,
        )
    console.print(t)


@app.command("tokens")
def tokens_cmd(
    category: Optional[str] = typer.Option(None, "--category", "-c", help="Token category (environment, service, region, numeric, version)"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """List semantic vocabulary tokens used for candidate permutation generation."""
    categories = [category] if category else ["environment", "service", "region", "numeric", "version"]
    data: dict[str, list[str]] = {}

    for cat in categories:
        toks = token_registry.get_tokens(cat)
        data[cat] = toks

    if as_json:
        console.print_json(json.dumps(data, indent=2))
        return

    for cat, toks in data.items():
        t = Table(title=f"Vocabulary: {cat.upper()} ({len(toks)} Tokens)", show_header=True)
        t.add_column("Tokens", style="cyan")
        # Split tokens into lines of up to 8 tokens
        chunk_size = 8
        for i in range(0, len(toks), chunk_size):
            chunk = toks[i : i + chunk_size]
            t.add_row(", ".join(chunk))
        console.print(t)

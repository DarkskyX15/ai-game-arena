"""Game Maker CLI - command-line interface."""

import uuid
from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel
from rich.status import Status
from rich.table import Table
from rich.text import Text

from game_maker.config import MakerConfig, set_config, load_config, print_llm_config
from game_maker.utils.io import ensure_output_dir

console = Console()

PHASE_ORDER = [
    ("1.1", "Game Rule Design", "game_rule", "game_rule_doc", "game_rule.md"),
    ("1.2", "Game Logic Design", "game_logic", "game_logic_doc", "game_logic.md"),
    ("2.1", "Game State Design", "game_state", "game_state_doc", "game_state.md"),
    ("2.2", "Game Events Design", "game_events", "game_events_doc", "game_events.md"),
    ("3.1", "Server Interface Design", "server_design", "server_design_doc", "server.md"),
    ("3.2", "Renderer Design", "renderer_design", "renderer_design_doc", "renderer.md"),
    ("3.3", "Visualizer Design", "visualizer_design", "visualizer_design_doc", "visualizer.md"),
    ("3.x", "Cross-Reference Check", "cross_reference", None, None),
    ("4.1", "Server Code Generation", "server_codegen", None, None),
    ("4.1F", "Server Format Check", "server_format_check", None, None),
    ("4.2", "Renderer Code Generation", "renderer_codegen", None, None),
    ("4.2F", "Renderer Format Check", "renderer_format_check", None, None),
    ("4.3", "Visualizer Code Generation", "visualizer_codegen", None, None),
    ("4.3F", "Visualizer Format Check", "visualizer_format_check", None, None),
    ("4.4", "Config Generation", "config_codegen", None, None),
    ("4.4F", "Config Format Check", "config_format_check", None, None),
]


@click.group()
def cli():
    """Game Maker - AIGA game module generator powered by AI agents."""
    pass


def _find_next_phase(completed: set) -> tuple:
    """Find the next uncompleted phase info from PHASE_ORDER.
    Returns (phase_num, phase_label, agent_name) or (None, None, None).
    """
    for pn, pl, an, dk, fn in PHASE_ORDER:
        if an not in completed:
            return pn, pl, an
    return None, None, None


def _invoke_with_status(app, input_state, config_dict, next_phase_label: str = None, skip_spinner: bool = False):
    """Invoke pipeline step with a Rich spinner showing what's running.
    
    The spinner is skipped automatically for Cross-Reference phase (which has
    its own Rich Live table) or when skip_spinner=True.
    """
    skip = skip_spinner or (
        next_phase_label and "Cross-Reference" in str(next_phase_label)
    )
    if skip:
        if next_phase_label:
            console.print(f"\n[bold cyan]\u2699 {next_phase_label}...[/bold cyan]")
        if input_state is not None:
            app.invoke(input_state, config_dict)
        else:
            app.invoke(None, config_dict)
    else:
        msg = "Processing..."
        if next_phase_label:
            msg = f"Running {next_phase_label}..."
        with console.status(f"[bold cyan]\u23f3 {msg}[/bold cyan]", spinner="dots"):
            if input_state is not None:
                app.invoke(input_state, config_dict)
            else:
                app.invoke(None, config_dict)
    state = app.get_state(config_dict)
    return state.values if state else {}


def _print_review_panel(agent_name: str, phase_num: str, phase_label: str,
                         doc_key: str, state: dict, cfg: MakerConfig,
                         output_path: Path):
    """Display a rich review panel for an agent's output."""
    model = cfg.get_model_for(agent_name)
    provider = cfg.get_provider_for(agent_name)
    provider_name = next(
        (k for k, v in cfg.llm_providers.items() if v is provider), ""
    )

    console.print()
    console.print(Panel(
        f"[bold white]{phase_num}[/bold white] — [bold cyan]{phase_label}[/bold cyan]\n"
        f"[dim]Agent: {agent_name} | Model: {provider_name}/{model}[/dim]",
        border_style="blue",
        padding=(0, 2),
    ))

    # Format check phases: show format result
    if agent_name.endswith("_format_check"):
        _print_format_result(state, agent_name)
        return

    # Codegen phases: show keyword check status (format check is now separate)
    if agent_name.endswith("_codegen"):
        errors = state.get("errors", [])
        phase_errors = [e for e in errors if agent_name in e]
        raw_output = state.get("codegen_raw_output", "")
        if phase_errors:
            console.print("  [bold red]\u274c Keyword check failed:[/bold red]")
            for e in phase_errors:
                console.print(f"  [red]  - {e}[/red]")
        elif raw_output:
            console.print("  [green]\u2705 Code generated, awaiting format check[/green]")
        else:
            console.print("  [yellow]\u26a0 No output generated[/yellow]")
        return

    # Design phases: show validation + preview
    errors = state.get("errors", [])
    phase_errors = [e for e in errors if agent_name in e]
    if phase_errors:
        console.print("  [bold red]\u274c Validation failed:[/bold red]")
        for e in phase_errors:
            console.print(f"  [red]  - {e}[/red]")
    elif doc_key and state.get(doc_key):
        console.print("  [green]\u2705 Output generated[/green]")

    # Document preview
    if doc_key and state.get(doc_key):
        doc = state[doc_key]
        lines = doc.strip().split("\n")
        preview = "\n".join(lines[:20])
        if len(lines) > 20:
            preview += f"\n[dim]... ({len(lines)} lines total)[/dim]"
        console.print(Panel(preview, title="Output Preview", border_style="dim", padding=(0, 1)))

    # Saved file for design docs
    filename = None
    for pn, _, an, dk, fn in PHASE_ORDER:
        if an == agent_name and fn:
            filename = fn
            break
    if filename:
        doc_path = output_path / "docs" / "build" / filename
        if doc_path.exists():
            console.print(f"  [dim]\U0001F4C4 Saved: docs/build/{filename}[/dim]")


def _print_format_result(state: dict, fmt_agent_name: str):
    """Display format check result and generated files."""
    format_issues = state.get("format_issues", [])
    gen_files = state.get("generated_files", {})

    codegen_name = fmt_agent_name.replace("_format_check", "_codegen")

    if format_issues:
        retry_count = state.get("format_retry_count", 0)
        console.print(f"  [bold yellow]\u274c Format check failed (after {retry_count} auto-retries):[/bold yellow]")
        for issue in format_issues:
            console.print(f"  [red]  - {issue}[/red]")
    else:
        console.print("  [green]\u2705 Format check passed[/green]")
        relevant = _get_codegen_files(codegen_name, gen_files)
        if relevant:
            for name in relevant:
                console.print(f"  [green]\U0001F4C4 {name}[/green]")
        else:
            console.print("  [dim]No files extracted[/dim]")


def _get_codegen_files(agent_name: str, gen_files: dict) -> list[str]:
    """Filter generated_files to show only files relevant to a codegen agent."""
    file_map = {
        "server_codegen": lambda f: f.endswith(".py") and "renderer" not in f.lower()
                                   and "visualizer" not in f.lower()
                                   and f != "game.json",
        "renderer_codegen": lambda f: "renderer" in f.lower() or f in ("__init__.py", "renderer.py"),
        "visualizer_codegen": lambda f: f.endswith((".ts", ".js", ".tsx")),
        "config_codegen": lambda f: f == "game.json",
    }
    pred = file_map.get(agent_name)
    if pred:
        return [f for f in gen_files if pred(f)]
    return list(gen_files.keys())


def _print_xref_panel(state: dict):
    """Display cross-reference check results."""
    errors = state.get("errors", [])
    warnings = state.get("warnings", [])
    fix_log = state.get("xref_fix_log", [])
    xref_errors = [e for e in errors if e.startswith("[XREF]")]
    xref_warnings = [w for w in warnings if w.startswith("[XREF]")]

    console.print()
    console.print(Panel(
        "[bold white]3.x[/bold white] — [bold cyan]Cross-Reference Check[/bold cyan]\n"
        "[dim]Rule-based validation + LLM auto-fix across design documents[/dim]",
        border_style="blue",
        padding=(0, 2),
    ))

    if fix_log:
        console.print("  [bold cyan]\u2699 Auto-fix log:[/bold cyan]")
        for entry in fix_log:
            console.print(f"  [dim]  {entry}[/dim]")
        console.print()

    total = len(xref_errors) + len(xref_warnings)
    if total == 0:
        if fix_log:
            console.print("  [green]\u2705 All cross-reference issues resolved by auto-fix[/green]")
        else:
            console.print("  [green]\u2705 All cross-reference checks passed[/green]")
    else:
        if xref_errors:
            console.print(f"  [bold red]\u274c {len(xref_errors)} error(s):[/bold red]")
            for e in xref_errors:
                console.print(f"  [red]  - {e}[/red]")
        if xref_warnings:
            console.print(f"  [yellow]\u26a0\ufe0f {len(xref_warnings)} warning(s):[/yellow]")
            for w in xref_warnings:
                console.print(f"  [yellow]  - {w}[/yellow]")


def _print_progress(state: dict):
    """Display pipeline progress grid."""
    grid = Table.grid(padding=(0, 3))
    grid.add_column()
    grid.add_column()

    completed = set()
    gen_files = state.get("generated_files", {})
    errors_list = state.get("errors", [])
    warnings_list = state.get("warnings", [])
    has_xref = any(e.startswith("[XREF]") for e in errors_list) or any(
        w.startswith("[XREF]") for w in warnings_list
    )
    for pn, pl, an, dk, _ in PHASE_ORDER:
        if an == "cross_reference":
            if has_xref:
                completed.add(pn)
        elif dk and state.get(dk):
            completed.add(pn)

    # Format check phases: complete if corresponding codegen passed or issues exist
    fmt_check_data = [
        ("4.1F", "4.1"),
        ("4.2F", "4.2"),
        ("4.3F", "4.3"),
        ("4.4F", "4.4"),
    ]
    for fmt_pn, cg_pn in fmt_check_data:
        if cg_pn in completed:
            completed.add(fmt_pn)

    # Codegen phases: check generated files
    codegen_checks = {
        "4.1": any(f.endswith(".py") and "renderer" not in f.lower()
                   and "visualizer" not in f.lower() and f != "game.json"
                   for f in gen_files),
        "4.2": any("renderer" in f.lower() for f in gen_files),
        "4.3": any(f.endswith((".ts", ".js", ".tsx")) for f in gen_files),
        "4.4": "game.json" in gen_files,
    }
    for pn, has_files in codegen_checks.items():
        if has_files:
            completed.add(pn)

    rows = []
    for i in range(0, len(PHASE_ORDER), 2):
        row_parts = []
        for j in range(2):
            idx = i + j
            if idx < len(PHASE_ORDER):
                pn, pl, _, _, _ = PHASE_ORDER[idx]
                done = pn in completed
                marker = "[green]\u2713[/green]" if done else "[dim]\u00b7[/dim]"
                style = "green" if done else "dim"
                row_parts.append(f"{marker} [{style}]{pn} {pl}[/{style}]")
            else:
                row_parts.append("")
        rows.append(row_parts)

    for row in rows:
        grid.add_row(*row)

    console.print(Panel(grid, title="Progress", border_style="dim", padding=(0, 1)))


def _prompt_action() -> str:
    """Display numbered action choices and get user input."""
    console.print(
        "\n  [bold]\u276f[/bold] "
        "[1] Approve   "
        "[2] Edit   "
        "[3] Retry   "
        "[4] Skip   "
        "[5] Quit"
    )
    choice = click.prompt("  Choose", type=click.IntRange(1, 5), default=1)
    mapping = {1: "approve", 2: "edit", 3: "retry", 4: "skip", 5: "quit"}
    return mapping[choice]


def _interactive_loop(app, initial_state, config_dict, cfg, output_path, thread_id, checkpoint):
    """Run the interactive review loop."""
    console.print(f"\n[bold green]\u25b6 Starting pipeline...[/bold green]")
    console.print(f"[dim]Thread ID: {thread_id} | Checkpoint: {'ON' if checkpoint else 'OFF (memory only)'}[/dim]")

    # Find the first phase label for status
    _, first_label, _ = _find_next_phase(set())

    # First invoke to start the pipeline
    current_values = _invoke_with_status(app, initial_state, config_dict, first_label)
    if not current_values:
        console.print("[red]Pipeline failed to start.[/red]")
        return

    completed = set()

    while True:
        current_phase = current_values.get("current_phase", "")
        agent_name = None
        phase_num = None
        phase_label = None
        doc_key = None

        for pn, pl, an, dk, _ in PHASE_ORDER:
            if pn == current_phase:
                agent_name = an
                phase_num = pn
                phase_label = pl
                doc_key = dk
                break

        if not agent_name:
            generated_files = current_values.get("generated_files", {})
            if generated_files or len(completed) > 0:
                break
            current_values = _invoke_with_status(app, None, config_dict)
            continue

        if agent_name in completed:
            current_values = _invoke_with_status(app, None, config_dict)
            continue

        completed.add(agent_name)

        # Cross-reference check has special display
        if agent_name == "cross_reference":
            _print_xref_panel(current_values)
            _print_progress(current_values)
            action = _prompt_action()
            if action == "quit":
                console.print("\n[yellow]\u23f8 Pipeline paused.[/yellow]")
                console.print(f"[bold]Resume with:[/bold]")
                console.print(f"  game-maker resume --thread {thread_id} --output {output_path}")
                return
            elif action == "skip":
                console.print("[dim]\u23ed Skipped[/dim]")
            else:
                console.print("[green]\u2713 Approved[/green]")
            _, next_label, _ = _find_next_phase(completed)
            current_values = _invoke_with_status(app, None, config_dict, next_label)
            continue

        _print_review_panel(agent_name, phase_num, phase_label, doc_key,
                            current_values, cfg, output_path)
        _print_progress(current_values)

        # Format check phases: special interaction with Retry capability
        if agent_name.endswith("_format_check"):
            format_issues = current_values.get("format_issues", [])
            if format_issues:
                retry_count = current_values.get("format_retry_count", 0)
                console.print(
                    f"\n  [bold yellow]\u26a0  Format check failed after {retry_count} auto-retries[/bold yellow]\n"
                    "  [1] Continue (accept with issues)   [2] Quit"
                )
                choice = click.prompt("  Choose", type=click.IntRange(1, 2), default=1)
                if choice == 2:
                    console.print("\n[yellow]\u23f8 Pipeline paused.[/yellow]")
                    console.print(f"[bold]Resume with:[/bold]")
                    console.print(f"  game-maker resume --thread {thread_id} --output {output_path}")
                    return
                console.print("[dim]\u23ed Continuing with format issues...[/dim]")
            else:
                console.print("\n  [bold green]\u2705 Format check passed[/bold green]")
                action = _prompt_action()
                if action == "quit":
                    console.print("\n[yellow]\u23f8 Pipeline paused.[/yellow]")
                    console.print(f"[bold]Resume with:[/bold]")
                    console.print(f"  game-maker resume --thread {thread_id} --output {output_path}")
                    return
                elif action == "skip":
                    console.print("[dim]\u23ed Skipped[/dim]")
                else:
                    console.print("[green]\u2713 Approved[/green]")

            _, next_label, _ = _find_next_phase(completed)
            current_values = _invoke_with_status(app, None, config_dict, next_label)
            continue

        action = _prompt_action()

        if action == "quit":
            console.print("\n[yellow]\u23f8 Pipeline paused.[/yellow]")
            console.print(f"[bold]Resume with:[/bold]")
            console.print(f"  game-maker resume --thread {thread_id} --output {output_path}")
            return

        elif action == "edit":
            console.print("[dim]\u270f Edited — re-using edited output[/dim]")
            filename = None
            for pn, pl, an, dk, fn in PHASE_ORDER:
                if an == agent_name and fn:
                    filename = fn
                    break
            if filename:
                doc_path = output_path / "docs" / "build" / filename
                if doc_path.exists():
                    import subprocess
                    import os
                    editor = os.environ.get("EDITOR", "notepad" if os.name == "nt" else "nano")
                    console.print(f"[yellow]\u270f Opening editor for {doc_path}...[/yellow]")
                    subprocess.run([editor, str(doc_path)])
                    edited = doc_path.read_text(encoding="utf-8")
                    if doc_key:
                        app.update_state(config_dict, {doc_key: edited}, as_node=agent_name)
                        current_values = app.get_state(config_dict).values

        elif action == "retry":
            console.print("[yellow]\u21bb Retrying current phase...[/yellow]")
            if doc_key:
                app.update_state(config_dict, {doc_key: None}, as_node=agent_name)
            current_values = _invoke_with_status(app, None, config_dict, phase_label)
            completed.discard(agent_name)
            continue

        elif action == "skip":
            console.print("[dim]\u23ed Skipped[/dim]")

        else:
            console.print("[green]\u2713 Approved[/green]")

        # Find what's next for the status message
        _, next_label, _ = _find_next_phase(completed)
        current_values = _invoke_with_status(app, None, config_dict, next_label)

    _print_result(current_values)


# ─── create ────────────────────────────────────────────────────────────────

@cli.command()
@click.argument("concept")
@click.option("--output", "-o", default=None, help="Output directory path")
@click.option("--config", "-c", default="game-maker.yaml", help="Config file path")
@click.option("--dev-test", is_flag=True, help="Run DevServer test after generation")
@click.option("--no-interactive", is_flag=True, help="Skip interactive checkpoints")
@click.option("--checkpoint", is_flag=True, help="Enable persistent checkpoint for resume")
def create(concept, output, config, dev_test, no_interactive, checkpoint):
    """Create a new game module from a concept description."""
    config_path = Path(config)
    try:
        cfg = load_config(config_path)
    except FileNotFoundError:
        raise click.ClickException(
            f"Config file not found: {config_path}\n"
            f"Create game-maker.yaml or specify path with --config"
        )
    set_config(cfg)

    game_name = _infer_game_name(concept)
    module_name = game_name.replace("-", "_")
    if output is None:
        output = str(Path("game-modules") / module_name)

    print_llm_config(cfg)

    console.print(Panel(
        f"Game: [bold]{game_name}[/bold]\n"
        f"Module: [bold]{module_name}[/bold]\n"
        f"Output: [bold]{output}[/bold]\n"
        f"Checkpoint: [bold]{'ON' if checkpoint else 'OFF (memory only)'}[/bold]",
        title="\U0001f3ae Game Maker - Create",
        border_style="green",
    ))

    output_path = ensure_output_dir(output)

    from game_maker.graph.pipeline import compile_pipeline

    if checkpoint:
        from game_maker.graph.checkpoint import create_sqlite_saver
        checkpoint_dir = output_path / ".game-maker"
        checkpoint_dir.mkdir(parents=True, exist_ok=True)
        db_path = str(checkpoint_dir / "checkpoint.db")
        checkpointer = create_sqlite_saver(db_path)
        console.print(f"[dim]Checkpoint: {db_path}[/dim]")
    else:
        from game_maker.graph.checkpoint import create_memory_saver
        checkpointer = create_memory_saver()

    try:
        app = compile_pipeline(checkpointer=checkpointer, interrupt=not no_interactive)
    except Exception as e:
        console.print(f"[red]Failed to compile pipeline: {e}[/red]")
        raise click.Abort()

    initial_state = {
        "game_concept": concept,
        "game_type": game_name,
        "game_name": game_name,
        "module_name": module_name,
        "output_dir": str(output_path),
        "run_dev_test": dev_test,
        "errors": [],
        "warnings": [],
        "format_issues": [],
        "format_raw_output": "",
        "format_expected_files": [],
        "format_agent_name": "",
        "codegen_raw_output": "",
        "format_retry_count": 0,
        "xref_fix_log": [],
        "generated_files": {},
    }

    thread_id = f"game-{uuid.uuid4().hex[:8]}"
    config_dict = {"configurable": {"thread_id": thread_id}}

    if no_interactive:
        console.print("\n[bold green]\u25b6 Running pipeline (non-interactive)...[/bold green]")
        console.print(f"[dim]Thread ID: {thread_id}[/dim]\n")
        with console.status("[bold cyan]\u23f3 Generating game module...[/bold cyan]", spinner="dots"):
            app.invoke(initial_state, config_dict)
        state = app.get_state(config_dict)
        console.print("[green]\u2714 Pipeline completed.[/green]")
        _print_result(state.values if state else None)
    else:
        _interactive_loop(app, initial_state, config_dict, cfg, output_path, thread_id, checkpoint)


# ─── resume ─────────────────────────────────────────────────────────────────

@cli.command()
@click.option("--thread", "-t", required=True, help="Thread ID to resume")
@click.option("--output", "-o", required=True, help="Output directory (to locate checkpoint.db)")
@click.option("--config", "-c", default="game-maker.yaml", help="Config file path")
def resume(thread, output, config):
    """Resume a paused pipeline."""
    config_path = Path(config)
    try:
        cfg = load_config(config_path)
    except FileNotFoundError:
        raise click.ClickException(
            f"Config file not found: {config_path}\n"
            f"Create game-maker.yaml or specify path with --config"
        )
    set_config(cfg)

    print_llm_config(cfg)

    output_path = Path(output)
    db_path = str(output_path / ".game-maker" / "checkpoint.db")

    if not Path(db_path).exists():
        console.print(f"[red]Checkpoint not found: {db_path}[/red]")
        raise click.Abort()

    from game_maker.graph.checkpoint import create_sqlite_saver
    from game_maker.graph.pipeline import compile_pipeline

    checkpointer = create_sqlite_saver(db_path)
    app = compile_pipeline(checkpointer=checkpointer)

    config_dict = {"configurable": {"thread_id": thread}}
    state = app.get_state(config_dict)

    if not state or not state.values:
        console.print(f"[red]No state found for thread: {thread}[/red]")
        raise click.Abort()

    console.print(f"[green]\u25b6 Resuming pipeline from thread: {thread}[/green]\n")

    current_values = state.values
    completed = set()

    # Mark already completed phases
    for pn, pl, an, dk, _ in PHASE_ORDER:
        if dk and current_values.get(dk):
            completed.add(an)

    while True:
        current_phase = current_values.get("current_phase", "")
        agent_name = None
        phase_num = None
        phase_label = None
        doc_key = None

        for pn, pl, an, dk, _ in PHASE_ORDER:
            if pn == current_phase:
                agent_name = an
                phase_num = pn
                phase_label = pl
                doc_key = dk
                break

        if not agent_name or agent_name in completed:
            if len(completed) >= len(PHASE_ORDER):
                break
            _, next_label, _ = _find_next_phase(completed)
            current_values = _invoke_with_status(app, None, config_dict, next_label)
            continue

        completed.add(agent_name)

        # Cross-reference check has special display
        if agent_name == "cross_reference":
            _print_xref_panel(current_values)
            _print_progress(current_values)
            action = _prompt_action()
            if action == "quit":
                console.print("\n[yellow]\u23f8 Pipeline paused.[/yellow]")
                console.print(f"[bold]Resume with:[/bold]")
                console.print(f"  game-maker resume --thread {thread} --output {output}")
                return
            elif action == "skip":
                console.print("[dim]\u23ed Skipped[/dim]")
            else:
                console.print("[green]\u2713 Approved[/green]")
            _, next_label, _ = _find_next_phase(completed)
            current_values = _invoke_with_status(app, None, config_dict, next_label)
            continue

        _print_review_panel(agent_name, phase_num, phase_label, doc_key,
                            current_values, cfg, output_path)
        _print_progress(current_values)

        # Format check phases: special interaction
        if agent_name.endswith("_format_check"):
            format_issues = current_values.get("format_issues", [])
            if format_issues:
                retry_count = current_values.get("format_retry_count", 0)
                console.print(
                    f"\n  [bold yellow]\u26a0  Format check failed after {retry_count} auto-retries[/bold yellow]\n"
                    "  [1] Continue (accept with issues)   [2] Quit"
                )
                choice = click.prompt("  Choose", type=click.IntRange(1, 2), default=1)
                if choice == 2:
                    console.print("\n[yellow]\u23f8 Pipeline paused.[/yellow]")
                    console.print(f"[bold]Resume with:[/bold]")
                    console.print(f"  game-maker resume --thread {thread} --output {output}")
                    return
                console.print("[dim]\u23ed Continuing with format issues...[/dim]")
            else:
                console.print("\n  [bold green]\u2705 Format check passed[/bold green]")
                action = _prompt_action()
                if action == "quit":
                    console.print("\n[yellow]\u23f8 Pipeline paused.[/yellow]")
                    console.print(f"[bold]Resume with:[/bold]")
                    console.print(f"  game-maker resume --thread {thread} --output {output}")
                    return
                elif action == "skip":
                    console.print("[dim]\u23ed Skipped[/dim]")
                else:
                    console.print("[green]\u2713 Approved[/green]")

            _, next_label, _ = _find_next_phase(completed)
            current_values = _invoke_with_status(app, None, config_dict, next_label)
            continue

        action = _prompt_action()

        if action == "quit":
            console.print("\n[yellow]\u23f8 Pipeline paused.[/yellow]")
            console.print(f"[bold]Resume with:[/bold]")
            console.print(f"  game-maker resume --thread {thread} --output {output}")
            return
        elif action == "edit":
            console.print("[dim]\u270f Edited — re-using edited output[/dim]")
            filename = None
            for pn, pl, an, dk, fn in PHASE_ORDER:
                if an == agent_name and fn:
                    filename = fn
                    break
            if filename:
                doc_path = output_path / "docs" / "build" / filename
                if doc_path.exists():
                    import subprocess, os
                    editor = os.environ.get("EDITOR", "notepad" if os.name == "nt" else "nano")
                    console.print(f"[yellow]\u270f Opening editor for {doc_path}...[/yellow]")
                    subprocess.run([editor, str(doc_path)])
                    edited = doc_path.read_text(encoding="utf-8")
                    if doc_key:
                        app.update_state(config_dict, {doc_key: edited}, as_node=agent_name)
                        current_values = app.get_state(config_dict).values
        elif action == "retry":
            console.print("[yellow]\u21bb Retrying current phase...[/yellow]")
            if doc_key:
                app.update_state(config_dict, {doc_key: None}, as_node=agent_name)
            current_values = _invoke_with_status(app, None, config_dict, phase_label)
            completed.discard(agent_name)
            continue
        elif action == "skip":
            console.print("[dim]\u23ed Skipped[/dim]")
        else:
            console.print("[green]\u2713 Approved[/green]")

        _, next_label, _ = _find_next_phase(completed)
        current_values = _invoke_with_status(app, None, config_dict, next_label)

    _print_result(current_values)


# ─── run ────────────────────────────────────────────────────────────────────

@cli.command()
@click.argument("agent_name")
@click.option("--concept", "-c", default="", help="Game concept description")
@click.option("--output", "-o", default=".", help="Output directory")
@click.option("--config", "-cfg", default="game-maker.yaml", help="Config file path")
def run(agent_name, concept, output, config):
    """Run a single agent."""
    config_path = Path(config)
    try:
        cfg = load_config(config_path)
    except FileNotFoundError:
        raise click.ClickException(
            f"Config file not found: {config_path}\n"
            f"Create game-maker.yaml or specify path with --config"
        )
    set_config(cfg)

    from game_maker.agents import get_agent
    from game_maker.utils.llm import get_llm

    llm = get_llm(cfg, agent_name=agent_name)
    agent_cls = get_agent(agent_name)
    agent = agent_cls(llm=llm)

    state = {
        "game_concept": concept,
        "output_dir": output,
        "errors": [],
        "generated_files": {},
    }

    console.print(f"[bold green]\u25b6 Running agent: {agent_name} (model: {cfg.get_model_for(agent_name)})[/bold green]")
    result = agent.run(state)
    console.print(f"[green]\u2705 Agent completed. Output key: {agent.output_key}[/green]")


# ─── Helpers ────────────────────────────────────────────────────────────────

def _infer_game_name(concept: str) -> str:
    words = concept.lower().split()[:3]
    return "-".join(words)


def _display_doc_summary(doc: str, max_lines: int = 20):
    if not doc:
        return
    lines = doc.strip().split("\n")
    summary = "\n".join(lines[:max_lines])
    if len(lines) > max_lines:
        summary += f"\n... ({len(lines)} lines total)"
    console.print(Panel(summary, border_style="dim"))


def _print_result(state: dict):
    if state is None:
        console.print("[yellow]Pipeline completed (no state returned)[/yellow]")
        return

    errors = state.get("errors", [])
    warnings = state.get("warnings", [])
    files = state.get("generated_files", {})

    console.print()

    if errors:
        console.print("[bold red]Errors:[/bold red]")
        for e in errors:
            console.print(f"  [red]- {e}[/red]")

    if warnings:
        console.print("[bold yellow]Warnings:[/bold yellow]")
        for w in warnings:
            console.print(f"  [yellow]- {w}[/yellow]")

    if files:
        console.print("[bold green]Generated files:[/bold green]")
        for name, path in files.items():
            console.print(f"  [green]- {name}: {path}[/green]")

    if not errors and not files and not warnings:
        console.print("[yellow]Pipeline completed.[/yellow]")

    _print_progress(state)
    console.print("[bold green]\u2714 Pipeline finished.[/bold green]")


if __name__ == "__main__":
    cli()
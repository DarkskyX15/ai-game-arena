"""LangGraph node functions for each pipeline step."""

from game_maker.graph.state import GameState, PHASES


def _run_design_agent(state: dict, agent_name: str) -> dict:
    from game_maker.agents import get_agent
    from game_maker.config import get_config
    from game_maker.utils.llm import get_llm

    config = get_config()
    llm = get_llm(config, agent_name=agent_name)
    agent = get_agent(agent_name)(llm=llm)
    return agent.run(state)


def _format_check_node(state: dict, file_prefix: str = "") -> dict:
    from game_maker.agents.format_checker import FormatCheckAgent
    from game_maker.config import get_config
    from game_maker.utils.llm import get_llm
    from game_maker.utils.io import write_code
    import json

    raw_output = state.get("codegen_raw_output", "")
    expected_files = state.get("format_expected_files", [])
    agent_name = state.get("format_agent_name", "")

    if not raw_output:
        return {
            "format_issues": ["代码生成输出为空"],
            "format_retry_count": state.get("format_retry_count", 0) + 1,
        }

    config = get_config()
    llm = get_llm(config, agent_name="format_check")
    checker = FormatCheckAgent()
    check_result = checker.check(raw_output, expected_files, llm=llm)

    if check_result.get("is_valid") and check_result.get("extracted_files"):
        output_dir = state.get("output_dir", ".")
        written = {}
        for filename, content in check_result["extracted_files"].items():
            if filename.endswith(".json"):
                try:
                    parsed = json.loads(content)
                    content = json.dumps(parsed, indent=4, ensure_ascii=False)
                except json.JSONDecodeError:
                    pass
            if file_prefix:
                path = write_code(output_dir, f"{file_prefix}/{filename}", content)
            else:
                path = write_code(output_dir, filename, content)
            written[filename] = str(path)
        return {
            "generated_files": {**state.get("generated_files", {}), **written},
            "format_issues": [],
            "format_raw_output": "",
            "format_retry_count": 0,
            "codegen_raw_output": "",
        }
    else:
        issues = check_result.get("issues", ["格式检查未通过"])
        return {
            "format_issues": issues,
            "format_raw_output": raw_output,
            "format_retry_count": state.get("format_retry_count", 0) + 1,
        }


def _route_after_format_check(state: dict) -> str:
    issues = state.get("format_issues", [])
    retry_count = state.get("format_retry_count", 0)
    if issues and retry_count < 2:
        return "retry"
    return "next"


def game_rule_node(state: dict) -> dict:
    result = _run_design_agent(state, "game_rule")
    result["current_phase"] = PHASES["game_rule"]
    return result


def game_logic_node(state: dict) -> dict:
    result = _run_design_agent(state, "game_logic")
    result["current_phase"] = PHASES["game_logic"]
    return result


def game_state_node(state: dict) -> dict:
    result = _run_design_agent(state, "game_state")
    result["current_phase"] = PHASES["game_state"]
    return result


def game_events_node(state: dict) -> dict:
    result = _run_design_agent(state, "game_events")
    result["current_phase"] = PHASES["game_events"]
    return result


def server_design_node(state: dict) -> dict:
    result = _run_design_agent(state, "server_design")
    result["current_phase"] = PHASES["server_design"]
    return result


def renderer_design_node(state: dict) -> dict:
    result = _run_design_agent(state, "renderer_design")
    result["current_phase"] = PHASES["renderer_design"]
    return result


def visualizer_design_node(state: dict) -> dict:
    result = _run_design_agent(state, "visualizer_design")
    result["current_phase"] = PHASES["visualizer_design"]
    return result


def cross_reference_node(state: dict) -> dict:
    from pathlib import Path
    from game_maker.validators.cross_reference import CrossReferenceValidator, XrefAutoFixer
    from game_maker.config import get_config
    from game_maker.utils.llm import get_llm
    from game_maker.graph.state import DOC_FILENAMES

    docs_dir = Path(state.get("output_dir", ".")) / "docs" / "build"
    validator = CrossReferenceValidator(docs_dir)
    errors, warnings = validator.validate_all()

    result: dict = {}
    fix_log: list[str] = []

    if errors or warnings:
        config = get_config()
        max_iterations = config.xref_max_fix_iterations

        if max_iterations > 0:
            from rich.live import Live
            from rich.table import Table
            from rich.console import Console

            console = Console()
            table = Table(title="\u2699 Cross-Reference Auto-Fix", min_width=60)
            table.add_column("Round", style="cyan", width=6)
            table.add_column("Errors", style="red", width=8)
            table.add_column("Warnings", style="yellow", width=10)
            table.add_column("Status", style="dim")

            def update_table(info: dict):
                it = info["iteration"]
                mt = info["max_iterations"]
                eb = info["errors_before"]
                wb = info["warnings_before"]
                ea = info["errors_after"]
                wa = info["warnings_after"]
                status = info["status"]
                fixed = info.get("fixed_docs", [])

                if status == "llm_fixing":
                    total = eb + wb
                    table.add_row(
                        f"{it}/{mt}",
                        str(eb), str(wb),
                        f"[bold cyan]LLM fixing {total} issue(s)...[/bold cyan]",
                    )
                elif status == "llm_empty":
                    table.add_row(
                        f"{it}/{mt}",
                        f"{eb}\u2192{ea}", f"{wb}\u2192{wa}",
                        "[red]LLM returned empty, stopping[/red]",
                    )
                elif status == "done":
                    table.add_row(
                        f"{it}/{mt}",
                        f"{eb}\u2192[green]0[/green]",
                        f"{wb}\u2192[green]0[/green]",
                        f"[green]Resolved: {', '.join(fixed)}[/green]",
                    )
                elif status == "partial":
                    table.add_row(
                        f"{it}/{mt}",
                        f"{eb}\u2192{ea}", f"{wb}\u2192{wa}",
                        f"Fixed: {', '.join(fixed)}; [dim]{ea+wa} remain[/dim]",
                    )
                elif status == "all_resolved":
                    table.add_row(
                        f"{it}/{mt}", "[green]0[/green]", "[green]0[/green]",
                        "[green]\u2713 All resolved[/green]",
                    )

            llm = get_llm(config, agent_name="cross_reference")
            fixer = XrefAutoFixer(llm=llm, max_iterations=max_iterations)

            with Live(table, console=console, refresh_per_second=8, vertical_overflow="visible"):
                fixed_docs, errors, warnings, fix_log = fixer.fix(
                    validator._docs, errors, warnings,
                    progress_callback=update_table,
                )

            for doc_key_name, filename in DOC_FILENAMES.items():
                if doc_key_name in fixed_docs:
                    doc_path = docs_dir / filename
                    doc_path.parent.mkdir(parents=True, exist_ok=True)
                    doc_path.write_text(fixed_docs[doc_key_name], encoding="utf-8")
                    result_key = f"{doc_key_name}_doc"
                    result[result_key] = fixed_docs[doc_key_name]
                else:
                    disk_key = filename.replace(".md", "")
                    if disk_key in fixed_docs:
                        doc_path = docs_dir / filename
                        doc_path.parent.mkdir(parents=True, exist_ok=True)
                        doc_path.write_text(fixed_docs[disk_key], encoding="utf-8")

        result["xref_fix_log"] = fix_log

    if errors:
        result["errors"] = state.get("errors", []) + [
            f"[XREF] {e}" for e in errors
        ]
    if warnings:
        result["warnings"] = state.get("warnings", []) + [
            f"[XREF] {w}" for w in warnings
        ]
    result["current_phase"] = "3.x"
    return result


def server_codegen_node(state: dict) -> dict:
    is_retry = state.get("format_agent_name") == "server_codegen"
    result = _run_design_agent(state, "server_codegen")
    result["current_phase"] = PHASES["server_codegen"]
    if not is_retry:
        result["format_retry_count"] = 0
    return result


def renderer_codegen_node(state: dict) -> dict:
    is_retry = state.get("format_agent_name") == "renderer_codegen"
    result = _run_design_agent(state, "renderer_codegen")
    result["current_phase"] = PHASES["renderer_codegen"]
    if not is_retry:
        result["format_retry_count"] = 0
    return result


def visualizer_codegen_node(state: dict) -> dict:
    is_retry = state.get("format_agent_name") == "visualizer_codegen"
    result = _run_design_agent(state, "visualizer_codegen")
    result["current_phase"] = PHASES["visualizer_codegen"]
    if not is_retry:
        result["format_retry_count"] = 0
    return result


def config_codegen_node(state: dict) -> dict:
    is_retry = state.get("format_agent_name") == "config_codegen"
    result = _run_design_agent(state, "config_codegen")
    result["current_phase"] = PHASES["config_codegen"]
    if not is_retry:
        result["format_retry_count"] = 0
    return result


def server_format_check_node(state: dict) -> dict:
    result = _format_check_node(state, file_prefix="")
    result["current_phase"] = PHASES["server_format_check"]
    return result


def renderer_format_check_node(state: dict) -> dict:
    result = _format_check_node(state, file_prefix="renderer")
    result["current_phase"] = PHASES["renderer_format_check"]
    return result


def visualizer_format_check_node(state: dict) -> dict:
    module_name = state.get("module_name", "game")
    file_prefix = f"{module_name}-visualizer/src"
    result = _format_check_node(state, file_prefix=file_prefix)
    result["current_phase"] = PHASES["visualizer_format_check"]
    return result


def config_format_check_node(state: dict) -> dict:
    result = _format_check_node(state, file_prefix="")
    result["current_phase"] = PHASES["config_format_check"]
    return result


def dev_server_test_node(state: dict) -> dict:
    if not state.get("run_dev_test", False):
        return {"current_phase": ""}
    return {"current_phase": PHASES["dev_server_test"]}
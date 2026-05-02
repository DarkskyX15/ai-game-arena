# Prompt Templates

This directory contains prompt template files used by each agent.

Templates are organized as:
- Design document templates (Phase 1-3): Markdown files with `{placeholder}` variables
- Code generation templates (Phase 4): Markdown files in `code_gen/` subdirectory

Templates are loaded at runtime by `game_maker/utils/reference.py` and combined with:
1. System prompt (hardcoded in each Agent class)
2. Cookbook guidance (loaded from `docs/cookbook/`)
3. Reference example (loaded from `build-module/guess-number/`)
4. Pipeline context (from previous agent outputs)
5. User input (game concept description)
"""Expected output files per codegen agent. Used by format check nodes."""

CODEGEN_EXPECTED_FILES = {
    "server_codegen": ["types.py", "state.py", "game.py", "__init__.py"],
    "renderer_codegen": ["__init__.py", "renderer.py"],
    "visualizer_codegen": ["visualizer.ts"],
    "config_codegen": ["game.json"],
}

"""Multi-file code output parser for code generation agents."""

import re


def parse_multi_file_output(raw: str) -> dict[str, str]:
    """Parse LLM output to extract multiple files with their filenames.

    Supports various output formats:
    1. ```python\n# filename: xxx.py\n...```
    2. ```python\n# xxx.py\n...``` (without "filename:" prefix)
    3. ### xxx.py\n```python\n...```
    4. **xxx.py**\n```python\n...```
    5. ```python\n// filename: xxx.ts\n...``` (TypeScript comment)
    6. ```typescript\n// filename: xxx.ts\n...```
    """
    files = {}

    # Pattern 1: ```python\n# filename: xxx.py\n...```
    for match in re.finditer(
        r"```(?:python|typescript|ts|javascript)\s*\n#\s*filename:\s*(\S+?\.\w+)\s*\n(.*?)```",
        raw, re.DOTALL,
    ):
        files[match.group(1)] = match.group(2)

    if files:
        return files

    # Pattern 2: ### xxx.py\n```python\n...```
    for match in re.finditer(
        r"###\s*(\S+?\.\w+)\s*\n```(?:python|typescript|ts|javascript)\s*\n(.*?)```",
        raw, re.DOTALL,
    ):
        files[match.group(1)] = match.group(2)

    if files:
        return files

    # Pattern 3: **xxx.py**\n```python\n...```
    for match in re.finditer(
        r"\*\*(\S+?\.\w+)\*\*\s*\n```(?:python|typescript|ts|javascript|json)\s*\n(.*?)```",
        raw, re.DOTALL,
    ):
        files[match.group(1)] = match.group(2)

    if files:
        return files

    # Pattern 4: ```python\n# xxx.py\n...``` (comment with just filename, no "filename:")
    for match in re.finditer(
        r"```(?:python|typescript|ts|javascript)\s*\n#\s*(\w+\.\w+)\s*\n(.*?)```",
        raw, re.DOTALL,
    ):
        files[match.group(1)] = match.group(2)

    if files:
        return files

    # Pattern 5: ```typescript\n// filename: xxx.ts\n...``` (TS/JS comment style)
    for match in re.finditer(
        r"```(?:typescript|ts|javascript)\s*\n//\s*(?:filename:\s*)?(\S+?\.\w+)\s*\n(.*?)```",
        raw, re.DOTALL,
    ):
        files[match.group(1)] = match.group(2)

    if files:
        return files

    # Pattern 6: # filename: xxx.py\n```python\n...``` (filename before code block)
    for match in re.finditer(
        r"#\s*filename:\s*(\S+?\.\w+)\s*\n```(?:python|typescript|ts|javascript|json)\s*\n(.*?)```",
        raw, re.DOTALL,
    ):
        files[match.group(1)] = match.group(2)

    if files:
        return files

    # Fallback: single code block as game.py
    all_blocks = re.findall(r"```\w*\s*\n(.*?)```", raw, re.DOTALL)
    if all_blocks:
        files["game.py"] = all_blocks[0]

    return files


def parse_game_json_output(raw: str) -> dict:
    """Extract game.json from LLM output."""
    import json
    json_match = re.search(r"```json\s*\n(.*?)```", raw, re.DOTALL)
    if json_match:
        try:
            return json.loads(json_match.group(1))
        except json.JSONDecodeError:
            pass
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {}
"""Context extraction utilities - produce summary versions of design docs."""

import re


def split_sections(doc: str) -> dict[str, str]:
    sections = {}
    current_title = ""
    current_content: list[str] = []
    for line in doc.split("\n"):
        if line.startswith("## ") or line.startswith("### "):
            if current_title:
                sections[current_title] = "\n".join(current_content)
            current_title = line.lstrip("#").strip()
            current_content = []
        else:
            current_content.append(line)
    if current_title:
        sections[current_title] = "\n".join(current_content)
    return sections


def extract_game_rule_summary(doc: str) -> str:
    sections = split_sections(doc)
    result = []
    priority = ["游戏目标", "参与人数", "游戏结束与胜利条件", "胜利条件", "可配置项"]
    for title in priority:
        for sec_title, content in sections.items():
            if title in sec_title or sec_title in title:
                paragraphs = content.strip().split("\n\n")[:3]
                result.append(f"### {sec_title}\n" + "\n\n".join(paragraphs))
                break
    return "\n\n".join(result)


def extract_action_table(doc: str) -> str:
    tables = _extract_markdown_tables(doc)
    for table in tables:
        if "动作名称" in table or "触发方式" in table:
            return table
    return _find_table_with_headers(doc, ["动作名称"])


def extract_state_structure(doc: str) -> str:
    blocks = re.findall(r"```(?:python|json)\n(.*?)```", doc, re.DOTALL)
    if blocks:
        return "\n\n".join(blocks)
    sections = split_sections(doc)
    for title in ["完整状态结构", "状态结构", "状态设计"]:
        for sec_title, content in sections.items():
            if title in sec_title:
                return "\n\n".join(content.strip().split("\n\n")[:5])
    return doc[:2000]


def extract_event_list_table(doc: str) -> str:
    return _find_table_with_headers(doc, ["事件名称", "方向"])


def extract_server_event_table(doc: str) -> str:
    result_parts = []
    sections = split_sections(doc)
    for title in ["on_game_event", "事件处理", "事件处理表"]:
        for sec_title, content in sections.items():
            if any(kw in sec_title for kw in [title]):
                tables = _extract_markdown_tables(content)
                for table in tables:
                    if "事件类型" in table or "处理方法" in table:
                        result_parts.append(table)
                        break
                break
    for title in ["setup", "配置"]:
        for sec_title, content in sections.items():
            if title in sec_title.lower():
                result_parts.append(
                    f"### Setup 方法\n" + "\n\n".join(content.strip().split("\n\n")[:3])
                )
                break
    return "\n\n".join(result_parts)


def extract_renderer_client_events(doc: str) -> str:
    result_parts = []
    tables = _extract_markdown_tables(doc)
    for table in tables:
        if "事件名称" in table and "传递方向" in table:
            result_parts.append(table)
            break
    sections = split_sections(doc)
    for title, content in sections.items():
        if "文本模板" in title or "自然语言" in title:
            result_parts.append(content[:1500])
            break
    return "\n\n".join(result_parts)


def extract_config_summary(doc: str) -> str:
    sections = split_sections(doc)
    for title, content in sections.items():
        if "配置" in title and "可" in title:
            return content.strip()
    tables = _extract_markdown_tables(doc)
    for table in tables:
        if "参数" in table or "配置" in table or "默认值" in table:
            return table
    return ""


EXTRACTORS = {
    "game_rule_summary": extract_game_rule_summary,
    "action_table": extract_action_table,
    "state_structure": extract_state_structure,
    "event_list_table": extract_event_list_table,
    "server_event_table": extract_server_event_table,
    "renderer_client_events": extract_renderer_client_events,
    "config_summary": extract_config_summary,
}


def extract_context(doc: str, extractor_name: str) -> str:
    extractor = EXTRACTORS.get(extractor_name)
    if extractor:
        return extractor(doc)
    return doc


def _extract_markdown_tables(text: str) -> list[str]:
    tables = []
    lines = text.split("\n")
    current: list[str] = []
    in_table = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("|") and "|" in stripped[1:]:
            in_table = True
            current.append(line)
        else:
            if in_table and current:
                tables.append("\n".join(current))
                current = []
            in_table = False
    if current:
        tables.append("\n".join(current))
    return tables


def _find_table_with_headers(doc: str, headers: list[str]) -> str:
    tables = _extract_markdown_tables(doc)
    for table in tables:
        if all(h in table for h in headers):
            return table
    if tables:
        return max(tables, key=len)
    return "(未找到相关表格)"
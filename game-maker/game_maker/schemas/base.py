"""Base schema validator with common validation logic."""

import re
from dataclasses import dataclass, field


@dataclass
class SchemaValidator:
    required_sections: list[str] = field(default_factory=list)
    required_table_headers: list[str] = field(default_factory=list)
    required_table_headers_any: list[list[str]] = field(default_factory=list)
    required_code_blocks: bool = False
    required_keywords: list[str] = field(default_factory=list)

    def validate(self, doc: str) -> tuple[bool, list[str]]:
        errors = []

        for section in self.required_sections:
            if not self._find_section(doc, section):
                errors.append(f"缺失必要章节: {section}")

        if self.required_table_headers:
            tables = self._extract_tables(doc)
            found = False
            for table in tables:
                if all(h in table for h in self.required_table_headers):
                    found = True
                    break
            if not found:
                errors.append(f"缺失必要表格列: {', '.join(self.required_table_headers)}")

        if self.required_table_headers_any:
            tables = self._extract_tables(doc)
            any_match = False
            for table in tables:
                for group in self.required_table_headers_any:
                    if all(h in table for h in group):
                        any_match = True
                        break
            if not any_match:
                errors.append("未找到满足要求的表格")

        if self.required_code_blocks:
            if not re.search(r"```(?:python|json)", doc):
                errors.append("缺失必要的代码块 (python/json)")

        for keyword in self.required_keywords:
            if keyword not in doc:
                errors.append(f"缺失必要关键词: {keyword}")

        return len(errors) == 0, errors

    @staticmethod
    def _find_section(doc: str, title: str) -> bool:
        for line in doc.split("\n"):
            if line.startswith("##") or line.startswith("###"):
                sec = line.lstrip("#").strip()
                if title in sec or sec in title:
                    return True
        return False

    @staticmethod
    def _extract_tables(doc: str) -> list[str]:
        tables = []
        lines = doc.split("\n")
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
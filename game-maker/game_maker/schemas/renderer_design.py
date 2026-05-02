"""Renderer Design document schema validator."""

from game_maker.schemas.base import SchemaValidator


class RendererDesignSchema:
    required_sections = ["客户端事件设计", "文本模板"]
    required_table_headers = ["事件名称", "传递方向"]
    required_table_headers_any: list[list[str]] = []
    required_code_blocks = False
    required_keywords = ["RendererBase"]

    @classmethod
    def validate(cls, doc: str) -> tuple[bool, list[str]]:
        validator = SchemaValidator(
            required_sections=cls.required_sections,
            required_table_headers=cls.required_table_headers,
            required_table_headers_any=cls.required_table_headers_any,
            required_code_blocks=cls.required_code_blocks,
            required_keywords=cls.required_keywords,
        )
        return validator.validate(doc)
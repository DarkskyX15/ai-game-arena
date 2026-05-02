"""Visualizer Design document schema validator."""

from game_maker.schemas.base import SchemaValidator


class VisualizerDesignSchema:
    required_sections = ["类结构"]
    required_table_headers: list[str] = []
    required_table_headers_any = [
        ["事件类型", "处理方法"],
        ["操作", "触发方式"],
    ]
    required_code_blocks = False
    required_keywords = ["Visualizer"]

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
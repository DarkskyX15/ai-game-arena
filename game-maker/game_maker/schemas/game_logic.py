"""Game Logic document schema validator."""

from game_maker.schemas.base import SchemaValidator


class GameLogicSchema:
    required_sections = ["游戏流程", "状态机"]
    required_table_headers = ["动作名称", "触发方式"]
    required_table_headers_any: list[list[str]] = []
    required_code_blocks = False
    required_keywords: list[str] = []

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
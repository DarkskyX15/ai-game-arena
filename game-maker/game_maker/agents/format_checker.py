"""LLM-based format checker for code generation output."""

import json
import re

from langchain_core.prompts import (
    ChatPromptTemplate,
    SystemMessagePromptTemplate,
    HumanMessagePromptTemplate,
)
from langchain_core.output_parsers import JsonOutputParser
from langchain_openai import ChatOpenAI

from game_maker.config import get_config
from game_maker.utils.llm import get_llm


FORMAT_CHECK_SYSTEM = """你是一个代码格式检查器。你的任务是检查 AI 生成的代码输出是否满足格式要求，并从中提取出每个文件的文件名和内容。

## 检查要求

1. **文件拆分**：代码是否按文件拆分，每个代码块都有明确的文件名标注
2. **完整性**：所有期望的文件是否都存在；每个文件内容是否完整（有完整的类定义、导入语句等，没有截断）
3. **一致性**：文件名与内容是否匹配（如 __init__.py 应包含导出语句，不是空文件）
4. **可解析性**：代码是否是有效的 Python/TypeScript/JSON

## 输出格式

你必须输出一个 JSON 对象，严格遵循以下结构：

```json
{
  "is_valid": true 或 false,
  "issues": ["问题描述1", "问题描述2"],
  "extracted_files": {
    "文件名.后缀": "该文件的完整代码内容"
  }
}
```

重要规则：
- `extracted_files` 中每个文件的代码内容必须是**完整的**，包含所有导入、类定义、函数实现
- 如果代码块中有 `...` 或 `# ...` 表示省略，这是不完整的，应标记为问题
- 如果原始输出中同一个文件出现多次，取最完整的版本
- 如果无法提取任何文件，`extracted_files` 为空对象 `{{ '{}' }}`"""


class FormatCheckAgent:
    """LLM-based format checker that extracts files and validates structure."""

    agent_name = "format_check"

    def check(self, raw_output: str, expected_files: list[str], llm: ChatOpenAI = None) -> dict:
        """Check format and extract files from raw LLM output.

        Returns:
            dict with keys:
                is_valid: bool
                issues: list[str]
                extracted_files: dict[str, str]  (filename -> content)
        """
        if llm is None:
            llm = get_llm(get_config(), agent_name="format_check")

        system_msg = SystemMessagePromptTemplate.from_template(
            FORMAT_CHECK_SYSTEM, template_format="jinja2"
        )
        human_msg = HumanMessagePromptTemplate.from_template(
            "期望文件列表：{{ expected_files }}\n\n原始输出：\n{{ raw_output }}",
            template_format="jinja2",
        )
        chain = ChatPromptTemplate.from_messages([system_msg, human_msg]) | llm | JsonOutputParser()

        try:
            result = chain.invoke({
                "expected_files": ", ".join(expected_files),
                "raw_output": raw_output,
            })
        except Exception:
            result = {
                "is_valid": False,
                "issues": ["格式检查 LLM 调用失败，无法解析输出"],
                "extracted_files": {},
            }

        if "is_valid" not in result:
            result["is_valid"] = False
        if "issues" not in result:
            result["issues"] = ["格式检查返回结果缺少 issues 字段"]
        if "extracted_files" not in result:
            result["extracted_files"] = {}

        return result
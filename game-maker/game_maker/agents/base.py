"""Base agent abstract class for all pipeline agents."""

from abc import ABC, abstractmethod
from pathlib import Path

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from game_maker.graph.state import DOC_FILENAMES, DOC_OUTPUT_KEYS
from game_maker.utils.io import write_doc, write_code


_AGENT_REGISTRY: dict[str, type] = {}


def _register(cls):
    """Decorator to register an agent class by agent_name."""
    _AGENT_REGISTRY[cls.agent_name] = cls
    return cls


class BaseAgent(ABC):
    output_key: str = ""
    output_filename: str = ""
    max_retries: int = 2

    def __init__(self, llm: ChatOpenAI):
        self.llm = llm

    @abstractmethod
    def get_system_prompt(self) -> str:
        pass

    @abstractmethod
    def get_prompt_template(self) -> ChatPromptTemplate:
        pass

    @abstractmethod
    def format_inputs(self, state: dict) -> dict:
        pass

    def build_chain(self):
        return self.get_prompt_template() | self.llm | StrOutputParser()

    def validate_structure(self, output: str) -> tuple[bool, list[str]]:
        return True, []

    def save(self, output: str, state: dict) -> Path:
        output_dir = state.get("output_dir", ".")
        filename = self.output_filename
        if filename.endswith(".md"):
            return write_doc(output_dir, filename, output)
        else:
            return write_code(output_dir, filename, output)

    def run(self, state: dict) -> dict:
        inputs = self.format_inputs(state)
        chain = self.build_chain()

        last_errors: list[str] = []
        output = ""

        for attempt in range(self.max_retries + 1):
            if last_errors:
                inputs["validation_errors"] = (
                    "上一次生成的文档有以下问题，请修正：\n"
                    + "\n".join(f"- {e}" for e in last_errors)
                )
            else:
                inputs["validation_errors"] = ""

            output = chain.invoke(inputs)
            valid, errors = self.validate_structure(output)
            if valid:
                self.save(output, state)
                return {self.output_key: output}

            last_errors = errors

        self.save(output, state)
        all_errors = state.get("errors", []) + [
            f"{self.output_key}: 校验未通过 - {'; '.join(last_errors)}"
        ]
        return {self.output_key: output, "errors": all_errors}


class DesignAgent(BaseAgent):
    def __init__(self, llm: ChatOpenAI, agent_name: str = None):
        super().__init__(llm=llm)
        if agent_name is not None:
            self.agent_name = agent_name
        self.output_key = DOC_OUTPUT_KEYS[self.agent_name]
        self.output_filename = DOC_FILENAMES[self.agent_name]

    def get_prompt_template(self) -> ChatPromptTemplate:
        from game_maker.prompts.loader import load_prompt_template
        return load_prompt_template(self.agent_name)
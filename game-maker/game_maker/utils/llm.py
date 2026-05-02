"""LLM utility functions."""

from langchain_openai import ChatOpenAI
from game_maker.config import MakerConfig


def get_llm(config: MakerConfig, agent_name: str = None) -> ChatOpenAI:
    model = config.get_model_for(agent_name)
    temperature = config.get_temperature_for(agent_name)
    api_key = config.get_api_key_for(agent_name)
    base_url = config.get_base_url_for(agent_name)

    kwargs = {
        "model": model,
        "temperature": temperature,
    }
    if api_key:
        kwargs["api_key"] = api_key
    if base_url:
        kwargs["base_url"] = base_url

    return ChatOpenAI(**kwargs)
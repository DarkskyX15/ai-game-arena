"""Global configuration for Game Maker."""

from __future__ import annotations

import os
import re
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import yaml

logger = logging.getLogger(__name__)


@dataclass
class LLMProvider:
    base_url: str
    api_key: Optional[str] = None


@dataclass
class AgentModelConfig:
    provider: str
    model: str
    temperature: Optional[float] = None


_DEFAULT_PROJECT_ROOT = Path(__file__).parent.parent.parent

AGENT_NAMES = [
    "game_rule", "game_logic", "game_state", "game_events",
    "server_design", "renderer_design", "visualizer_design",
    "cross_reference",
    "server_codegen", "renderer_codegen", "visualizer_codegen", "config_codegen",
    "format_check",
]


@dataclass
class MakerConfig:
    project_root: Path = field(default_factory=lambda: _DEFAULT_PROJECT_ROOT)
    checkpoint_dir: str = ".game-maker"
    max_retries: int = 2
    xref_max_fix_iterations: int = 3

    llm_providers: dict[str, LLMProvider] = field(default_factory=dict)
    llm_default_provider: str = ""
    llm_default_model: str = "gpt-4o"
    llm_temperature: float = 0.3
    agent_models: dict[str, AgentModelConfig] = field(default_factory=dict)

    @property
    def cookbook_dir(self) -> Path:
        return self.project_root / "docs" / "cookbook"

    @property
    def reference_dir(self) -> Path:
        return self.project_root / "build-module" / "guess-number" / "docs" / "build"

    @property
    def reference_code_dir(self) -> Path:
        return self.project_root / "build-module" / "guess-number"

    @property
    def bricks_dir(self) -> Path:
        return self.project_root / "python-package" / "aiga-bricks" / "aiga_bricks"

    @property
    def tech_spec_paths(self) -> dict[str, Path]:
        return {
            "game_interface": self.bricks_dir / "game_interface.py",
            "renderer_base": self.bricks_dir / "renderer_base.py",
            "game_config_spec": self.project_root / "docs" / "shared" / "game-config.md",
        }

    def get_provider_for(self, agent_name: Optional[str] = None) -> LLMProvider:
        if agent_name and agent_name in self.agent_models:
            provider_name = self.agent_models[agent_name].provider
        else:
            provider_name = self.llm_default_provider
        provider = self.llm_providers.get(provider_name)
        if not provider:
            raise ValueError(
                f"Provider '{provider_name}' not defined in config. "
                f"Available providers: {list(self.llm_providers.keys())}"
            )
        return provider

    def get_model_for(self, agent_name: Optional[str] = None) -> str:
        if agent_name and agent_name in self.agent_models:
            return self.agent_models[agent_name].model
        return self.llm_default_model

    def get_temperature_for(self, agent_name: Optional[str] = None) -> float:
        if agent_name and agent_name in self.agent_models:
            temp = self.agent_models[agent_name].temperature
            if temp is not None:
                return temp
        return self.llm_temperature

    def get_api_key_for(self, agent_name: Optional[str] = None) -> Optional[str]:
        provider = self.get_provider_for(agent_name)
        return provider.api_key

    def get_base_url_for(self, agent_name: Optional[str] = None) -> Optional[str]:
        provider = self.get_provider_for(agent_name)
        return provider.base_url


_config: Optional[MakerConfig] = None


def get_config() -> MakerConfig:
    global _config
    if _config is None:
        _config = MakerConfig()
    return _config


def set_config(config: MakerConfig) -> None:
    global _config
    _config = config


def _resolve_env_vars(value: str) -> str:
    """Replace ${VAR} patterns with environment variable values."""
    def _replace(m: re.Match) -> str:
        var = m.group(1)
        val = os.environ.get(var)
        if val is None:
            logger.warning(f"Environment variable '{var}' not set, keeping placeholder")
            return m.group(0)
        return val
    return re.sub(r'\$\{(\w+)\}', _replace, value)


def _resolve_env_vars_recursive(obj):
    """Recursively resolve ${VAR} in all string values."""
    if isinstance(obj, str):
        return _resolve_env_vars(obj)
    if isinstance(obj, dict):
        return {k: _resolve_env_vars_recursive(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_resolve_env_vars_recursive(v) for v in obj]
    return obj


def _parse_agent_model(spec) -> AgentModelConfig:
    if isinstance(spec, str):
        if "/" not in spec:
            raise ValueError(
                f"Agent model spec must be 'provider/model', got: {spec}"
            )
        provider, model = spec.split("/", 1)
        return AgentModelConfig(provider=provider, model=model)
    if isinstance(spec, dict):
        return AgentModelConfig(
            provider=spec["provider"],
            model=spec["model"],
            temperature=spec.get("temperature"),
        )
    raise TypeError(f"Agent model spec must be string or dict, got {type(spec)}")


def load_config(path: Path) -> MakerConfig:
    """Load configuration from a YAML file."""
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")

    with open(path, encoding="utf-8") as f:
        raw = yaml.safe_load(f)

    if raw is None:
        raw = {}

    raw = _resolve_env_vars_recursive(raw)

    llm = raw.get("llm", {})

    providers = {}
    for name, p in llm.get("providers", {}).items():
        providers[name] = LLMProvider(
            base_url=p.get("base_url", ""),
            api_key=p.get("api_key"),
        )

    default_spec = llm.get("default", "openai/gpt-4o")
    if "/" in default_spec:
        default_provider, default_model = default_spec.split("/", 1)
    else:
        default_provider = ""
        default_model = default_spec

    agent_models = {}
    for agent, spec in llm.get("agent_models", {}).items():
        agent_models[agent] = _parse_agent_model(spec)

    return MakerConfig(
        llm_providers=providers,
        llm_default_provider=default_provider,
        llm_default_model=default_model,
        llm_temperature=llm.get("temperature", 0.3),
        agent_models=agent_models,
        xref_max_fix_iterations=raw.get("xref_max_fix_iterations", 3),
    )


def print_llm_config(config: MakerConfig) -> None:
    """Print LLM configuration table using rich."""
    from rich.console import Console
    from rich.table import Table

    console = Console()

    table = Table(title="LLM Configuration", show_header=True, header_style="bold")
    table.add_column("Agent", style="cyan")
    table.add_column("Provider")
    table.add_column("Model")
    table.add_column("Temperature")

    for agent in AGENT_NAMES:
        model = config.get_model_for(agent)
        provider = config.get_provider_for(agent)
        temp = config.get_temperature_for(agent)
        provider_name = next(
            (k for k, v in config.llm_providers.items() if v is provider),
            config.llm_default_provider,
        )
        table.add_row(agent, provider_name, model, f"{temp:.1f}")

    console.print(table)

    provider_table = Table(title="Providers", show_header=True, header_style="bold")
    provider_table.add_column("Name", style="cyan")
    provider_table.add_column("Base URL")
    provider_table.add_column("API Key")
    for name, p in config.llm_providers.items():
        key_display = f"***{p.api_key[-4:]}" if p.api_key else "(none)"
        provider_table.add_row(name, p.base_url, key_display)

    console.print(provider_table)
"""项目配置加载与环境变量管理。"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config" / "settings.yaml"


@dataclass
class LLMSettings:
    api_key: str
    base_url: str
    model: str
    temperature: float = 0.1
    streaming: bool = True


@dataclass
class AgentSettings:
    name: str = "Coding Agent"
    max_iterations: int = 25
    recursion_limit: int = 50
    workspace: Path = field(default_factory=lambda: PROJECT_ROOT)


@dataclass
class LangSmithSettings:
    enabled: bool = True
    api_key: str = ""
    project: str = "coding-agent-learning"


@dataclass
class ToolSettings:
    shell_enabled: bool = True
    shell_timeout: int = 30
    blocked_commands: list[str] = field(default_factory=list)
    max_read_lines: int = 500
    max_file_size_kb: int = 512


@dataclass
class Settings:
    llm: LLMSettings
    agent: AgentSettings
    langsmith: LangSmithSettings
    tools: ToolSettings


def _load_yaml_config(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _resolve_workspace(raw: str | None) -> Path:
    workspace = Path(raw or PROJECT_ROOT).expanduser()
    if not workspace.is_absolute():
        workspace = (PROJECT_ROOT / workspace).resolve()
    return workspace


@lru_cache
def get_settings(config_path: str | Path | None = None) -> Settings:
    """加载 .env 与 YAML 配置，环境变量优先。"""
    load_dotenv(PROJECT_ROOT / ".env")

    yaml_config = _load_yaml_config(Path(config_path) if config_path else DEFAULT_CONFIG_PATH)
    agent_cfg = yaml_config.get("agent", {})
    llm_cfg = yaml_config.get("llm", {})
    tools_cfg = yaml_config.get("tools", {})
    langsmith_cfg = yaml_config.get("langsmith", {})

    workspace = _resolve_workspace(os.getenv("AGENT_WORKSPACE"))

    llm = LLMSettings(
        api_key=os.getenv("LLM_API_KEY", ""),
        base_url=os.getenv("LLM_BASE_URL", "https://api.openai.com/v1"),
        model=os.getenv("LLM_MODEL", "gpt-4o-mini"),
        temperature=float(llm_cfg.get("temperature", 0.1)),
        streaming=bool(llm_cfg.get("streaming", True)),
    )

    agent = AgentSettings(
        name=agent_cfg.get("name", "Coding Agent"),
        max_iterations=int(os.getenv("AGENT_MAX_ITERATIONS", agent_cfg.get("max_iterations", 25))),
        recursion_limit=int(agent_cfg.get("recursion_limit", 50)),
        workspace=workspace,
    )

    shell_cfg = tools_cfg.get("shell", {})
    file_cfg = tools_cfg.get("file", {})

    tools = ToolSettings(
        shell_enabled=bool(shell_cfg.get("enabled", True)),
        shell_timeout=int(shell_cfg.get("timeout_seconds", 30)),
        blocked_commands=list(shell_cfg.get("blocked_commands", [])),
        max_read_lines=int(file_cfg.get("max_read_lines", 500)),
        max_file_size_kb=int(file_cfg.get("max_file_size_kb", 512)),
    )

    langsmith = LangSmithSettings(
        enabled=os.getenv("LANGCHAIN_TRACING_V2", str(langsmith_cfg.get("enabled", True))).lower()
        == "true",
        api_key=os.getenv("LANGCHAIN_API_KEY", ""),
        project=os.getenv("LANGCHAIN_PROJECT", langsmith_cfg.get("project", "coding-agent-learning")),
    )

    return Settings(llm=llm, agent=agent, langsmith=langsmith, tools=tools)


def setup_langsmith(settings: Settings) -> None:
    """配置 LangSmith 追踪环境变量。"""
    if settings.langsmith.enabled and settings.langsmith.api_key:
        os.environ["LANGCHAIN_TRACING_V2"] = "true"
        os.environ["LANGCHAIN_API_KEY"] = settings.langsmith.api_key
        os.environ["LANGCHAIN_PROJECT"] = settings.langsmith.project

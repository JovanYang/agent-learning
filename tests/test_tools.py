"""工具模块单元测试。"""

from pathlib import Path

import pytest

from src.tools.file_tools import create_file_tools
from src.tools.search_tools import create_search_tools
from src.tools.shell_tools import create_shell_tools
from src.utils.config import AgentSettings, LLMSettings, LangSmithSettings, Settings, ToolSettings


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    sample = tmp_path / "hello.py"
    sample.write_text("def greet():\n    return 'hello'\n", encoding="utf-8")

    return Settings(
        llm=LLMSettings(api_key="test", base_url="http://test", model="test"),
        agent=AgentSettings(workspace=tmp_path),
        langsmith=LangSmithSettings(enabled=False),
        tools=ToolSettings(),
    )


def test_read_file(settings: Settings):
    tools = {t.name: t for t in create_file_tools(settings)}
    result = tools["read_file"].invoke({"path": "hello.py"})
    assert "def greet" in result


def test_write_file(settings: Settings):
    tools = {t.name: t for t in create_file_tools(settings)}
    tools["write_file"].invoke({"path": "new.txt", "content": "test content"})
    assert (settings.agent.workspace / "new.txt").read_text() == "test content"


def test_search_in_files(settings: Settings):
    tools = {t.name: t for t in create_search_tools(settings)}
    result = tools["search_in_files"].invoke({"pattern": "greet"})
    assert "hello.py" in result


def test_run_shell_command(settings: Settings):
    tools = {t.name: t for t in create_shell_tools(settings)}
    result = tools["run_shell_command"].invoke({"command": "echo hello"})
    assert "hello" in result


def test_blocked_shell_command(settings: Settings):
    settings.tools.blocked_commands.append("rm -rf")
    tools = {t.name: t for t in create_shell_tools(settings)}
    result = tools["run_shell_command"].invoke({"command": "rm -rf /"})
    assert "拦截" in result

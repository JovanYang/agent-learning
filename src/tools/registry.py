"""工具注册与聚合。"""

from langchain_core.tools import BaseTool

from src.tools.file_tools import create_file_tools
from src.tools.search_tools import create_search_tools
from src.tools.shell_tools import create_shell_tools
from src.utils.config import Settings


def create_coding_tools(settings: Settings) -> list[BaseTool]:
    """创建编码 Agent 所需的全部工具。"""
    tools: list[BaseTool] = []
    tools.extend(create_file_tools(settings))
    tools.extend(create_search_tools(settings))
    tools.extend(create_shell_tools(settings))
    return tools

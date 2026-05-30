"""LangGraph Agent 状态定义（用于自定义 Graph 学习）。"""

from __future__ import annotations

from typing import Annotated, TypedDict

from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    """Agent 图状态：消息历史 + 迭代计数。"""

    messages: Annotated[list, add_messages]
    iteration: int

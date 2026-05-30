"""自定义 LangGraph 实现 — 用于学习 Graph 节点与边的编排。"""

from __future__ import annotations

from typing import Literal

from langchain_core.messages import SystemMessage
from langgraph.graph import END, StateGraph
from langgraph.prebuilt import ToolNode

from src.agent.prompts import CODING_AGENT_SYSTEM_PROMPT
from src.agent.state import AgentState
from src.utils.config import Settings


def build_custom_graph(llm, tools: list, settings: Settings):
    """
    手动构建 ReAct 风格的 LangGraph。

    图结构:
        START -> agent -> (有 tool_calls?) -> tools -> agent -> ... -> END
    """
    llm_with_tools = llm.bind_tools(tools)
    tool_node = ToolNode(tools)

    def agent_node(state: AgentState) -> dict:
        messages = state["messages"]
        if not messages or not isinstance(messages[0], SystemMessage):
            messages = [SystemMessage(content=CODING_AGENT_SYSTEM_PROMPT), *messages]

        response = llm_with_tools.invoke(messages)
        return {
            "messages": [response],
            "iteration": state.get("iteration", 0) + 1,
        }

    def should_continue(state: AgentState) -> Literal["tools", "end"]:
        if state.get("iteration", 0) >= settings.agent.max_iterations:
            return "end"

        last_message = state["messages"][-1]
        if hasattr(last_message, "tool_calls") and last_message.tool_calls:
            return "tools"
        return "end"

    graph = StateGraph(AgentState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", tool_node)
    graph.set_entry_point("agent")
    graph.add_conditional_edges("agent", should_continue, {"tools": "tools", "end": END})
    graph.add_edge("tools", "agent")

    return graph.compile()

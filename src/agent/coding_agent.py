"""编码 Agent 封装 — 支持 Prebuilt 与 Custom 两种 Graph 模式。"""

from __future__ import annotations

from typing import Any, Iterator

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.prebuilt import create_react_agent

from src.agent.custom_graph import build_custom_graph
from src.agent.prompts import CODING_AGENT_SYSTEM_PROMPT
from src.llm.factory import create_llm
from src.tools.registry import create_coding_tools
from src.utils.config import Settings, setup_langsmith


class CodingAgent:
    """编码智能体，封装 LangGraph 的 invoke / stream 接口。"""

    def __init__(self, settings: Settings, mode: str = "prebuilt"):
        setup_langsmith(settings)
        self.settings = settings
        self.mode = mode
        self.llm = create_llm(settings)
        self.tools = create_coding_tools(settings)
        self.graph = self._build_graph(mode)

    def _build_graph(self, mode: str):
        if mode == "custom":
            return build_custom_graph(self.llm, self.tools, self.settings)

        return create_react_agent(
            model=self.llm,
            tools=self.tools,
            prompt=CODING_AGENT_SYSTEM_PROMPT,
        )

    @property
    def config(self) -> dict[str, Any]:
        return {"recursion_limit": self.settings.agent.recursion_limit}

    def invoke(self, user_input: str) -> str:
        result = self.graph.invoke(
            {"messages": [HumanMessage(content=user_input)]},
            config=self.config,
        )
        return self._extract_final_answer(result)

    def stream(self, user_input: str) -> Iterator[str]:
        """流式输出 Agent 的中间步骤，便于观察 ReAct 过程。"""
        for event in self.graph.stream(
            {"messages": [HumanMessage(content=user_input)]},
            config=self.config,
            stream_mode="values",
        ):
            messages = event.get("messages", [])
            if not messages:
                continue
            last = messages[-1]
            yield from self._format_stream_chunk(last)

    @staticmethod
    def _extract_final_answer(result: dict) -> str:
        messages = result.get("messages", [])
        for message in reversed(messages):
            if isinstance(message, AIMessage) and message.content:
                if not message.tool_calls:
                    return str(message.content)
        return "Agent 未产生最终回答。"

    @staticmethod
    def _format_stream_chunk(message) -> Iterator[str]:
        if isinstance(message, AIMessage):
            if message.tool_calls:
                for call in message.tool_calls:
                    yield f"\n🔧 调用工具: {call['name']}({call.get('args', {})})\n"
            elif message.content:
                yield f"\n💬 {message.content}\n"
        elif isinstance(message, ToolMessage):
            preview = message.content[:300] + ("..." if len(message.content) > 300 else "")
            yield f"\n📋 工具结果 [{message.name}]:\n{preview}\n"


def create_coding_agent(settings: Settings | None = None, mode: str = "prebuilt") -> CodingAgent:
    """工厂函数：创建编码 Agent 实例。"""
    from src.utils.config import get_settings

    resolved = settings or get_settings()
    return CodingAgent(resolved, mode=mode)

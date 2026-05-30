"""Agent 模块测试（不调用真实 LLM）。"""

from src.agent.prompts import CODING_AGENT_SYSTEM_PROMPT
from src.agent.state import AgentState


def test_system_prompt_not_empty():
    assert len(CODING_AGENT_SYSTEM_PROMPT) > 50
    assert "编码智能体" in CODING_AGENT_SYSTEM_PROMPT


def test_agent_state_typed_dict():
    state: AgentState = {"messages": [], "iteration": 0}
    assert state["iteration"] == 0

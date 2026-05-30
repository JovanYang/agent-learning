"""LLM 工厂模块。"""

from langchain_openai import ChatOpenAI

from src.utils.config import Settings


def create_llm(settings: Settings) -> ChatOpenAI:
    """创建 OpenAI 兼容的 Chat 模型实例。"""
    if not settings.llm.api_key:
        raise ValueError(
            "未配置 LLM_API_KEY。请复制 .env.example 为 .env 并填入 API Key。"
        )

    return ChatOpenAI(
        api_key=settings.llm.api_key,
        base_url=settings.llm.base_url,
        model=settings.llm.model,
        temperature=settings.llm.temperature,
        streaming=settings.llm.streaming,
    )

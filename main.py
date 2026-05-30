#!/usr/bin/env python3
"""编码 Agent 交互式入口。"""

from __future__ import annotations

import argparse
import sys

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel

from src.agent.coding_agent import create_coding_agent
from src.utils.config import get_settings

console = Console()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Coding Agent — LangChain/LangGraph 学习项目")
    parser.add_argument(
        "--mode",
        choices=["prebuilt", "custom"],
        default="prebuilt",
        help="Agent 实现模式: prebuilt=LangGraph内置ReAct, custom=手写Graph(学习用)",
    )
    parser.add_argument(
        "--stream",
        action="store_true",
        help="流式输出 Agent 推理过程",
    )
    parser.add_argument(
        "--once",
        type=str,
        metavar="PROMPT",
        help="单次执行模式，不进入交互循环",
    )
    return parser.parse_args()


def print_banner(settings, mode: str) -> None:
    info = (
        f"**模型**: {settings.llm.model}\n\n"
        f"**工作区**: {settings.agent.workspace}\n\n"
        f"**Graph 模式**: {mode}\n\n"
        f"**LangSmith**: {'已启用' if settings.langsmith.enabled and settings.langsmith.api_key else '未配置'}"
    )
    console.print(Panel(Markdown(info), title="🤖 Coding Agent", border_style="cyan"))


def run_once(agent, prompt: str, stream: bool) -> None:
    console.print(f"\n[bold cyan]用户:[/] {prompt}\n")
    if stream:
        for chunk in agent.stream(prompt):
            console.print(chunk, end="")
        console.print()
    else:
        with console.status("[bold green]Agent 思考中..."):
            answer = agent.invoke(prompt)
        console.print(Panel(Markdown(answer), title="Agent 回复", border_style="green"))


def run_interactive(agent, stream: bool) -> None:
    console.print("\n[dim]输入问题开始对话，输入 quit/exit 退出[/dim]\n")
    while True:
        try:
            user_input = console.input("[bold cyan]你> [/]").strip()
        except (EOFError, KeyboardInterrupt):
            console.print("\n[dim]再见！[/dim]")
            break

        if not user_input:
            continue
        if user_input.lower() in {"quit", "exit", "q"}:
            console.print("[dim]再见！[/dim]")
            break

        run_once(agent, user_input, stream)


def main() -> int:
    args = parse_args()

    try:
        settings = get_settings()
        agent = create_coding_agent(settings, mode=args.mode)
    except ValueError as exc:
        console.print(f"[bold red]配置错误:[/] {exc}")
        console.print("[dim]提示: 复制 .env.example 为 .env 并配置 LLM_API_KEY[/dim]")
        return 1

    print_banner(settings, args.mode)

    if args.once:
        run_once(agent, args.once, args.stream)
    else:
        run_interactive(agent, args.stream)

    return 0


if __name__ == "__main__":
    sys.exit(main())

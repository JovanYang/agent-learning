"""安全的 Shell 命令执行工具。"""

from __future__ import annotations

import subprocess

from langchain_core.tools import tool

from src.utils.config import Settings


def create_shell_tools(settings: Settings) -> list:
    if not settings.tools.shell_enabled:
        return []

    workspace = settings.agent.workspace
    timeout = settings.tools.shell_timeout
    blocked = [cmd.lower() for cmd in settings.tools.blocked_commands]

    @tool
    def run_shell_command(command: str) -> str:
        """在工作区目录执行 Shell 命令。用于运行测试、构建、git 状态等。"""
        lowered = command.lower()
        for blocked_cmd in blocked:
            if blocked_cmd in lowered:
                return f"错误: 命令被安全策略拦截 -> {blocked_cmd}"

        try:
            result = subprocess.run(
                command,
                shell=True,
                cwd=workspace,
                capture_output=True,
                text=True,
                timeout=timeout,
                encoding="utf-8",
                errors="replace",
            )
        except subprocess.TimeoutExpired:
            return f"错误: 命令超时 (>{timeout}s)\n$ {command}"
        except Exception as exc:
            return f"错误: 执行失败 -> {exc}"

        output_parts = [f"$ {command}", f"exit_code: {result.returncode}"]
        if result.stdout.strip():
            output_parts.append("--- stdout ---")
            output_parts.append(result.stdout.strip()[:8000])
        if result.stderr.strip():
            output_parts.append("--- stderr ---")
            output_parts.append(result.stderr.strip()[:4000])
        return "\n".join(output_parts)

    return [run_shell_command]

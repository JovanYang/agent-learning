"""代码搜索工具。"""

from __future__ import annotations

import re
from pathlib import Path

from langchain_core.tools import tool

from src.utils.config import Settings


def create_search_tools(settings: Settings) -> list:
    workspace = settings.agent.workspace
    skip_dirs = {".git", "__pycache__", ".venv", "node_modules", ".pytest_cache"}

    @tool
    def search_in_files(
        pattern: str,
        file_glob: str = "**/*",
        max_results: int = 30,
        case_sensitive: bool = False,
    ) -> str:
        """在工作区文件中搜索文本或正则表达式。"""
        flags = 0 if case_sensitive else re.IGNORECASE
        try:
            regex = re.compile(pattern, flags)
        except re.error as exc:
            return f"错误: 无效正则 -> {exc}"

        results: list[str] = []
        limit = max(1, min(max_results, 100))

        for file_path in workspace.glob(file_glob):
            if not file_path.is_file():
                continue
            if any(part in skip_dirs for part in file_path.parts):
                continue

            try:
                if file_path.stat().st_size > settings.tools.max_file_size_kb * 1024:
                    continue
                text = file_path.read_text(encoding="utf-8", errors="ignore")
            except (OSError, UnicodeError):
                continue

            for line_no, line in enumerate(text.splitlines(), start=1):
                if regex.search(line):
                    rel = file_path.relative_to(workspace)
                    results.append(f"{rel}:{line_no}: {line.strip()[:200]}")
                    if len(results) >= limit:
                        break
            if len(results) >= limit:
                break

        if not results:
            return f"未找到匹配 '{pattern}' 的内容"
        return "\n".join(results)

    @tool
    def find_files(name_pattern: str, max_results: int = 50) -> str:
        """按文件名 glob 模式查找文件，例如 *.py 或 **/test_*.py。"""
        limit = max(1, min(max_results, 200))
        matches = []
        for path in workspace.glob(name_pattern):
            if path.is_file() and not any(part in skip_dirs for part in path.parts):
                matches.append(str(path.relative_to(workspace)))
            if len(matches) >= limit:
                break

        if not matches:
            return f"未找到匹配 '{name_pattern}' 的文件"
        return "\n".join(matches)

    return [search_in_files, find_files]

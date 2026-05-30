"""文件读写与目录浏览工具。"""

from __future__ import annotations

from pathlib import Path

from langchain_core.tools import tool

from src.utils.config import Settings


def _resolve_path(path: str, workspace: Path) -> Path:
    candidate = Path(path).expanduser()
    if not candidate.is_absolute():
        candidate = (workspace / candidate).resolve()
    else:
        candidate = candidate.resolve()

    workspace_resolved = workspace.resolve()
    if candidate != workspace_resolved and workspace_resolved not in candidate.parents:
        raise ValueError(f"路径超出工作区范围: {path}")

    return candidate


def create_file_tools(settings: Settings) -> list:
    workspace = settings.agent.workspace
    max_lines = settings.tools.max_read_lines
    max_size_kb = settings.tools.max_file_size_kb

    @tool
    def read_file(path: str, start_line: int = 1, end_line: int | None = None) -> str:
        """读取工作区内文件内容。支持指定行号范围。"""
        file_path = _resolve_path(path, workspace)
        if not file_path.exists():
            return f"错误: 文件不存在 -> {path}"
        if not file_path.is_file():
            return f"错误: 不是文件 -> {path}"

        size_kb = file_path.stat().st_size / 1024
        if size_kb > max_size_kb:
            return f"错误: 文件过大 ({size_kb:.1f}KB)，上限 {max_size_kb}KB"

        lines = file_path.read_text(encoding="utf-8", errors="replace").splitlines()
        start = max(1, start_line)
        end = end_line or min(len(lines), start + max_lines - 1)
        end = min(end, len(lines))

        if start > len(lines):
            return f"错误: 起始行 {start} 超出文件总行数 {len(lines)}"

        selected = lines[start - 1 : end]
        header = f"文件: {file_path.relative_to(workspace)} (行 {start}-{end}/{len(lines)})\n"
        body = "\n".join(f"{i + start:4d}| {line}" for i, line in enumerate(selected))
        return header + body

    @tool
    def write_file(path: str, content: str) -> str:
        """写入或覆盖工作区内的文件。"""
        file_path = _resolve_path(path, workspace)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content, encoding="utf-8")
        return f"已写入 {file_path.relative_to(workspace)} ({len(content)} 字符)"

    @tool
    def list_directory(path: str = ".", pattern: str = "*") -> str:
        """列出目录内容，可选 glob 过滤。"""
        dir_path = _resolve_path(path, workspace)
        if not dir_path.exists():
            return f"错误: 目录不存在 -> {path}"
        if not dir_path.is_dir():
            return f"错误: 不是目录 -> {path}"

        entries = sorted(dir_path.glob(pattern))
        if not entries:
            return f"目录 {dir_path.relative_to(workspace)} 下无匹配项"

        lines: list[str] = []
        for entry in entries[:200]:
            kind = "DIR " if entry.is_dir() else "FILE"
            rel = entry.relative_to(workspace)
            lines.append(f"[{kind}] {rel}")
        if len(entries) > 200:
            lines.append(f"... 共 {len(entries)} 项，仅显示前 200 项")
        return "\n".join(lines)

    @tool
    def get_project_structure(max_depth: int = 3) -> str:
        """获取项目目录树结构，便于理解代码布局。"""
        depth = max(1, min(max_depth, 5))
        skip = {".git", "__pycache__", ".venv", "node_modules", ".pytest_cache", ".mypy_cache"}

        def walk(current: Path, level: int, prefix: str = "") -> list[str]:
            if level > depth:
                return []
            rows: list[str] = []
            try:
                children = sorted(
                    [p for p in current.iterdir() if p.name not in skip],
                    key=lambda p: (not p.is_dir(), p.name.lower()),
                )
            except PermissionError:
                return [f"{prefix}[权限不足]"]

            for index, child in enumerate(children):
                is_last = index == len(children) - 1
                connector = "└── " if is_last else "├── "
                rows.append(f"{prefix}{connector}{child.name}")
                if child.is_dir():
                    extension = "    " if is_last else "│   "
                    rows.extend(walk(child, level + 1, prefix + extension))
            return rows

        tree_lines = [f"{workspace.name}/"] + walk(workspace, 1)
        return "\n".join(tree_lines)

    return [read_file, write_file, list_directory, get_project_structure]

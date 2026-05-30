# 编码智能体 (Coding Agent) 项目规范

## 1. 项目概述

### 项目名称
编码智能体学习项目 (Coding Agent Learning Project)

### 项目类型
基于 LangChain / LangGraph 的通用编码 Agent，用于学习 Agent 开发范式。

### 核心功能
- 理解用户编码需求，自主阅读、搜索、修改代码
- 通过 ReAct (Reasoning + Acting) 循环调用工具完成任务
- 支持 LangSmith 全链路追踪，便于调试和学习

### 学习目标
- 掌握 Python 项目结构与工程实践
- 理解 LangChain Tool、Message、LLM 抽象
- 掌握 LangGraph 状态图与 ReAct Agent 编排
- 学会用 LangSmith 观察和优化 Agent 行为

---

## 2. 技术架构

```
┌─────────────────────────────────────────┐
│           CLI (main.py)                 │
└─────────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────┐
│      CodingAgent (agent/coding_agent)   │
│  ┌─────────────┬─────────────────────┐  │
│  │  prebuilt   │   custom graph      │  │
│  │ create_react│   StateGraph        │  │
│  │   _agent    │   (学习用)           │  │
│  └─────────────┴─────────────────────┘  │
└─────────────────────────────────────────┘
         │                    │
         ▼                    ▼
┌──────────────┐      ┌───────────────┐
│  LLM Factory │      │ Tools Registry│
│  (llm/)      │      │  (tools/)     │
└──────────────┘      └───────────────┘
                              │
              ┌───────────────┼───────────────┐
              ▼               ▼               ▼
        ┌──────────┐  ┌──────────┐  ┌──────────┐
        │File Tools│  │  Search  │  │  Shell   │
        └──────────┘  └──────────┘  └──────────┘
```

### ReAct 循环（custom 模式）

```
START → agent_node → should_continue?
                          │
              ┌───────────┴───────────┐
              ▼                       ▼
           tools_node                 END
              │
              └──→ agent_node (循环)
```

---

## 3. 模块设计

### 3.1 CodingAgent (`src/agent/coding_agent.py`)

**职责**: 封装 LangGraph，提供统一 invoke/stream 接口

**关键方法**:
- `invoke(user_input)` — 同步执行，返回最终回答
- `stream(user_input)` — 流式输出中间步骤

### 3.2 Custom Graph (`src/agent/custom_graph.py`)

**职责**: 手写 LangGraph，展示 ReAct 底层实现

**节点**:
- `agent` — 调用 LLM（bind_tools），产生 tool_calls 或最终回答
- `tools` — ToolNode 执行工具并返回 ToolMessage

**条件边**:
- 有 tool_calls → tools
- 无 tool_calls 或达到 max_iterations → END

### 3.3 Tools (`src/tools/`)

| 模块 | 工具 | 说明 |
|------|------|------|
| file_tools | read_file, write_file, list_directory, get_project_structure | 文件系统操作 |
| search_tools | search_in_files, find_files | 代码搜索 |
| shell_tools | run_shell_command | 命令执行（安全策略） |

**安全约束**:
- 所有文件操作限制在工作区 (AGENT_WORKSPACE) 内
- Shell 命令拦截危险模式 (rm -rf 等)
- 文件大小与读取行数有上限

### 3.4 Config (`src/utils/config.py`)

**职责**: 加载 .env + YAML，配置 LangSmith 追踪

---

## 4. 配置说明

### 环境变量 (.env)

| 变量 | 必填 | 说明 |
|------|------|------|
| LLM_API_KEY | 是 | LLM API 密钥 |
| LLM_BASE_URL | 否 | API 地址，默认 OpenAI |
| LLM_MODEL | 否 | 模型名，默认 gpt-4o-mini |
| LANGCHAIN_API_KEY | 否 | LangSmith API Key |
| LANGCHAIN_PROJECT | 否 | LangSmith 项目名 |
| AGENT_WORKSPACE | 否 | 工作区路径，默认项目根目录 |

### YAML (config/settings.yaml)

- agent.max_iterations — Agent 最大迭代次数
- tools.shell.blocked_commands — Shell 拦截列表
- tools.file.max_read_lines — 单次最大读取行数

---

## 5. 扩展指南

### 添加新工具

1. 在 `src/tools/` 下创建模块，使用 `@tool` 装饰器
2. 在 `registry.py` 的 `create_coding_tools` 中注册
3. 在 `tests/test_tools.py` 添加测试

### 添加 Graph 节点

1. 在 `custom_graph.py` 中 `graph.add_node("name", fn)`
2. 用 `add_edge` 或 `add_conditional_edges` 连接
3. 在 `state.py` 扩展 AgentState（如需新状态字段）

### 接入其他 LLM

修改 `src/llm/factory.py`，替换为对应 LangChain 集成包即可。

---

## 6. 测试策略

- **单元测试**: 工具函数（不依赖 LLM）
- **集成测试**: 需配置 LLM_API_KEY 后手动运行 main.py
- **LangSmith**: 线上 trace 用于回归对比

---

## 7. 版本规划

| 版本 | 目标 |
|------|------|
| v0.1 | 基础 ReAct Agent + 文件/搜索/Shell 工具 |
| v0.2 | 多轮对话记忆、Human-in-the-loop |
| v0.3 | 子 Agent 委派、代码审查专用模式 |

# Tiny Claude Code

> 模型已经知道如何成为 Agent。代码只是提供一个让模型行动的简单循环。

Tiny Claude Code 是一个精简的 Claude Code Agent 框架实现，遵循"让模型做它该做的事"的设计理念。项目的核心哲学是将复杂性降到最低，相信模型本身具备自主决策能力。

## 核心理念

### 三大支柱

1. **能力 (Capabilities)** - Agent 能做什么
   - 原子操作：搜索、读取、创建、发送、查询、修改
   - 设计原则：从 3-5 个能力开始，仅在 Agent 持续失败时才添加更多

2. **知识 (Knowledge)** - Agent 知道什么
   - 按需注入的领域专业知识：策略、工作流、最佳实践
   - 设计原则：知识应该是可用的而非强制的，按需加载而非预先加载

3. **上下文 (Context)** - 发生了什么
   - 连接各个行动形成连贯行为的对话历史
   - 设计原则：上下文是宝贵的，需要隔离噪音任务、截断冗长输出

### 核心原则

- **模型即 Agent** - 代码只是运行循环，真正的魔法在模型本身
- **能力赋能** - 赋予 Agent 能做什么
- **知识赋能** - 赋予 Agent 知道如何做
- **约束聚焦** - 限制创造清晰
- **信任释放** - 让模型自行推理
- **迭代揭示** - 从最小开始，从使用中演进

## 技术栈

### 核心框架
- **Python 3.12+** - 主要开发语言
- **Anthropic SDK** - Claude API 集成
- **MCP (Model Context Protocol)** - 模型上下文协议

### 模块架构

```
tiny-claude-code/
├── agents/              # Agent 核心模块
│   ├── s01_agent_loop.py       # Agent 主循环
│   ├── s02_tool_use.py        # 工具调用
│   ├── s03_todo_write.py      # 任务管理
│   ├── s04_subagent.py        # 子 Agent
│   ├── s05_skill_loading.py  # 技能加载
│   ├── s06_context_compact.py # 上下文压缩
│   ├── s07_task_system.py     # 任务系统
│   ├── s08_background_tasks.py# 后台任务
│   ├── s09_agent_teams.py     # Agent 团队
│   ├── s10_team_protocols.py # 团队协议
│   └── s11_autonomous_agents.py # 自主 Agent
│
├── skills/              # 技能模块
│   ├── agent_builder/        # Agent 构建器
│   ├── code-review/          # 代码审查
│   ├── mcp_builder/          # MCP 构建器
│   └── pdf/                  # PDF 处理
│
├── mcp-servers/        # MCP 服务器
│   ├── filesystem-server/    # 文件系统服务器 (Python)
│   └── filesystem-server-ts/ # 文件系统服务器 (TypeScript)
│
└── notification_system/      # 通知系统
    ├── adapters/             # 通知适配器 (Email/SMS/Push)
    ├── services/             # 通知服务
    └── models/               # 数据模型
```

### 依赖

- `anthropic` - Anthropic Claude API SDK
- `python-dotenv` - 环境变量管理
- `pytest` - 测试框架

## 系统架构

### Agent 架构

```
┌─────────────────────────────────────────────────────┐
│                   Agent Loop                        │
│  ┌─────────┐    ┌─────────┐    ┌─────────┐         │
│  │ Context │ -> │  Model  │ -> │ Actions │         │
│  └─────────┘    └─────────┘    └─────────┘         │
│       ^                                      │      │
│       └──────────────────────────────────────┘      │
└─────────────────────────────────────────────────────┘
```

### 模块说明

| 模块 | 功能描述 |
|------|----------|
| `s01_agent_loop.py` | Agent 主循环核心，实现模型交互基本框架 |
| `s02_tool_use.py` | 工具调用系统，管理 Agent 可执行的操作 |
| `s03_todo_write.py` | 任务管理，跟踪和管理多步骤任务进度 |
| `s04_subagent.py` | 子 Agent 模式，支持创建隔离的子任务 |
| `s05_skill_loading.py` | 技能加载，按需加载领域专业知识 |
| `s06_context_compact.py` | 上下文压缩，管理对话历史长度 |
| `s07_task_system.py` | 任务系统，完整的工作流编排 |
| `s08_background_tasks.py` | 后台任务，异步任务执行 |
| `s09_agent_teams.py` | Agent 团队，多 Agent 协作 |
| `s10_team_protocols.py` | 团队协议，Agent 间通信协议 |
| `s11_autonomous_agents.py` | 自主 Agent，完全自主决策能力 |

### 技能系统

```
User Input -> Skill Router -> Domain Skill -> Tool Execution -> Response
```

- **agent_builder**: 构建各领域 AI Agent
- **code_review**: 代码审查和优化建议
- **mcp_builder**: MCP 服务器开发
- **pdf**: PDF 文档处理

### MCP 服务器架构

MCP (Model Context Protocol) 服务器提供标准化的外部系统集成：

- **filesystem-server**: Python 实现的文件系统操作
- **filesystem-server-ts**: TypeScript 实现的文件系统操作

### 通知系统架构

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Service   │ ->  │   Factory   │ ->  │  Adapters   │
└─────────────┘     └─────────────┘     └─────────────┘
                                              │
                    ┌─────────────────────────┼─────────────────────────┐
                    │                         │                         │
              ┌─────┴─────┐            ┌─────┴─────┐            ┌─────┴─────┐
              │   Email   │            │    SMS    │            │   Push    │
              └───────────┘            └───────────┘            └───────────┘
```

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 配置环境

创建 `.env` 文件并配置 API 密钥：

```bash
ANTHROPIC_API_KEY=your_api_key_here
```

### 运行示例

```python
# 基本 Agent 示例
from agents.s01_agent_loop import AgentLoop

agent = AgentLoop()
response = agent.run("帮助我完成这个任务")
print(response)
```

## 部署方法

### 本地开发

```bash
# 克隆项目
git clone https://github.com/yourusername/tiny-claude-code.git
cd tiny-claude-code

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 填入你的 API key

# 运行测试
pytest
```

### Docker 部署

```dockerfile
FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
CMD ["python", "-m", "agents.s01_agent_loop"]
```

### 云端部署

支持部署到各类云平台：
- AWS Lambda
- Google Cloud Functions
- Azure Functions
- Vercel

## 项目结构

```
tiny-claude-code/
├── agents/                 # Agent 核心实现
├── skills/                 # 技能定义
├── mcp-servers/           # MCP 协议服务器
├── notification_system/  # 通知系统
├── test_output/          # 测试输出
├── pyproject.toml        # 项目配置
├── requirements.txt      # 依赖列表
└── README.md             # 项目文档
```

## 进阶主题

### 创建自定义 Agent

```python
from agents.s04_subagent import SubAgent

# 创建子 Agent
subagent = SubAgent(
    name="researcher",
    capabilities=["search", "read", "summarize"],
    knowledge={"domain": "research"}
)

# 使用子 Agent
result = subagent.run("研究这个主题")
```

### 添加自定义技能

1. 在 `skills/` 目录创建新技能
2. 定义技能元数据和工具
3. 在 Agent 中注册技能

### MCP 服务器集成

```python
from mcp_servers.filesystem_server import FileSystemServer

server = FileSystemServer()
server.start()
```

## 开源协议

本项目采用 **MIT 许可证** 开源。

```
MIT License

Copyright (c) 2024 Tiny Claude Code

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## 相关资源

- [Agent Builder 技能](skills/agent_builder/SKILL.md)
- [MCP 协议文档](mcp-servers/filesystem-server/README.md)
- [Claude API 官方文档](https://docs.anthropic.com/)

## 贡献指南

欢迎提交 Pull Request！请确保：

1. 遵循现有的代码风格
2. 添加适当的测试
3. 更新相关文档

---

**让模型做它该做的事。**
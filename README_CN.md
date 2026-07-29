# Deep Research Agent

[![README EN](https://img.shields.io/badge/README-English-blue)](README.md)

多阶段自主深度研究系统。给定一个研究问题，自动完成 **规划 → 搜索 → 浏览 → 提取 → 报告** 全流程。

## 架构

```mermaid
flowchart LR
    Q[用户问题] --> P[规划器]
    P --> L{遍历子问题}
    L --> S[搜索]
    S --> B[浏览]
    B --> E[提取]
    E --> R[反思器]
    R -->|发现缺口| L
    R -->|覆盖充分| W[报告器]
    W --> O[Markdown 报告]
```

```
用户问题 → 规划器 → [搜索 → 浏览 → 提取] × N → 反思器 → 报告器 → 报告
```

### 五个阶段

| 阶段 | 组件 | 说明 |
|------|------|------|
| **规划** | `PlannerAgent` | 将用户问题拆解为带优先级的子问题 |
| **搜索** | `SearcherAgent` | 通过 Tavily 或 Brave Search 检索相关 URL |
| **浏览** | `BrowserAgent` | 使用无头 Chromium (Playwright) 抓取页面文本 |
| **提取** | `ExtractorAgent` | 从页面内容中提取结构化事实，附置信度评分 |
| **反思** | `ReflectorAgent` | 评估覆盖度，识别知识缺口，生成追问 |
| **报告** | `ReporterAgent` | 将研究结果综合为带引用的 Markdown 报告 |

## 快速开始

### 环境要求

- Python ≥ 3.10
- Node.js（前端开发可选，已有预构建产物）

### 安装运行

```bash
# 克隆项目
git clone <repo-url> && cd deep-research-agent

# 配置环境变量
cp .env.example .env
# 编辑 .env — 填入 DEEPSEEK_API_KEY 和 TAVILY_API_KEY

# 安装依赖
pip install -e ".[dev]"

# 安装 Playwright 浏览器
playwright install chromium

# 启动服务
uvicorn main:app --reload
```

浏览器打开 http://localhost:8000，API 文档在 `/docs`。

### 前端（可选）

```bash
cd frontend
npm install
npm run dev    # 开发服务器 http://localhost:5173
```

生产构建已存在于 `frontend/dist/`。若缺失，后端会自动回退到 `static/` 中的纯 HTML/JS 界面。

## API

| 方法 | 路径 | 说明 |
|------|------|------|
| `POST` | `/research` | 提交研究任务 |
| `GET` | `/research/{id}` | 查询进度与状态 |
| `GET` | `/research/{id}/report` | 获取已完成报告 |
| `GET` | `/research/{id}/stream` | SSE 实时进度推送 |
| `DELETE` | `/research/{id}` | 取消运行中任务 |
| `GET` | `/health` | 健康检查 |

## 配置

所有配置在 `.env` 文件中：

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `DEEPSEEK_API_KEY` | DeepSeek API 密钥 | — |
| `DEEPSEEK_BASE_URL` | LLM 接口地址（OpenAI 兼容） | `https://api.deepseek.com` |
| `DEEPSEEK_MODEL` | 模型名称 | `deepseek-chat` |
| `SEARCH_PROVIDER` | 搜索引擎：`tavily` 或 `brave` | `tavily` |
| `TAVILY_API_KEY` | Tavily 搜索 API 密钥 | — |
| `BRAVE_API_KEY` | Brave 搜索 API 密钥 | — |
| `DEFAULT_MAX_ITERATIONS` | 最大研究迭代次数 | `3` |
| `DEFAULT_MAX_SUB_QUESTIONS` | 每轮最大子问题数 | `5` |
| `MCP_ENABLED` | 启用 MCP 扩展 | `false` |

## 核心特性

- **引用系统** — 行内 `[1]` `[2]` 引用 + 完整参考文献列表 + 置信度评分
- **冲突检测** — 识别矛盾事实，在"争议观点"章节中展示
- **语义去重** — 基于 ChromaDB 的向量记忆，自动过滤跨来源重复事实
- **反思循环** — 每轮迭代后评估覆盖度，自动生成新子问题
- **来源可信度** — 按域名评分（`.gov` / `.edu` → 0.9，`.org` → 0.75 等）
- **SSE 流式推送** — 通过 Server-Sent Events 实时推送研究进度
- **MCP 可扩展** — 模块化的浏览器、文件系统、GitHub 工具适配器

## 技术栈

| 层级 | 技术 |
|------|------|
| Web 框架 | FastAPI + Uvicorn |
| 数据校验 | Pydantic v2 |
| 大模型 | DeepSeek（OpenAI SDK 兼容） |
| 搜索 | Tavily / Brave Search |
| 浏览器自动化 | Playwright（无头 Chromium） |
| 向量记忆 | ChromaDB + sentence-transformers |
| 前端 | Vue 3 + Vite + marked |
| MCP | Model Context Protocol SDK |

## 项目结构

```
deep-research-agent/
├── main.py              # FastAPI 入口
├── config.py            # Pydantic 配置
├── orchestrator.py      # 核心流程编排器
├── agents/              # Agent 实现
│   ├── planner.py       #   问题 → 子问题
│   ├── searcher.py      #   子问题 → URL
│   ├── browser.py       #   URL → 页面文本
│   ├── extractor.py     #   文本 → 结构化事实
│   ├── reflector.py     #   覆盖度分析
│   ├── reporter.py      #   事实 → Markdown 报告
│   └── memory.py        #   去重
├── clients/             # 外部服务封装
│   ├── llm.py           #   DeepSeek API
│   ├── search.py        #   搜索引擎适配
│   ├── playwright.py    #   浏览器生命周期
│   └── chroma.py        #   向量数据库
├── models/              # Pydantic 数据模型
├── prompts/             # LLM 提示词模板
├── mcp/                 # MCP 适配器
├── api/                 # REST API
├── frontend/            # Vue 3 前端
├── static/              # 纯 HTML/JS 回退页
└── tests/               # pytest 测试
```

## 许可证

MIT

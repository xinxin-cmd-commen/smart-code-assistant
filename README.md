# 智能代码助手（smart-code-assistant）

基于 Python 的智能代码助手：**本地意图路由 + 云端大模型生成 + 本地知识库检索（RAG）+ 隔离沙箱执行**，前端为 Vue 3 聊天界面。

## 能力清单

- **意图路由**：本地 Ollama 小模型分类（问答 / 改代码 / 执行命令 / 解释文档 / 闲聊），关键词规则兜底。
- **分层记忆**：SQLite 存储会话历史与长期记忆；组装上下文时注入近期历史与相关长期记忆，结束对话后自动抽取长期记忆；上下文按 token 预算裁剪历史轮次、记忆条数与检索切片。
- **RAG 分库检索**：内置语言知识库（Python 种子）与自建文档库隔离；多格式解析器、父子切块、BGE 本地嵌入、FAISS 索引，统一检索合并去重、标签过滤、单篇删除。
- **沙箱执行**：子进程隔离运行代码，支持 Python / Node.js / PowerShell，限制超时 / 工作目录 / 输出长度，结果并入上下文供大模型作答；前端代码块可一键送沙箱运行并回显结果。
- **流式对话**：后端 SSE 逐字返回（meta / delta / done 事件），前端气泡流式渲染。
- **多会话管理**：新建、切换、重命名、删除会话；知识库支持路径 / 上传入库、单次解析、标签过滤、列表删除。

## 技术栈与落地版本（本机已核验）

| 层 | 技术 | 落地版本 |
|---|---|---|
| Web 框架 | FastAPI + Uvicorn | FastAPI 0.165.0 / Uvicorn 0.54.0 |
| 编排 | LangChain / LangGraph | LangChain 1.4.7（沿用，不回退）/ LangGraph 1.2.17 |
| 向量库 / 嵌入 | FAISS + BGE 本地嵌入 | faiss-cpu 1.16.1 / sentence-transformers 6.3.0 / torch 2.15.0 / numpy 2.5.5 |
| 本地意图模型 | Ollama | `qwen2.5:1.5b`（`http://localhost:11434`） |
| 云端主模型 | DeepSeek | `deepseek-chat`，`https://api.deepseek.com` |
| 记忆 / 存储 | SQLite | 零外部服务 |
| 前端 | Vue 3 + Vite + Element Plus | Vue 3.5.13 / Element Plus 2.9.1 / Vite 6.4.6 / @vitejs/plugin-vue 5.2.1 |
| 运行时 | Python / Node | 后端 Python 3.14.8；Node v22.23.2 / npm 10.9.8 |

## 环境前置（本机已核验）

| 项 | 说明 |
|---|---|
| 后端 conda 环境 | `langchain1.2`（Python 3.14.8），位于 `F:\LangChain\Miniconda3\envs\langchain1.2` |
| 沙箱 conda 环境 | `code_assistant_sandbox`（Python 3.13.18），位于 `F:\LangChain\Miniconda3\envs\code_assistant_sandbox` |
| Ollama | 已安装并在线，意图模型 `qwen2.5:1.5b`（缺模型时执行 `ollama pull qwen2.5:1.5b`） |
| 云端密钥 | 系统级环境变量 `DEEPSEEK_API_KEY`（代码优先读取；兼容回退旧名 `DEEPSEEK_APIKEY`）。**勿在代码或 `.env` 中填写真实密钥并提交** |
| 嵌入模型 | `BAAI/bge-small-zh-v1.5`（512 维），本地离线加载；首次经 HF 镜像 `https://hf-mirror.com` 下载并缓存 |
| Node | v22.23.2 / npm 10.9.8；npm 源走淘宝镜像 `https://registry.npmmirror.com` |

## 目录结构

```
基于python实现的智能代码助手/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI 入口、CORS、路由挂载、启动初始化
│   │   ├── config.py            # 环境变量、路径、模型名、超时与检索参数
│   │   ├── api/                 # 路由：chat、sessions、memory、intent、rag、execute
│   │   ├── core/                # LangGraph 状态图、状态结构、数据模型
│   │   ├── llm/                 # 自研 DeepSeek Provider、提示词模板
│   │   ├── router/              # 意图路由（Ollama 分类 + 关键词规则兜底）
│   │   ├── memory/              # SQLite 连接、会话/记忆仓储、记忆服务
│   │   ├── rag/                  # 分库、切块、嵌入、解析器、检索调度、入库
│   │   ├── sandbox/             # 沙箱执行器与执行限制
│   │   └── services/             # 对话链路组装与调度
│   ├── data/                     # 运行时数据（不入库）：内置/自建索引、沙箱工作区、SQLite
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── api/                  # 后端接口封装（fetch + SSE 解析）
│   │   ├── components/           # 会话列表、消息气泡、聊天输入、知识库面板
│   │   ├── views/                # 聊天视图、知识库视图
│   │   ├── App.vue / main.js / style.css
│   ├── package.json / package-lock.json
│   ├── vite.config.js            # dev 端口 5173，`/api` 代理到 127.0.0.1:8000
│   └── index.html
├── docs/
├── 需求文档.md
└── README.md
```

## 后端搭建

### 1. 创建环境并安装依赖

后端与沙箱使用两个独立 conda 环境（沙箱环境用于隔离执行用户代码，不装后端 Web 依赖）。

```powershell
# 后端环境（示例，环境名以本机 langchain1.2 为准）
conda create -n langchain1.2 python=3.14
conda activate langchain1.2
cd backend
pip install -r requirements.txt
```

### 2. 环境变量

复制 `backend/.env.example` 为 `backend/.env`，按需调整；密钥保留为空，由系统级环境变量提供。关键项：

- `DEEPSEEK_API_KEY`：云端主模型密钥（系统级已存在，留空即可）。
- `DEEPSEEK_BASE_URL` / `DEEPSEEK_MODEL`：主模型接入地址与模型名。
- `OLLAMA_BASE_URL` / `INTENT_MODEL`：本地意图模型接入。
- `CORS_ORIGINS`：前端来源（默认 5173 端口）。

### 3. 启动

嵌入模型首次加载需访问 HF 镜像，先设置 `HF_ENDPOINT`：

```powershell
$env:HF_ENDPOINT="https://hf-mirror.com"
cd backend
conda run -n langchain1.2 uvicorn app.main:app --host 127.0.0.1 --port 8000
```

- 健康检查：`GET http://127.0.0.1:8000/health`
- 接口文档：`http://127.0.0.1:8000/docs`

## 前端搭建

```powershell
cd frontend
npm install --registry=https://registry.npmmirror.com   # 已锁定 package-lock.json
npm run dev      # 开发，http://127.0.0.1:5173
npm run build    # 生产构建，产物 dist/
```

前端通过 Vite 代理把 `/api` 转发到后端 `127.0.0.1:8000`，需先启动后端。

## 沙箱执行环境

- Python 代码在专用 conda 环境 `code_assistant_sandbox` 中运行，后端直接调用其解释器 `F:\LangChain\Miniconda3\envs\code_assistant_sandbox\python.exe`（不经 `conda run`，避免 stdout 缓冲）；Node.js 与 PowerShell 按 PATH 解析 `node` / `pwsh`。
- 支持语言：Python（`python/py`）、Node.js（`node/js/javascript`）、Shell/PowerShell（`shell/bash/sh/ps1/powershell`，Windows 上统一交 PowerShell 执行）。
- 执行限制：超时默认 10s、工作目录限定 `backend/data/sandbox_workspace`、标准输出截断默认 4000 字符。
- Python 子进程以隔离模式启动，脚本头部在解释器内把 stdout/stderr 重配置为 UTF-8，避免 Windows GBK 中文乱码。
- 沙箱内需要的第三方库，在对应解释器环境内单独补装，不影响后端环境。

## 主要接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET / POST | `/api/sessions` | 会话列表 / 新建 |
| GET / PATCH / DELETE | `/api/sessions/{id}` | 会话详情 / 重命名 / 删除 |
| POST | `/api/chat` | SSE 流式对话（body：`session_id`、`message`） |
| GET | `/api/memory` | 长期记忆列表 |
| POST | `/api/intent` | 意图分类测试 |
| GET | `/api/rag/documents` | 自建库文档列表（可按标签过滤） |
| POST | `/api/rag/ingest/path` / `/api/rag/ingest/upload` | 本机路径 / 上传文件入库 |
| POST | `/api/rag/parse/path` / `/api/rag/parse/upload` | 单次解析（不入库） |
| GET | `/api/rag/search` | 统一检索测试 |
| DELETE | `/api/rag/documents/{id}` | 单篇删除 |
| POST | `/api/execute` | 沙箱执行代码（body：`code`、`language`，支持 Python/Node/PowerShell） |
| GET | `/health` | 健康检查 |

## 版本管理

- 远程仓库：https://github.com/xinxin-cmd-commen/smart-code-assistant ，默认分支 `main`，直接在 `main` 开发推送，不开分支、不做 PR。
- 提交节奏：每个实施步骤完成后立即 `git add` → 提交 → 推送，不积压多步统一提交。
- 提交信息前缀：`feat:`（新功能）/ `fix:`（缺陷修复）/ `docs:`（文档）/ `chore:`（工程配置）/ `refactor:`（重构），后接简短中文说明。

## 不入库产物（已在 `.gitignore` 忽略）

`.env` 等密钥文件（仅保留 `.env.example`）、`__pycache__/`、前端 `node_modules/` 与 `dist/`、SQLite 数据库、FAISS 二进制索引与元数据、沙箱工作区、上传临时文件、IDE 与系统临时文件。

## 已知限制

- 消息气泡按围栏代码块分段展示并附「运行」按钮，但 Markdown 标题 / 加粗 / 行内代码暂未做语法渲染与高亮。
- 长期记忆按「类型 + 内容完全一致」精确去重，不做语义级重复判定。
- 沙箱支持 Python / Node.js / PowerShell；其它语言（如 Java、Go）为预留能力。

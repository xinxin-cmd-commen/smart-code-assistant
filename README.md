# 智能代码助手（smart-code-assistant）

基于 Python 的智能代码助手：本地意图路由 + 云端大模型生成 + 本地知识库检索 + 隔离沙箱执行，前端为 Vue 3 聊天界面。

## 技术栈

- 后端：FastAPI、LangChain 1.4.7、LangGraph、FAISS、SQLite、Ollama（本地意图分类）、DeepSeek（云端主模型）
- 前端：Vue 3 + Vite + Element Plus
- 沙箱：专用 conda 环境 `code_assistant_sandbox` 子进程执行

## 环境前置（本机已核验）

| 项 | 说明 |
|---|---|
| 后端 conda 环境 | `langchain1.2`（Python 3.14.8） |
| 沙箱 conda 环境 | `code_assistant_sandbox`（Python 3.13.18） |
| Ollama | `http://localhost:11434`，意图模型 `qwen2.5:1.5b` |
| 密钥 | 环境变量 `DEEPSEEK_API_KEY`（系统级，已存在；代码兼容回退 `DEEPSEEK_APIKEY`） |
| Node | v22.23.2 / npm 10.9.8 |

## 目录结构

```
├── backend/
│   ├── app/            # FastAPI 应用（api/core/llm/router/memory/rag/sandbox/services）
│   ├── data/           # 内置/自建知识库索引与运行时数据（不入库）
│   ├── scripts/        # 种子初始化与导入脚本
│   ├── requirements.txt
│   └── .env.example
├── frontend/           # Vue 3 + Vite 前端
├── docs/
└── 需求文档.md
```

## 启动后端

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- 健康检查：`GET /health`
- OpenAPI 文档：`/docs`

## 版本管理

远程仓库：https://github.com/xinxin-cmd-commen/smart-code-assistant ，默认分支 `main`。
每个实施步骤完成后提交并推送，提交信息使用 `feat:/fix:/docs:/chore:/refactor:` 前缀。

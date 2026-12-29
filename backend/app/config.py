"""全局配置：环境变量、路径、模型名、超时与检索参数。

密钥只从环境变量读取，不硬编码、不提交仓库。
"""

from functools import lru_cache
from pathlib import Path
import os

from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/ 目录
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # ===== DeepSeek 主模型 =====
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"
    # 字段名映射环境变量 DEEPSEEK_API_KEY；实际取值在 api_key_resolved 中兼容回退 DEEPSEEK_APIKEY
    deepseek_api_key: str = ""

    # ===== Ollama 本地意图路由模型 =====
    ollama_base_url: str = "http://localhost:11434"
    intent_model: str = "qwen2.5:1.5b"

    # ===== 沙箱执行 =====
    conda_root: str = r"F:\LangChain\Miniconda3"
    sandbox_env: str = "code_assistant_sandbox"
    sandbox_timeout: int = 10
    sandbox_max_output: int = 4000
    sandbox_work_dir: str = str(DATA_DIR / "sandbox_workspace")
    # Node / Shell 解释器（按 PATH 解析；Shell 在 Windows 上走 PowerShell）
    node_exe: str = "node"
    shell_exe: str = "pwsh"

    @property
    def sandbox_python(self) -> str:
        """沙箱环境 Python 解释器绝对路径。"""
        return str(Path(self.conda_root) / "envs" / self.sandbox_env / "python.exe")

    # ===== 记忆 / 检索 =====
    recent_turns: int = 6
    memory_topk: int = 5
    rag_topk: int = 5
    embedding_model: str = "BAAI/bge-small-zh-v1.5"

    # ===== 上下文长度预算（字符近似 token，超出按优先级裁剪）=====
    history_char_budget: int = 3600
    memory_char_budget: int = 900
    rag_char_budget: int = 1500

    # ===== 跨域（前端 Vite 默认端口）=====
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def api_key_resolved(self) -> str:
        """读取 DeepSeek 密钥：优先 DEEPSEEK_API_KEY，回退 DEEPSEEK_APIKEY。"""
        return (
            self.deepseek_api_key
            or os.getenv("DEEPSEEK_API_KEY", "")
            or os.getenv("DEEPSEEK_APIKEY", "")
        )

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

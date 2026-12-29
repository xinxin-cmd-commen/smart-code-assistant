"""沙箱代码执行器：子进程隔离运行多语言代码。

限制：执行超时、工作目录限定在 sandbox_workspace、输出长度截断。
抽象接口 BaseExecutor 预留，后续可替换为容器 / 远程隔离实现。
支持语言：Python（专用 conda 环境）、Node.js、PowerShell（Shell）。
"""

import os
import subprocess
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

from app.config import get_settings
from app.sandbox.limits import ensure_work_dir, resolve_safe_script_path, truncate_output

settings = get_settings()

# 注入脚本头部：隔离模式（-I）会忽略 PYTHON* 环境变量，这里在解释器内
# 直接把 stdout/stderr 重配置为 UTF-8，避免 Windows 控制台 GBK 导致中文乱码。
_PY_HEADER = (
    "import sys\n"
    "for _s in (sys.stdout, sys.stderr):\n"
    "    try:\n"
    "        _s.reconfigure(encoding='utf-8', errors='replace')\n"
    "    except Exception:\n"
    "        pass\n"
)

# 语言别名 -> 标准语言标识
LANG_ALIASES: dict[str, str] = {
    "python": "python",
    "py": "python",
    "python3": "python",
    "javascript": "node",
    "js": "node",
    "node": "node",
    "nodejs": "node",
    "jsx": "node",
    "shell": "shell",
    "bash": "shell",
    "sh": "shell",
    "zsh": "shell",
    "powershell": "powershell",
    "ps1": "powershell",
    "ps": "powershell",
    "pwsh": "powershell",
}

# 各语言脚本扩展名与解释器命令（命令名按 PATH 解析）
_LANG_SPEC: dict[str, dict] = {
    "python": {"ext": ".py", "header": _PY_HEADER},
    "node": {"ext": ".js", "header": ""},
    "powershell": {"ext": ".ps1", "header": ""},
    # Windows 无 bash，shell 脚本统一交 PowerShell 执行
    "shell": {"ext": ".ps1", "header": ""},
}


def normalize_language(language: str | None) -> str:
    """把围栏标注（python/js/bash/ps1 等）归一化为标准语言标识；未知回退 python。"""
    if not language:
        return "python"
    return LANG_ALIASES.get(language.strip().lower(), "python")


@dataclass
class ExecutionResult:
    """代码执行结果。"""

    status: str  # success / error / timeout
    stdout: str = ""
    stderr: str = ""
    exit_code: int | None = None
    message: str = ""
    language: str = "python"

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "stdout": self.stdout,
            "stderr": self.stderr,
            "exit_code": self.exit_code,
            "message": self.message,
            "language": self.language,
        }


class BaseExecutor(ABC):
    """执行器抽象接口，后续可替换为容器 / 远程隔离实现。"""

    @abstractmethod
    def run(self, code: str, language: str = "python") -> ExecutionResult:
        """执行一段代码，返回 ExecutionResult。"""


class SubprocessExecutor(BaseExecutor):
    """子进程执行器：按语言选择解释器，限定工作目录与超时。"""

    def __init__(self, python_exe: str, node_exe: str, shell_exe: str, timeout: int | None = None):
        self.python_exe = python_exe
        self.node_exe = node_exe
        self.shell_exe = shell_exe
        self.timeout = timeout or settings.sandbox_timeout

    def _command(self, language: str, script_path: Path) -> list[str]:
        if language == "python":
            return [self.python_exe, "-I", str(script_path)]
        if language == "node":
            return [self.node_exe, str(script_path)]
        # powershell / shell
        return [self.shell_exe, "-NoProfile", "-File", str(script_path)]

    def run(self, code: str, language: str = "python") -> ExecutionResult:
        language = normalize_language(language)
        spec = _LANG_SPEC[language]
        if not code or not code.strip():
            return ExecutionResult(status="error", message="待执行代码为空", language=language)

        work_dir = ensure_work_dir()
        script_path = resolve_safe_script_path(f"sandbox_{uuid.uuid4().hex}{spec['ext']}")
        script_path.write_text(spec["header"] + code, encoding="utf-8")

        env = os.environ.copy()
        env["PYTHONUTF8"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"

        try:
            proc = subprocess.run(
                self._command(language, script_path),
                cwd=str(work_dir),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=self.timeout,
                env=env,
            )
        except subprocess.TimeoutExpired:
            self._cleanup(script_path)
            return ExecutionResult(
                status="timeout",
                message=f"执行超时（超过 {self.timeout} 秒），进程已终止",
                language=language,
            )
        except FileNotFoundError as e:
            self._cleanup(script_path)
            return ExecutionResult(
                status="error",
                message=f"沙箱解释器不可用（{language}）: {e}",
                language=language,
            )
        except Exception as e:  # noqa: BLE001 - 执行层统一兜底，不阻断主服务
            self._cleanup(script_path)
            return ExecutionResult(status="error", message=f"子进程启动失败: {e}", language=language)

        self._cleanup(script_path)

        stdout = truncate_output(proc.stdout or "")
        stderr = truncate_output(proc.stderr or "")

        if proc.returncode == 0:
            return ExecutionResult(
                status="success",
                stdout=stdout,
                stderr=stderr,
                exit_code=proc.returncode,
                message="执行成功",
                language=language,
            )
        return ExecutionResult(
            status="error",
            stdout=stdout,
            stderr=stderr,
            exit_code=proc.returncode,
            message=f"执行失败（退出码 {proc.returncode}）",
            language=language,
        )

    @staticmethod
    def _cleanup(script_path: Path) -> None:
        if script_path.exists():
            script_path.unlink()


_executor: BaseExecutor | None = None


def get_executor() -> BaseExecutor:
    """获取默认子进程执行器单例。"""
    global _executor
    if _executor is None:
        _executor = SubprocessExecutor(
            python_exe=settings.sandbox_python,
            node_exe=settings.node_exe,
            shell_exe=settings.shell_exe,
        )
    return _executor

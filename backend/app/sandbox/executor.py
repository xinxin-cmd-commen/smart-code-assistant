"""沙箱代码执行器：专用 conda 环境子进程运行 Python 代码。

限制：执行超时、工作目录限定在 sandbox_workspace、输出长度截断。
抽象接口 BaseExecutor 预留，后续可替换为容器隔离实现。
"""

import os
import subprocess
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path

from app.config import get_settings
from app.sandbox.limits import ensure_work_dir, resolve_safe_script_path, truncate_output

settings = get_settings()

# 注入脚本头部：隔离模式（-I）会忽略 PYTHON* 环境变量，这里在解释器内
# 直接把 stdout/stderr 重配置为 UTF-8，避免 Windows 控制台 GBK 导致中文乱码。
_CODE_HEADER = (
    "import sys\n"
    "for _s in (sys.stdout, sys.stderr):\n"
    "    try:\n"
    "        _s.reconfigure(encoding='utf-8', errors='replace')\n"
    "    except Exception:\n"
    "        pass\n"
)



@dataclass
class ExecutionResult:
    """代码执行结果。"""

    status: str  # success / error / timeout
    stdout: str = ""
    stderr: str = ""
    exit_code: int | None = None
    message: str = ""

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "stdout": self.stdout,
            "stderr": self.stderr,
            "exit_code": self.exit_code,
            "message": self.message,
        }


class BaseExecutor(ABC):
    """执行器抽象接口，后续可替换为容器 / 远程隔离实现。"""

    @abstractmethod
    def run(self, code: str) -> ExecutionResult:
        """执行一段 Python 代码，返回 ExecutionResult。"""


class CondaSubprocessExecutor(BaseExecutor):
    """在专用 conda 环境子进程中执行 Python 代码。"""

    def __init__(self, python_exe: str, timeout: int | None = None):
        self.python_exe = python_exe
        self.timeout = timeout or settings.sandbox_timeout

    def run(self, code: str) -> ExecutionResult:
        if not code or not code.strip():
            return ExecutionResult(status="error", message="待执行代码为空")

        work_dir = ensure_work_dir()
        script_path = resolve_safe_script_path(f"sandbox_{uuid.uuid4().hex}.py")
        script_path.write_text(_CODE_HEADER + code, encoding="utf-8")

        # 子进程强制 UTF-8 输出，避免 Windows 控制台 GBK 乱码
        env = os.environ.copy()
        env["PYTHONUTF8"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"

        try:
            proc = subprocess.run(
                [self.python_exe, "-I", str(script_path)],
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
            )
        except FileNotFoundError as e:
            self._cleanup(script_path)
            return ExecutionResult(
                status="error",
                message=f"沙箱解释器不可用: {self.python_exe} ({e})",
            )
        except Exception as e:  # noqa: BLE001 - 执行层统一兜底，不阻断主服务
            self._cleanup(script_path)
            return ExecutionResult(status="error", message=f"子进程启动失败: {e}")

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
            )
        return ExecutionResult(
            status="error",
            stdout=stdout,
            stderr=stderr,
            exit_code=proc.returncode,
            message=f"执行失败（退出码 {proc.returncode}）",
        )

    @staticmethod
    def _cleanup(script_path: Path) -> None:
        if script_path.exists():
            script_path.unlink()


_executor: BaseExecutor | None = None


def get_executor() -> BaseExecutor:
    """获取默认执行器单例（conda 子进程）。"""
    global _executor
    if _executor is None:
        _executor = CondaSubprocessExecutor(settings.sandbox_python)
    return _executor

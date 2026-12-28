"""沙箱执行限制：超时、工作目录、输出长度截断。"""

from pathlib import Path

from app.config import get_settings

settings = get_settings()

# 输出截断标记（超出最大长度时追加）
TRUNCATE_MARK = "\n...[输出已截断]"


def truncate_output(text: str, max_len: int | None = None) -> str:
    """按字符数截断输出；超长时追加截断标记。"""
    max_len = max_len or settings.sandbox_max_output
    if text is None:
        return ""
    if len(text) <= max_len:
        return text
    return text[:max_len] + TRUNCATE_MARK


def ensure_work_dir() -> Path:
    """确保沙箱工作目录存在并返回其路径。"""
    work_dir = Path(settings.sandbox_work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    return work_dir


def resolve_safe_script_path(script_name: str) -> Path:
    """把脚本名限定在沙箱工作目录内，阻止路径逃逸。"""
    work_dir = ensure_work_dir()
    candidate = (work_dir / script_name).resolve()
    if not str(candidate).startswith(str(work_dir.resolve())):
        raise ValueError("脚本路径越界：不允许访问沙箱工作目录之外的位置")
    return candidate

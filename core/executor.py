"""core/executor.py — 沙箱执行器。

通过 subprocess 在隔离进程中执行 LLM 生成的代码，捕获输出和错误。
不使用 exec()，不做 retry。
"""

import subprocess
import sys
import tempfile
import time
from pathlib import Path


def execute(code: str, timeout: int = 30) -> dict:
    """在隔离的子进程中执行 LLM 生成的 Python 代码。

    Args:
        code: 待执行的 Python 代码字符串。
        timeout: 执行超时秒数，默认 30 秒。

    Returns:
        包含以下键的字典：
        - success (bool): 是否执行成功（returncode == 0 且无超时）
        - output_files (list[str]): 生成的 HTML/PNG 文件路径列表
        - error (str): 失败时的 stderr / 超时信息；成功时为空字符串
        - latency (float): 执行耗时（秒）
    """
    # 将代码写入临时 .py 文件
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".py", encoding="utf-8", delete=False
    ) as tmp:
        tmp.write(code)
        tmp_path = Path(tmp.name)

    start = time.monotonic()
    try:
        result = subprocess.run(
            [sys.executable, str(tmp_path)],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        latency = time.monotonic() - start
        success = result.returncode == 0
        error = result.stderr.strip() if not success else ""
    except subprocess.TimeoutExpired:
        latency = time.monotonic() - start
        success = False
        error = f"执行超时（>{timeout}s）"
    finally:
        tmp_path.unlink(missing_ok=True)

    output_files = _collect_output_files() if success else []

    return {
        "success": success,
        "output_files": output_files,
        "error": error,
        "latency": round(latency, 3),
    }


def _collect_output_files() -> list[str]:
    """扫描 outputs/ 目录，返回所有 HTML 和 PNG 文件路径。

    Returns:
        outputs/ 下所有 .html 和 .png 文件的路径字符串列表。
    """
    outputs_dir = Path("outputs")
    if not outputs_dir.exists():
        return []
    return [
        str(p)
        for p in sorted(outputs_dir.iterdir())
        if p.suffix.lower() in (".html", ".png")
    ]

"""experiment/run_experiment.py — 对比实验主脚本。

读取 tasks.yaml，对每个任务依次跑 structured 和 bare 两种模式，
流程：ingest → build_prompt → generate_code → execute，
结果保存到 experiment/results/{task_id}_{mode}/。
"""

import json
import logging
import shutil
import sys
from pathlib import Path

import yaml

# 将项目根目录加入 sys.path，使绝对导入生效
_PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(_PROJECT_ROOT))

from core.executor import execute
from core.llm_client import generate_code, get_last_usage
from core.prompt_builder import build_prompt
from data.ingestor import ingest

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)

_TASKS_PATH = Path(__file__).parent / "tasks.yaml"
_RESULTS_DIR = Path(__file__).parent / "results"
_OUTPUTS_DIR = _PROJECT_ROOT / "outputs"
_DATA_ROOT = _PROJECT_ROOT / "data" / "raw"


def _load_tasks(tasks_path: Path) -> list[dict]:
    """从 YAML 文件加载实验任务列表。

    Args:
        tasks_path: tasks.yaml 的路径。

    Returns:
        任务字典列表。
    """
    with tasks_path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data.get("tasks", [])


def _clear_outputs() -> None:
    """清空 outputs/ 目录，避免上一次运行的文件被误收集。"""
    if _OUTPUTS_DIR.exists():
        shutil.rmtree(_OUTPUTS_DIR)
    _OUTPUTS_DIR.mkdir(parents=True)


def _save_results(
    result_dir: Path,
    code: str,
    exec_result: dict,
    token_usage: dict,
) -> None:
    """将本次运行的代码、输出文件和元数据保存到结果目录。

    Args:
        result_dir: 目标结果目录（已创建）。
        code: LLM 生成的 Python 代码字符串。
        exec_result: executor.execute() 返回的结果字典。
        token_usage: llm_client.get_last_usage() 返回的 token 用量字典。
    """
    # 保存生成代码
    (result_dir / "generated.py").write_text(code, encoding="utf-8")

    # 将 outputs/ 中的 HTML/PNG 复制到结果目录
    saved_maps: list[str] = []
    for src in exec_result.get("output_files", []):
        src_path = Path(src)
        if src_path.exists():
            dst = result_dir / src_path.name
            shutil.copy2(src_path, dst)
            saved_maps.append(str(dst))

    # 元数据 JSON
    meta = {
        "success": exec_result["success"],
        "latency_sec": exec_result["latency"],
        "error": exec_result.get("error", ""),
        "token_usage": token_usage,
        "output_maps": saved_maps,
    }
    (result_dir / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def run_experiment(tasks_path: Path = _TASKS_PATH) -> None:
    """执行所有实验任务，保存结果。

    Args:
        tasks_path: tasks.yaml 文件路径，默认为 experiment/tasks.yaml。
    """
    tasks = _load_tasks(tasks_path)
    if not tasks:
        logger.warning("tasks.yaml 中没有找到任何任务，退出。")
        return

    _RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    total = sum(len(t.get("modes", [])) for t in tasks)
    done = 0

    for task in tasks:
        task_id: str = task["task_id"]
        dataset: str = task["dataset"]
        filename: str = task["file"]
        user_prompt: str = task["user_prompt"].strip()
        modes: list[str] = task.get("modes", ["structured", "bare"])

        file_path = _DATA_ROOT / dataset / filename
        if not file_path.exists():
            logger.error("[%s] 数据文件不存在：%s，跳过。", task_id, file_path)
            continue

        logger.info("[%s] 开始 ingest：%s", task_id, file_path.name)
        try:
            data_info = ingest(str(file_path))
        except Exception as exc:
            logger.error("[%s] ingest 失败：%s，跳过。", task_id, exc)
            continue

        for mode in modes:
            run_label = f"{task_id}_{mode}"
            result_dir = _RESULTS_DIR / run_label
            result_dir.mkdir(parents=True, exist_ok=True)

            logger.info("[%s] 构建 prompt（mode=%s）", run_label, mode)
            messages = build_prompt(user_prompt, data_info, mode)

            logger.info("[%s] 调用 LLM 生成代码", run_label)
            try:
                code = generate_code(messages)
            except Exception as exc:
                logger.error("[%s] generate_code 失败：%s", run_label, exc)
                (result_dir / "meta.json").write_text(
                    json.dumps(
                        {"success": False, "error": str(exc), "token_usage": {}},
                        ensure_ascii=False,
                        indent=2,
                    ),
                    encoding="utf-8",
                )
                done += 1
                continue

            token_usage = get_last_usage()

            logger.info("[%s] 执行生成代码", run_label)
            _clear_outputs()
            exec_result = execute(code)

            if exec_result["success"]:
                logger.info("[%s] 执行成功，耗时 %.2fs", run_label, exec_result["latency"])
            else:
                logger.warning("[%s] 执行失败：%s", run_label, exec_result["error"])

            _save_results(result_dir, code, exec_result, token_usage)
            done += 1
            logger.info("[%s] 结果已保存（%d/%d）", run_label, done, total)

    logger.info("实验完成，共 %d 次运行，结果保存在 %s", done, _RESULTS_DIR)


if __name__ == "__main__":
    run_experiment()

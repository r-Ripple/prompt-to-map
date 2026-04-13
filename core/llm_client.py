"""core/llm_client.py — Anthropic API 统一封装。

所有对 Anthropic API 的调用必须经过此文件，其他模块不得直接 import anthropic。
API Key 从环境变量 ANTHROPIC_API_KEY 读取。
"""
from dotenv import load_dotenv
load_dotenv()
import logging
import os
import re

import anthropic

# 模型常量
_MODEL_SONNET = "claude-sonnet-4-20250514"
_MODEL_HAIKU = "claude-haiku-4-5-20251001"

_client: anthropic.Anthropic | None = None
_last_usage: dict = {}

logger = logging.getLogger(__name__)


def _get_client() -> anthropic.Anthropic:
    """懒加载 Anthropic 客户端（单例）。

    Returns:
        已初始化的 Anthropic 客户端实例。
    """
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    return _client


def get_last_usage() -> dict:
    """返回最近一次 API 调用的 token 用量。

    Returns:
        包含 model、input_tokens、output_tokens 的字典；无调用历史时返回空字典。
    """
    return dict(_last_usage)


def _log_usage(fn_name: str, model: str, usage: anthropic.types.Usage) -> None:
    """将 token 用量记录到日志。

    Args:
        fn_name: 调用函数名，用于标识日志来源。
        model: 使用的模型 ID。
        usage: Anthropic 响应中的 usage 对象。
    """
    global _last_usage
    _last_usage = {
        "model": model,
        "input_tokens": usage.input_tokens,
        "output_tokens": usage.output_tokens,
    }
    logger.info(
        "[%s] model=%s input_tokens=%d output_tokens=%d",
        fn_name,
        model,
        usage.input_tokens,
        usage.output_tokens,
    )


def generate_code(messages: list, model: str = _MODEL_SONNET) -> str:
    """调用 Sonnet 生成地图代码，返回提取出的纯 Python 代码字符串。

    Args:
        messages: Anthropic messages 格式的列表。
        model: 使用的模型 ID，默认为 Sonnet。

    Returns:
        提取出的 Python 代码字符串；若未找到代码块则返回完整响应文本。
    """
    client = _get_client()
    response = client.messages.create(
        model=model,
        max_tokens=4096,
        messages=messages,
    )
    _log_usage("generate_code", model, response.usage)
    text = response.content[0].text
    # 提取 ```python ... ``` 块
    match = re.search(r"```python\s*(.*?)```", text, re.DOTALL)
    return match.group(1).strip() if match else text.strip()


def classify_intent(text: str) -> str:
    """调用 Haiku 做意图分类，返回地图类型关键词。

    Args:
        text: 用户的自然语言描述。

    Returns:
        地图类型关键词，如 choropleth / heatmap / point_map。
    """
    client = _get_client()
    response = client.messages.create(
        model=_MODEL_HAIKU,
        max_tokens=32,
        messages=[
            {
                "role": "user",
                "content": (
                    "判断以下描述想要制作哪种地图，只输出一个词："
                    "choropleth（分级填色）、heatmap（热力图）或 point_map（点图）。\n"
                    f"描述：{text}"
                ),
            }
        ],
    )
    _log_usage("classify_intent", _MODEL_HAIKU, response.usage)
    return response.content[0].text.strip()


def summarize_schema(schema_text: str) -> str:
    """调用 Haiku 生成数据集语义描述（一句话）。

    Args:
        schema_text: 包含文件名、行数、字段列表等信息的纯文本。

    Returns:
        一句话的数据集语义描述。
    """
    client = _get_client()
    response = client.messages.create(
        model=_MODEL_HAIKU,
        max_tokens=128,
        messages=[
            {
                "role": "user",
                "content": (
                    "用一句话描述以下地理数据集的内容和用途：\n"
                    f"{schema_text}"
                ),
            }
        ],
    )
    _log_usage("summarize_schema", _MODEL_HAIKU, response.usage)
    return response.content[0].text.strip()

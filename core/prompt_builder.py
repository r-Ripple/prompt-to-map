"""core/prompt_builder.py — 结构化 prompt 组装器。

根据用户描述 + ingestor 输出，组装 structured 或 bare 两种版本的 prompt，
供 llm_client.generate_code 使用。
"""

from pathlib import Path

# few_shot 目录中文件名与地图类型关键词的映射
_FEW_SHOT_DIR = Path(__file__).parent.parent / "prompts" / "few_shot"
_SYSTEM_PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "system_prompt.txt"

# 关键词 → few_shot 文件名（不含扩展名）
_KEYWORD_MAP: dict[str, str] = {
    "choropleth": "choropleth",
    "分级": "choropleth",
    "填色": "choropleth",
    "heatmap": "heatmap",
    "热力": "heatmap",
    "密度": "heatmap",
    "point": "point_map",
    "点图": "point_map",
    "散点": "point_map",
    "标注": "point_map",
}


def _load_system_prompt() -> str:
    """读取 prompts/system_prompt.txt 的内容。

    Returns:
        系统提示文本字符串。
    """
    return _SYSTEM_PROMPT_PATH.read_text(encoding="utf-8")


def _format_schema(data_info: dict) -> str:
    """将 ingestor 返回的 data_info 格式化为自然语言 schema 描述。

    Args:
        data_info: ingest() 返回的字典。

    Returns:
        适合注入 prompt 的纯文本描述。
    """
    lines = [
        "## Dataset Information",
        f"- File path (use this exact path when reading data): {data_info['file_path']}",
        f"- File type: {data_info['file_type']}",
        f"- Geometry type: {data_info['geometry_type'] or 'None'}",
        f"- CRS: {data_info['crs'] or 'None'}",
        f"- Row count: {data_info['row_count']}",
    ]
    if data_info.get("bbox"):
        bbox = data_info["bbox"]
        lines.append(f"- Bounding box (minx,miny,maxx,maxy): {[round(v, 4) for v in bbox]}")
    if data_info.get("semantic_summary"):
        lines.append(f"- Data description: {data_info['semantic_summary']}")

    lines.append("- Column list:")
    for col in data_info.get("columns", []):
        col_desc = f"  - {col['name']} ({col['dtype']})"
        if col.get("sample_values"):
            col_desc += f", sample values: {col['sample_values']}"
        if col["dtype"] == "numeric" and col.get("min") is not None:
            col_desc += f", range: {col['min']} ~ {col['max']}"
        lines.append(col_desc)

    return "\n".join(lines)


def _select_few_shot(user_description: str) -> str | None:
    """根据用户描述中的关键词，选取最相关的 few_shot 示例文本。

    Args:
        user_description: 用户的自然语言制图需求。

    Returns:
        匹配到的 few_shot 示例文本；若无匹配则返回 None。
    """
    desc_lower = user_description.lower()
    for keyword, filename in _KEYWORD_MAP.items():
        if keyword in desc_lower:
            shot_path = _FEW_SHOT_DIR / f"{filename}.txt"
            if shot_path.exists():
                return shot_path.read_text(encoding="utf-8")
    return None


def build_prompt(
    user_description: str,
    data_info: dict,
    mode: str,
) -> list:
    """组装 Anthropic messages 格式的 prompt 列表。

    structured 模式组装顺序：
      1. system_prompt.txt 作为 system message
      2. schema 描述注入 user message 开头
      3. 选取最相关的 few_shot 示例追加到 user message
      4. 拼接用户原始描述

    bare 模式：
      只传用户原始描述 + 数据文件路径 + 输出目录要求，
      不包含 schema、few-shot 或系统 prompt，用作实验对照组。

    Args:
        user_description: 用户的自然语言制图需求。
        data_info: ingest() 返回的数据描述字典。
        mode: "structured" 或 "bare"。

    Returns:
        Anthropic messages 格式的列表，可直接传给 llm_client.generate_code。

    Raises:
        ValueError: mode 不是 "structured" 或 "bare" 时抛出。
    """
    if mode == "bare":
        bare_content = (
            f"Data file path: {data_info['file_path']}\n"
            f"Output requirement: save the map as outputs/map.html and ensure the outputs/ directory exists.\n"
            f"IMPORTANT: All text visible on the map (title, legend labels, tooltips, popups) MUST be in English.\n\n"
            f"{user_description}"
        )
        return [{"role": "user", "content": bare_content}]

    if mode == "structured":
        system_text = _load_system_prompt()
        schema_text = _format_schema(data_info)
        few_shot_text = _select_few_shot(user_description)

        user_parts = [schema_text]
        if few_shot_text:
            user_parts.append(few_shot_text)
        user_parts.append(f"## Mapping Requirements\n{user_description}")

        return [
            {"role": "user", "content": system_text + "\n\n" + "\n\n".join(user_parts)},
        ]

    raise ValueError(f"不支持的 mode：{mode!r}，只接受 'structured' 或 'bare'")

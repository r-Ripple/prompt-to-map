"""data/ingestor.py — 数据读取与 schema 自动推断。

DATA_ROOT 是唯一需要修改的路径配置。
"""

from pathlib import Path

import pandas as pd
import geopandas as gpd

from core.llm_client import summarize_schema

# ★ 如果数据放在其他位置，只改这一行
DATA_ROOT = r"data/raw"


def _classify_dtype(series: pd.Series) -> str:
    """将 pandas Series 分类为 numeric / categorical / geometry。

    Args:
        series: 待分类的列。

    Returns:
        "geometry"、"numeric" 或 "categorical"。
    """
    if hasattr(series, "geom_type"):
        return "geometry"
    if pd.api.types.is_numeric_dtype(series):
        return "numeric"
    return "categorical"


def _get_sample_values(series: pd.Series) -> list:
    """取前 3 个非空值作为样本。

    Args:
        series: 目标列。

    Returns:
        最多 3 个非空值组成的列表。
    """
    return series.dropna().head(3).tolist()


def _extract_columns(df: pd.DataFrame) -> list:
    """从 DataFrame 提取所有非 geometry 列的元数据。

    Args:
        df: GeoDataFrame 或普通 DataFrame。

    Returns:
        列元数据字典的列表，每项包含 name、dtype、sample_values，
        numeric 列额外含 min、max。
    """
    columns = []
    for col in df.columns:
        dtype = _classify_dtype(df[col])
        if dtype == "geometry":
            continue  # geometry 列单独处理
        entry: dict = {
            "name": col,
            "dtype": dtype,
            "sample_values": _get_sample_values(df[col]),
        }
        if dtype == "numeric" and not df[col].isna().all():
            entry["min"] = float(df[col].min())
            entry["max"] = float(df[col].max())
        columns.append(entry)
    return columns


def ingest(file_path: str) -> dict:
    """读取地理或表格数据文件，推断 schema，返回标准化描述字典。

    Args:
        file_path: 文件路径（绝对或相对），支持 .geojson / .shp / .csv。

    Returns:
        包含以下键的字典：
        - file_path (str): 原始路径
        - file_type (str): geojson / shp / csv
        - geometry_type (str | None): Point / Polygon / LineString / None
        - crs (str | None): 转换后的 CRS，如 EPSG:4326
        - bbox (list | None): [minx, miny, maxx, maxy]
        - row_count (int): 行数
        - columns (list): 各列元数据
        - semantic_summary (str): Haiku 生成的一句话描述
    """
    path = Path(file_path)
    suffix = path.suffix.lower().lstrip(".")

    if suffix in ("geojson", "shp"):
        df: gpd.GeoDataFrame = gpd.read_file(path)
        # 统一转换到 EPSG:4326
        if df.crs is not None and df.crs.to_epsg() != 4326:
            df = df.to_crs(epsg=4326)
        crs = str(df.crs) if df.crs is not None else "unknown"
        geometry_type = str(df.geom_type.iloc[0]) if len(df) > 0 else None
        bbox = list(df.total_bounds)  # [minx, miny, maxx, maxy]
        file_type = suffix

    elif suffix == "csv":
        df = pd.read_csv(path)
        crs = None
        geometry_type = None
        bbox = None
        file_type = "csv"

    else:
        raise ValueError(f"不支持的文件类型：{suffix}（仅支持 geojson / shp / csv）")

    columns = _extract_columns(df)

    # 组装 schema 文本，交给 Haiku 生成语义摘要
    col_names = [c["name"] for c in columns]
    schema_text = (
        f"文件名：{path.name}\n"
        f"行数：{len(df)}\n"
        f"几何类型：{geometry_type}\n"
        f"坐标系：{crs}\n"
        f"字段列表：{col_names}"
    )
    semantic_summary = summarize_schema(schema_text)

    return {
        "file_path": str(path),
        "file_type": file_type,
        "geometry_type": geometry_type,
        "crs": crs,
        "bbox": bbox,
        "row_count": len(df),
        "columns": columns,
        "semantic_summary": semantic_summary,
    }

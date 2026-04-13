"""app/main.py — Streamlit 界面。

用户上传数据文件，输入自然语言描述，一键生成地图。
"""

import sys
import tempfile
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

# 确保项目根目录在 sys.path 中，以支持绝对导入
_ROOT = Path(__file__).parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from core.executor import execute
from core.llm_client import generate_code
from core.prompt_builder import build_prompt
from data.ingestor import ingest

# ──────────────────────────────────────────────
# 页面配置
# ──────────────────────────────────────────────

st.set_page_config(
    page_title="Prompt-to-Map",
    page_icon="🗺️",
    layout="wide",
)

st.title("🗺️ Prompt-to-Map")
st.caption("上传地理数据文件，用自然语言描述你想要的地图，系统自动生成。")

# ──────────────────────────────────────────────
# 辅助函数
# ──────────────────────────────────────────────

_UPLOAD_DIR = _ROOT / "data" / "raw" / "_uploads"


def _save_upload(uploaded_file) -> Path:
    """将 Streamlit 上传的文件保存到 data/raw/_uploads/，返回保存路径。

    Args:
        uploaded_file: st.file_uploader 返回的文件对象。

    Returns:
        保存后的 Path 对象。
    """
    _UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    dest = _UPLOAD_DIR / uploaded_file.name
    dest.write_bytes(uploaded_file.getvalue())
    return dest


def _render_output(result: dict) -> None:
    """根据执行结果渲染地图输出。

    Args:
        result: executor.execute() 返回的字典。
    """
    if not result["success"]:
        st.error(f"执行失败（{result['latency']}s）")
        st.code(result["error"], language="text")
        return

    st.success(f"执行成功（{result['latency']}s）")

    output_files: list[str] = result["output_files"]
    if not output_files:
        st.warning("代码运行成功，但未在 outputs/ 目录下发现 HTML 或 PNG 文件。")
        return

    for fpath in output_files:
        p = Path(fpath)
        if p.suffix.lower() == ".html":
            html_content = p.read_text(encoding="utf-8")
            components.html(html_content, height=600, scrolling=True)
        elif p.suffix.lower() == ".png":
            st.image(str(p), use_container_width=True)


# ──────────────────────────────────────────────
# 侧边栏
# ──────────────────────────────────────────────

with st.sidebar:
    st.header("1. 上传数据")
    uploaded_file = st.file_uploader(
        "支持 GeoJSON / SHP / CSV",
        type=["geojson", "shp", "csv"],
        help="SHP 文件请只上传 .shp；ingestor 会自动处理。",
    )

    data_info: dict | None = None

    if uploaded_file is not None:
        saved_path = _save_upload(uploaded_file)
        with st.spinner("正在读取数据并推断 schema…"):
            try:
                data_info = ingest(str(saved_path))
            except Exception as exc:
                st.error(f"读取失败：{exc}")
                data_info = None

        if data_info is not None:
            st.success("数据加载成功")
            st.markdown(f"**数据描述：** {data_info.get('semantic_summary', '—')}")
            st.markdown(
                f"- 类型：`{data_info['file_type']}`　"
                f"行数：`{data_info['row_count']}`　"
                f"几何：`{data_info['geometry_type'] or '无'}`"
            )

            # 字段列表预览
            st.markdown("**字段列表：**")
            col_rows = [
                {
                    "字段名": c["name"],
                    "类型": c["dtype"],
                    "样本值": str(c.get("sample_values", [])),
                }
                for c in data_info.get("columns", [])
            ]
            st.dataframe(col_rows, use_container_width=True, hide_index=True)

    st.divider()

    st.header("2. Prompt 模式")
    mode = st.radio(
        "选择实验模式",
        options=["structured", "bare"],
        index=0,
        help=(
            "**structured**：附带 system prompt、schema 注入、few-shot 示例。\n\n"
            "**bare**：仅传用户描述，作为对照组。"
        ),
    )

# ──────────────────────────────────────────────
# 主区域
# ──────────────────────────────────────────────

st.header("3. 描述你想要的地图")
user_description = st.text_area(
    label="自然语言描述",
    placeholder="例如：用分级填色图展示各区的人口密度，颜色越深代表密度越高",
    height=120,
)

generate_btn = st.button(
    "🚀 生成地图",
    type="primary",
    disabled=(uploaded_file is None or data_info is None or not user_description.strip()),
)

if generate_btn:
    with st.spinner("正在调用 LLM 生成代码…"):
        try:
            messages = build_prompt(
                user_description=user_description,
                data_info=data_info,
                mode=mode,
            )
            code = generate_code(messages)
        except Exception as exc:
            st.error(f"代码生成失败：{exc}")
            st.stop()

    with st.expander("查看生成的代码", expanded=False):
        st.code(code, language="python")

    with st.spinner("正在执行代码（最多 30 秒）…"):
        result = execute(code, timeout=30)

    st.header("4. 输出地图")
    _render_output(result)

    if not result["success"]:
        with st.expander("查看错误详情", expanded=True):
            st.code(result["error"], language="text")

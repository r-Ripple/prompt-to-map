"""app/main_en.py — Streamlit UI (English version).

Upload a geospatial data file, describe the map you want in natural language,
and the system generates it automatically.
"""

import sys
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

# Ensure the project root is on sys.path for absolute imports
_ROOT = Path(__file__).parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from core.executor import execute
from core.llm_client import generate_code
from core.prompt_builder import build_prompt
from data.ingestor import ingest

# ──────────────────────────────────────────────
# Page config
# ──────────────────────────────────────────────

st.set_page_config(
    page_title="Prompt-to-Map",
    page_icon="🗺️",
    layout="wide",
)

st.title("🗺️ Prompt-to-Map")
st.caption("Upload a geospatial data file, describe the map you want, and the system generates it automatically.")

# ──────────────────────────────────────────────
# Helper functions
# ──────────────────────────────────────────────

_UPLOAD_DIR = _ROOT / "data" / "raw" / "_uploads"


def _save_upload(uploaded_file) -> Path:
    """Save a Streamlit-uploaded file to data/raw/_uploads/ and return its path.

    Args:
        uploaded_file: File object returned by st.file_uploader.

    Returns:
        Path to the saved file.
    """
    _UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    dest = _UPLOAD_DIR / uploaded_file.name
    dest.write_bytes(uploaded_file.getvalue())
    return dest


def _render_output(result: dict) -> None:
    """Render map output based on execution result.

    Args:
        result: Dictionary returned by executor.execute().
    """
    if not result["success"]:
        st.error(f"Execution failed ({result['latency']}s)")
        st.code(result["error"], language="text")
        return

    st.success(f"Execution succeeded ({result['latency']}s)")

    output_files: list[str] = result["output_files"]
    if not output_files:
        st.warning("Code ran successfully, but no HTML or PNG files were found in outputs/.")
        return

    for fpath in output_files:
        p = Path(fpath)
        if p.suffix.lower() == ".html":
            html_content = p.read_text(encoding="utf-8")
            components.html(html_content, height=600, scrolling=True)
        elif p.suffix.lower() == ".png":
            st.image(str(p), use_container_width=True)


# ──────────────────────────────────────────────
# Sidebar
# ──────────────────────────────────────────────

with st.sidebar:
    st.header("1. Upload Data")
    uploaded_file = st.file_uploader(
        "Supports GeoJSON / SHP / CSV",
        type=["geojson", "shp", "csv"],
        help="For SHP files, upload only the .shp file; the ingestor handles the rest automatically.",
    )

    data_info: dict | None = None

    if uploaded_file is not None:
        saved_path = _save_upload(uploaded_file)
        with st.spinner("Reading data and inferring schema…"):
            try:
                data_info = ingest(str(saved_path))
            except Exception as exc:
                st.error(f"Failed to read file: {exc}")
                data_info = None

        if data_info is not None:
            st.success("Data loaded successfully")
            st.markdown(f"**Summary:** {data_info.get('semantic_summary', '—')}")
            st.markdown(
                f"- Type: `{data_info['file_type']}`  "
                f"Rows: `{data_info['row_count']}`  "
                f"Geometry: `{data_info['geometry_type'] or 'None'}`"
            )

            st.markdown("**Fields:**")
            col_rows = [
                {
                    "Field": c["name"],
                    "Type": c["dtype"],
                    "Sample Values": str(c.get("sample_values", [])),
                }
                for c in data_info.get("columns", [])
            ]
            st.dataframe(col_rows, use_container_width=True, hide_index=True)

    st.divider()

    st.header("2. Prompt Mode")
    mode = st.radio(
        "Select experiment mode",
        options=["structured", "bare"],
        index=0,
        help=(
            "**structured**: Includes system prompt, schema injection, and few-shot examples.\n\n"
            "**bare**: Only the user description is passed — used as a control group."
        ),
    )

# ──────────────────────────────────────────────
# Main area
# ──────────────────────────────────────────────

st.header("3. Describe Your Map")
user_description = st.text_area(
    label="Natural language description",
    placeholder="e.g. Show population density by district using a choropleth map — darker colours mean higher density",
    height=120,
)

generate_btn = st.button(
    "🚀 Generate Map",
    type="primary",
    disabled=(uploaded_file is None or data_info is None or not user_description.strip()),
)

if generate_btn:
    with st.spinner("Calling LLM to generate code…"):
        try:
            messages = build_prompt(
                user_description=user_description,
                data_info=data_info,
                mode=mode,
            )
            code = generate_code(messages)
        except Exception as exc:
            st.error(f"Code generation failed: {exc}")
            st.stop()

    with st.expander("View generated code", expanded=False):
        st.code(code, language="python")

    with st.spinner("Executing code (up to 30 seconds)…"):
        result = execute(code, timeout=30)

    st.header("4. Map Output")
    _render_output(result)

    if not result["success"]:
        with st.expander("View error details", expanded=True):
            st.code(result["error"], language="text")

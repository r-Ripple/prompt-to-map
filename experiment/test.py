"""experiment/test.py — 快速冒烟测试，验证 ingest → build_prompt → generate_code 链路。

不执行生成代码（跳过 executor），只验证各模块能正常导入和返回。
用法：
    conda activate prompt_to_map
    python experiment/test.py
"""

import sys
from pathlib import Path

_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(_ROOT))

from data.ingestor import ingest
from core.prompt_builder import build_prompt
from core.llm_client import generate_code


def main() -> None:
    """运行冒烟测试：ingest → build_prompt → generate_code。"""
    file_path = _ROOT / "data" / "raw" / "dataset_2" / "MasterPlan2019SubzoneBoundaryNoSeaGEOJSON.geojson"
    if not file_path.exists():
        print(f"[SKIP] 数据文件不存在：{file_path}")
        return

    print("1. ingest ...")
    data_info = ingest(str(file_path))
    print(f"   rows={data_info['row_count']}, geometry={data_info['geometry_type']}")
    print(f"   summary={data_info['semantic_summary']}")

    user_prompt = "请制作一张按子区域面积（SHAPE.AREA）着色的分级填色地图，并添加图例和标题。"

    print("2. build_prompt (structured) ...")
    messages = build_prompt(user_prompt, data_info, mode="structured")
    print(f"   messages[0] content length={len(messages[0]['content'])} chars")

    print("3. generate_code ...")
    code = generate_code(messages)
    print(f"   code length={len(code)} chars")
    print("--- generated code (first 10 lines) ---")
    for line in code.splitlines()[:10]:
        print("  ", line)

    print("\n[OK] 冒烟测试通过")


if __name__ == "__main__":
    main()

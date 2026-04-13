  Prompt-to-Map 技术报告                                                                                                                                                                                                                                                                                                                                                                                                                                                                                
  1. 项目概述                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           
  Prompt-to-Map 是一个自动化地理空间可视化系统，允许用户上传地理数据文件（GeoJSON / SHP / CSV）并用自然语言描述所需地图，由系统自动完成数据读取、代码生成、沙箱执行，最终输出可交互的 HTML 或静态 PNG 地图，全程无需用户手动编写任何代码。

  核心实验目标是比较"结构化提示词"（含系统提示、Schema 注入、少样本示例）与"裸提示词"（仅用户描述）在地图生成任务上的效果差异。

  ---
  2. 架构与结构

  D:\NUS\prompt_to_map/
  ├── app/
  │   └── main.py                  # Streamlit Web 界面（交互入口）
  ├── core/
  │   ├── llm_client.py            # Anthropic API 统一封装
  │   ├── prompt_builder.py        # 提示词组装（structured / bare 两种模式）
  │   └── executor.py              # 子进程沙箱执行器
  ├── data/
  │   ├── ingestor.py              # 数据读取与 Schema 推断
  │   └── raw/
  │       ├── dataset_1/           # NYC Citi Bike CSV 数据
  │       └── dataset_2/           # 新加坡总体规划 GeoJSON 数据
  ├── experiment/
  │   ├── tasks.yaml               # 6 个实验任务定义
  │   ├── run_experiment.py        # 批量对比实验运行器
  │   └── test.py                  # 冒烟测试脚本
  ├── outputs/                     # 单次运行地图输出目录
  ├── prompts/
  │   ├── system_prompt.txt        # LLM 角色与约束定义
  │   └── few_shot/
  │       ├── choropleth.txt       # 分级填色示例
  │       ├── heatmap.txt          # 热力图示例
  │       ├── point_map.txt        # 散点图示例
  │       ├── multilayer.txt       # 多图层叠加示例
  │       └── point_heatmap.txt    # 点图+热力图示例
  ├── PLAN.md                      # 架构规划文档
  ├── CLAUDE.md                    # Claude Code 行为约定
  └── requirements.txt             # Python 依赖清单

  组件职责概览

  ┌──────────────────────────────┬────────┬───────────────────────────────────┐
  │             组件             │  层级  │               职责                │
  ├──────────────────────────────┼────────┼───────────────────────────────────┤
  │ app/main.py                  │ 接入层 │ 用户交互，文件上传，结果渲染      │
  ├──────────────────────────────┼────────┼───────────────────────────────────┤
  │ data/ingestor.py             │ 数据层 │ 文件解析、Schema 提取、CRS 标准化 │
  ├──────────────────────────────┼────────┼───────────────────────────────────┤
  │ core/prompt_builder.py       │ 提示层 │ 多段提示词组装                    │
  ├──────────────────────────────┼────────┼───────────────────────────────────┤
  │ core/llm_client.py           │ AI 层  │ API 调用、代码提取、Token 追踪    │
  ├──────────────────────────────┼────────┼───────────────────────────────────┤
  │ core/executor.py             │ 执行层 │ 子进程沙箱运行生成代码            │
  ├──────────────────────────────┼────────┼───────────────────────────────────┤
  │ experiment/run_experiment.py │ 实验层 │ 批量任务运行与结果持久化          │
  └──────────────────────────────┴────────┴───────────────────────────────────┘

  ---
  3. 执行流程

  3.1 Web 模式（app/main.py）

  用户上传文件
      → ingest(file_path)               # 解析数据，推断 Schema
      → [展示字段列表与数据摘要]
      → 用户填写自然语言描述 + 选择模式
      → build_prompt(desc, data_info, mode)   # 组装提示词
      → generate_code(messages)         # 调用 Sonnet 生成 Python 代码
      → execute(code, timeout=30)       # 子进程执行
      → 渲染 HTML / PNG 输出

  3.2 实验模式（experiment/run_experiment.py）

  读取 tasks.yaml（6 个任务）
      └─ 对每个 task × mode（structured / bare）：
          ├─ ingest(dataset_file)
          ├─ build_prompt(user_prompt, data_info, mode)
          ├─ generate_code(messages)
          ├─ _clear_outputs()
          ├─ execute(code, timeout=30)
          └─ _save_results(generated.py, map.html, meta.json)

  总运行次数：6 任务 × 2 模式 = 12 次 API 调用

  ---
  4. 核心模块

  4.1 data/ingestor.py — 数据摄入器

  负责将原始地理文件转换为统一的 data_info 字典，作为下游所有模块的数据源。

  关键函数 ingest(file_path: str) → dict：
  1. 按扩展名分流读取（.geojson/.shp → GeoPandas；.csv → Pandas）
  2. 检查并强制转换 CRS 至 EPSG:4326
  3. 提取几何类型、边界框（bbox）、行数
  4. 逐列分析类型（几何 / 数值 / 分类）、样本值、min/max
  5. 调用 Haiku 生成数据集语义摘要

  返回示例：
  {
    "file_type": "geojson",
    "geometry_type": "Polygon",
    "crs": "EPSG:4326",
    "bbox": [103.60, 1.16, 104.09, 1.47],
    "row_count": 332,
    "columns": [
      {"name": "SUBZONE_N", "dtype": "categorical", "sample_values": ["MARINA SOUTH", ...]},
      {"name": "SHAPE.AREA", "dtype": "numeric", "min": 12345.6, "max": 8901234.5}
    ],
    "semantic_summary": "新加坡2019年总体规划子区域边界数据，含332个子区域的空间范围和属性信息。"
  }

  ---
  4.2 core/prompt_builder.py — 提示词组装器

  根据模式生成不同结构的 messages 列表，传递给 LLM。

  build_prompt(user_description, data_info, mode) → list：

  - bare 模式（实验对照组）：
  [{"role": "user", "content": user_description}]
  - structured 模式（实验组）：
  [{"role": "user", "content":
      system_text +          # 系统提示（角色、规则、输出格式）
      "\n\n" + schema_text + # Schema 注入（字段名、类型、样本值）
      "\n\n" + few_shot +    # 少样本示例（按关键词自动匹配）
      "\n\n## 制图需求\n" + user_description
  }]

  少样本匹配逻辑（_select_few_shot）：
  扫描用户描述中的关键词，映射到对应示例文件：

  _KEYWORD_MAP = {
      "choropleth": "choropleth", "分级": "choropleth", "填色": "choropleth",
      "heatmap": "heatmap",       "热力": "heatmap",    "密度": "heatmap",
      "point": "point_map",       "点图": "point_map",  "散点": "point_map",
  }

  ---
  4.3 core/llm_client.py — API 统一封装

  项目中唯一允许 import anthropic 的文件，其他模块通过此文件间接调用 API。

  ┌───────────────────────────────┬────────┬────────────────────────┬────────────┐
  │             函数              │  模型  │          用途          │ 最大 Token │
  ├───────────────────────────────┼────────┼────────────────────────┼────────────┤
  │ generate_code(messages)       │ Sonnet │ 生成地图 Python 代码   │ 4096       │
  ├───────────────────────────────┼────────┼────────────────────────┼────────────┤
  │ classify_intent(text)         │ Haiku  │ 分类地图意图（一个词） │ 32         │
  ├───────────────────────────────┼────────┼────────────────────────┼────────────┤
  │ summarize_schema(schema_text) │ Haiku  │ 生成数据集语义摘要     │ 128        │
  └───────────────────────────────┴────────┴────────────────────────┴────────────┘

  代码提取逻辑：
  pattern = r"```python\s*(.*?)```"
  match = re.search(pattern, response_text, re.DOTALL)
  # 若无代码块则降级返回完整响应

  Token 追踪：
  每次 API 调用后更新 _last_usage，供实验模块写入 meta.json。

  ---
  4.4 core/executor.py — 沙箱执行器

  execute(code: str, timeout: int = 30) → dict：

  # 写入临时文件
  with tempfile.NamedTemporaryFile(suffix=".py", ...) as f:
      f.write(code.encode())
      result = subprocess.run(
          [sys.executable, f.name],
          capture_output=True, timeout=timeout
      )

  返回结构：
  {
    "success": True/False,
    "output_files": ["outputs/map.html"],  # 扫描 outputs/ 目录
    "error": "",                           # stderr 或超时信息
    "latency": 3.42                        # 执行耗时（秒）
  }

  设计要点：
  - 不使用 exec()（安全风险）
  - 子进程隔离，不影响主进程状态
  - 30 秒超时防止死循环
  - 执行失败时 stderr 完整保存，便于调试

  ---
  5. 数据处理流程

  原始文件（.geojson / .shp / .csv）
      ↓
  geopandas.read_file() / pandas.read_csv()
      ↓
  CRS 检查：若非 EPSG:4326 → .to_crs(epsg=4326)
      ↓
  逐列分析：
    - 几何列 → 提取 geometry_type、bbox
    - 数值列 → 提取 min、max、3 个样本值
    - 分类列 → 提取 3 个样本值
      ↓
  调用 summarize_schema(schema_text) → Haiku 生成语义摘要
      ↓
  data_info 字典（传递给 prompt_builder）
      ↓
  Schema 格式化为自然语言（注入提示词）
      ↓
  LLM 生成代码（仅使用 data_info 中的列名，不假设任何字段）
      ↓
  subprocess 执行 → 读取 data/raw/ → 写出 outputs/

  ---
  6. LLM 集成

  6.1 调用链路

  ingestor.py ──→ llm_client.summarize_schema()   [Haiku, max 128 tokens]
  prompt_builder.py ──→ (不直接调用 LLM)
  llm_client.generate_code() ──→ Anthropic API    [Sonnet, max 4096 tokens]
  llm_client.classify_intent() ──→ Anthropic API  [Haiku, max 32 tokens]（备用）

  6.2 System Prompt 关键内容（prompts/system_prompt.txt）

  - 角色：专业地理空间 Python 开发者，熟悉 Folium、GeoPandas、Matplotlib
  - 必用库：folium（交互图 → HTML）、geopandas（数据处理）、matplotlib（静态图）
  - CRS 规则：读取后立即 .to_crs(epsg=4326)
  - 输出规范：
    - 交互图 → outputs/map.html（Folium）
    - 静态图 → outputs/map.png（dpi=150）
    - 必须包含图例和标题
  - 禁止行为：网络请求、读取 data/raw/ 之外的路径、使用非 Schema 字段、exec()/eval()
  - 输出格式：仅输出一个 ```python ``` 代码块，无额外说明

  6.3 少样本示例覆盖范围

  ┌───────────────────┬─────────────┬───────────────────────────────────────────────────┐
  │       文件        │  地图类型   │                     演示重点                      │
  ├───────────────────┼─────────────┼───────────────────────────────────────────────────┤
  │ choropleth.txt    │ 分级填色图  │ Folium Choropleth + GeoJsonTooltip + LayerControl │
  ├───────────────────┼─────────────┼───────────────────────────────────────────────────┤
  │ heatmap.txt       │ 热力图      │ HeatMap 插件，radius/blur/opacity 参数            │
  ├───────────────────┼─────────────┼───────────────────────────────────────────────────┤
  │ point_map.txt     │ 散点图      │ CircleMarker 迭代 + Popup 点击弹窗                │
  ├───────────────────┼─────────────┼───────────────────────────────────────────────────┤
  │ multilayer.txt    │ 多图层叠加  │ FeatureGroup 底图 + 点位叠加 + LayerControl       │
  ├───────────────────┼─────────────┼───────────────────────────────────────────────────┤
  │ point_heatmap.txt │ 点图+热力图 │ 按数值列着色散点 + 密度热力图                     │
  └───────────────────┴─────────────┴───────────────────────────────────────────────────┘

  ---
  7. 关键算法与逻辑

  7.1 Schema 格式化（prompt_builder._format_schema）

  将 data_info 字典转换为结构化自然语言，让 LLM 准确了解数据：

  ## 数据集信息
  - 文件：MasterPlan2019SubzoneBoundaryNoSeaGEOJSON.geojson
  - 类型：geojson
  - 几何类型：Polygon
  - 坐标系：EPSG:4326
  - 行数：332
  - 范围（minx,miny,maxx,maxy）：[103.60, 1.16, 104.09, 1.47]
  - 数据描述：新加坡2019年总体规划子区域边界...
  - 字段列表：
    - SUBZONE_N（categorical），样本值：['MARINA SOUTH', 'DOWNTOWN CORE', ...]
    - SHAPE.AREA（numeric），样本值：[12345.6, ...]，范围：8234.1~9012345.8

  关键设计：LLM 从此 Schema 取列名，不假设任何字段，避免幻觉列名错误。

  7.2 实验结果保存（experiment/_save_results）

  experiment/results/{task_id}_{mode}/
  ├── generated.py       # 供代码审查
  ├── map.html / map.png # 供可视化检查
  └── meta.json          # 量化指标

  meta.json 示例：
  {
    "success": true,
    "latency_sec": 4.27,
    "error": "",
    "token_usage": {
      "model": "claude-sonnet-4-20250514",
      "input_tokens": 2341,
      "output_tokens": 892
    },
    "output_maps": ["experiment/results/task_01_structured/map.html"]
  }

  7.3 输出文件收集（executor._collect_output_files）

  每次执行前调用 _clear_outputs() 清空 outputs/ 目录，再扫描 .html 和 .png 后缀文件，确保收集的是本次运行的新产物。

  ---
  8. 输入与输出

  8.1 输入

  ┌────────────────────────┬────────────────────────┬────────────────┐
  │          来源          │          类型          │      说明      │
  ├────────────────────────┼────────────────────────┼────────────────┤
  │ 用户上传文件           │ .geojson / .shp / .csv │ 地理或表格数据 │
  ├────────────────────────┼────────────────────────┼────────────────┤
  │ 用户文字描述           │ 自然语言（支持中英文） │ 制图需求说明   │
  ├────────────────────────┼────────────────────────┼────────────────┤
  │ 模式选择               │ structured 或 bare     │ 提示词策略     │
  ├────────────────────────┼────────────────────────┼────────────────┤
  │ tasks.yaml（实验模式） │ YAML                   │ 批量任务定义   │
  └────────────────────────┴────────────────────────┴────────────────┘

  8.2 输出

  ┌────────────┬─────────────────────────────────────┬───────────────────────────────┐
  │    产物    │                路径                 │             说明              │
  ├────────────┼─────────────────────────────────────┼───────────────────────────────┤
  │ 交互地图   │ outputs/map.html                    │ 基于 Leaflet.js，可缩放、点击 │
  ├────────────┼─────────────────────────────────────┼───────────────────────────────┤
  │ 静态地图   │ outputs/map.png                     │ Matplotlib 渲染，dpi=150      │
  ├────────────┼─────────────────────────────────────┼───────────────────────────────┤
  │ 生成代码   │ experiment/results/.../generated.py │ 实验模式保存                  │
  ├────────────┼─────────────────────────────────────┼───────────────────────────────┤
  │ 实验元数据 │ experiment/results/.../meta.json    │ 成功率、延迟、Token 用量      │
  └────────────┴─────────────────────────────────────┴───────────────────────────────┘

  ---
  9. 依赖库说明

  ┌───────────────┬──────────┬───────────────────────────────────────────┐
  │      库       │ 版本要求 │                   用途                    │
  ├───────────────┼──────────┼───────────────────────────────────────────┤
  │ anthropic     │ ≥0.25.0  │ Claude API 客户端，调用 Sonnet/Haiku 模型 │
  ├───────────────┼──────────┼───────────────────────────────────────────┤
  │ geopandas     │ ≥0.14.0  │ 读取 GeoJSON/SHP，坐标系转换，几何操作    │
  ├───────────────┼──────────┼───────────────────────────────────────────┤
  │ folium        │ ≥0.15.0  │ 生成基于 Leaflet.js 的交互式 HTML 地图    │
  ├───────────────┼──────────┼───────────────────────────────────────────┤
  │ pandas        │ ≥2.0.0   │ CSV 读取，表格数据操作                    │
  ├───────────────┼──────────┼───────────────────────────────────────────┤
  │ matplotlib    │ ≥3.8.0   │ 静态地图渲染（PNG 输出）                  │
  ├───────────────┼──────────┼───────────────────────────────────────────┤
  │ shapely       │ ≥2.0.0   │ 几何对象操作（geopandas 底层依赖）        │
  ├───────────────┼──────────┼───────────────────────────────────────────┤
  │ pyproj        │ ≥3.6.0   │ 坐标参考系转换（geopandas 底层依赖）      │
  ├───────────────┼──────────┼───────────────────────────────────────────┤
  │ streamlit     │ ≥1.32.0  │ Web 界面框架，文件上传与地图渲染          │
  ├───────────────┼──────────┼───────────────────────────────────────────┤
  │ pyyaml        │ ≥6.0     │ 解析 tasks.yaml 实验任务配置              │
  ├───────────────┼──────────┼───────────────────────────────────────────┤
  │ python-dotenv │ —        │ 从 .env 文件加载 ANTHROPIC_API_KEY        │
  └───────────────┴──────────┴───────────────────────────────────────────┘

  ---
  附：数据集说明

  ┌───────────┬───────────────────────────────────────────────────┬─────────┬───────────────────────────────────────────────────────┐
  │  数据集   │                       文件                        │  格式   │                         内容                          │
  ├───────────┼───────────────────────────────────────────────────┼─────────┼───────────────────────────────────────────────────────┤
  │ dataset_1 │ 202602-citibike-tripdata_2.csv                    │ CSV     │ NYC Citi Bike 骑行记录，含起止经纬度、用户类型        │
  ├───────────┼───────────────────────────────────────────────────┼─────────┼───────────────────────────────────────────────────────┤
  │ dataset_2 │ MasterPlan2019SubzoneBoundaryNoSeaGEOJSON.geojson │ GeoJSON │ 新加坡2019总体规划，332个子区域多边形，含面积、区域名 │
  └───────────┴───────────────────────────────────────────────────┴─────────┴───────────────────────────────────────────────────────┘

# PLAN.md — Prompt-to-Map 项目施工图

## 项目定位
用户上传数据文件 + 自然语言描述 → 系统一次性输出地图，无追问。
实验目标：对比「结构化prompt」vs「裸prompt」在两个数据集上的制图质量差异。

---

## 目录结构

```
prompt_to_map/
├── data/
│   ├── raw/                  ← ★ 把你的数据文件放在这里
│   │   ├── dataset_1/        ← 第一个数据集的所有文件（GeoJSON/CSV/SHP等）
│   │   └── dataset_2/        ← 第二个数据集的所有文件
│   └── ingestor.py           ← 数据读取与schema自动推断
│
├── core/
│   ├── llm_client.py         ← Anthropic API封装
│   ├── prompt_builder.py     ← 结构化prompt组装器
│   └── executor.py           ← 沙箱执行器
│
├── prompts/
│   ├── system_prompt.txt     ← 角色定义、库约定、CRS规则
│   └── few_shot/
│       ├── choropleth.txt    ← choropleth示例（输入→输出代码）
│       ├── heatmap.txt       ← heatmap示例
│       └── point_map.txt     ← 点图示例
│
├── experiment/
│   ├── tasks.yaml            ← 实验任务定义（每个数据集各若干条）
│   ├── run_experiment.py     ← 跑对比实验的主脚本
│   └── results/              ← 实验输出（地图HTML/PNG + 日志JSON）
│
├── app/
│   └── main.py               ← Streamlit界面
│
├── outputs/                  ← 非实验的单次运行输出
│
├── PLAN.md                   ← 本文件
├── CLAUDE.md                 ← Claude Code行为约定
└── requirements.txt
```

---

## ★ 文件路径修改说明

**只需要改一个地方：`data/ingestor.py` 顶部的 `DATA_ROOT` 变量。**

```python
# data/ingestor.py 第1行
DATA_ROOT = r"data/raw"   # ← 如果你的数据放在其他位置，改这里的路径
```

数据集子目录名称可以任意，ingestor会自动扫描 `DATA_ROOT` 下的所有子目录。
文件名不需要改，ingestor按扩展名自动识别 `.geojson` / `.shp` / `.csv`。

---

## 模块详细设计

### `data/ingestor.py`

**职责：** 读取用户指定的数据文件，自动推断schema，返回标准化的数据描述字典。无需用户提前填写任何元信息。

**函数签名：**
```python
def ingest(file_path: str) -> dict:
    """
    输入：文件路径（绝对或相对）
    输出：{
        "file_path": str,          # 原始路径
        "file_type": str,          # geojson / shp / csv
        "geometry_type": str,      # Point / Polygon / LineString / None
        "crs": str,                # 原始CRS，如 EPSG:4326
        "bbox": list,              # [minx, miny, maxx, maxy]
        "row_count": int,
        "columns": [               # 所有字段
            {
                "name": str,
                "dtype": str,      # numeric / categorical / geometry
                "sample_values": list,   # 前3个非空值
                "min": float,      # 仅numeric
                "max": float       # 仅numeric
            }
        ],
        "semantic_summary": str    # Haiku生成的一句话数据描述
    }
    """
```

**处理逻辑：**
1. 按扩展名用 GeoPandas 或 Pandas 读取
2. SHP文件自动转换CRS到 EPSG:4326
3. 提取结构信息（纯代码，不调用LLM）
4. 调用Haiku生成 `semantic_summary`（唯一的Haiku调用）
5. 返回字典，写入临时缓存供后续模块使用

---

### `core/prompt_builder.py`

**职责：** 根据用户描述 + ingestor输出，组装两种版本的prompt，用于对比实验。

**函数签名：**
```python
def build_prompt(
    user_description: str,
    data_info: dict,
    mode: str   # "structured" 或 "bare"
) -> list:
    """
    返回 Anthropic messages格式的列表
    structured模式：system_prompt + schema injection + few_shot + user描述
    bare模式：只有user描述（实验对照组）
    """
```

**structured模式的组装顺序：**
1. `system_prompt.txt` 的内容作为system message
2. 将 `data_info` 格式化为自然语言的schema描述，注入到user message开头
3. 从 `few_shot/` 选取最相关的一个示例（按用户描述中的关键词匹配）
4. 拼接用户原始描述

**bare模式：**
只传用户的原始描述，不附加任何系统信息，作为实验基线。

---

### `core/llm_client.py`

**职责：** 统一封装所有Anthropic API调用，其他模块不直接调用API。

**函数签名：**
```python
def generate_code(messages: list, model: str = "claude-sonnet-4-20250514") -> str:
    """调用Sonnet生成地图代码，返回提取出的纯Python代码字符串"""

def classify_intent(text: str) -> str:
    """调用Haiku做意图分类，返回地图类型关键词"""

def summarize_schema(schema_text: str) -> str:
    """调用Haiku生成数据集语义描述"""
```

**约定：**
- API Key从环境变量 `ANTHROPIC_API_KEY` 读取，不硬编码
- 代码提取统一用正则匹配 ```python ... ``` 块
- 所有调用记录token用量到日志

---

### `core/executor.py`

**职责：** 在隔离的subprocess中执行LLM生成的代码，捕获输出和错误。

**函数签名：**
```python
def execute(code: str, timeout: int = 30) -> dict:
    """
    输出：{
        "success": bool,
        "output_files": list,   # 生成的HTML/PNG路径
        "error": str,           # 失败时的traceback
        "latency": float        # 执行耗时（秒）
    }
    """
```

**实现约定：**
- 用 `subprocess.run` 执行，不用 `exec()`
- 代码写入临时 `.py` 文件再运行
- 超时用 `timeout` 参数控制
- 本项目不做retry（产品模式下一次输出，失败直接展示错误信息）

---

### `prompts/system_prompt.txt`

需要你在此文件里定义以下内容（Claude Code会创建模板，你再补充）：
- LLM角色：地理空间Python开发者
- 必须使用的库：Folium、GeoPandas、Matplotlib
- 默认CRS：EPSG:4326，遇到其他CRS自动转换
- 输出规范：保存为 `outputs/map.html`（交互）或 `outputs/map.png`（静态）
- 禁止行为：不得访问网络、不得读取 `data/raw/` 以外的文件

---

### `experiment/tasks.yaml`

每条任务的结构：
```yaml
- task_id: "task_01"
  dataset: "dataset_1"          # 对应 data/raw/ 下的子目录名
  file: "xxx.geojson"           # 具体文件名，你填写
  user_prompt: "..."            # 用自然语言描述想要的地图
  map_type: "choropleth"        # 用于few-shot选择
  modes: ["structured", "bare"] # 两种模式都跑
```

初步实验建议：每个数据集设计3条任务（共6条），每条跑两种模式，共12次生成。

---

### `experiment/run_experiment.py`

**执行逻辑：**
1. 读取 `tasks.yaml`
2. 对每个任务，依次跑 `structured` 和 `bare` 两种模式
3. 每次运行：ingest → build_prompt → generate_code → execute
4. 结果保存到 `experiment/results/{task_id}_{mode}/`，包含：
   - 生成的代码（`.py`）
   - 输出地图（`.html` 或 `.png`）
   - 元数据日志（`.json`：token用量、耗时、是否成功）

---

### `app/main.py`（Streamlit）

**界面布局：**
```
左侧栏：
  - 文件上传控件（支持 geojson/shp/csv）
  - 数据预览（自动显示字段列表和前5行）
  - Prompt模式选择（structured / bare）

主区域：
  - 自然语言描述输入框
  - 生成地图按钮
  - 地图输出（HTML用 components.html 渲染，PNG用 st.image）
  - 生成的代码展示（可折叠）
  - 错误信息展示（如果执行失败）
```

---

## 实验对比逻辑

| | Structured模式 | Bare模式 |
|---|---|---|
| System Prompt | ✅ | ❌ |
| Schema Injection | ✅ | ❌ |
| Few-shot示例 | ✅ | ❌ |
| 用户描述 | ✅ | ✅ |

对比指标（人工评估即可，不需要自动化）：
- 代码是否执行成功（Pass/Fail）
- 地图类型是否符合意图
- 字段映射是否正确（有无hallucinated列名）
- 地图是否可读（有图例、标题）

---

## Current Task
> 实现 app/main.py

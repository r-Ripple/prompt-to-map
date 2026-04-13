# CLAUDE.md — Claude Code 行为约定

## 环境
- OS：Windows
- Python 环境：conda
- 激活环境命令：`conda activate prompt_to_map`
- 包安装命令：`pip install xxx`（在conda环境内）

## 项目约定

### 代码风格
- Python 3.11
- 所有函数必须有类型注解和 docstring
- 文件顶部统一用绝对导入，不用相对导入

### LLM调用规则
- **所有 Anthropic API 调用统一走 `core/llm_client.py`**，其他文件不得直接 import anthropic
- API Key 从环境变量读取：`os.environ["ANTHROPIC_API_KEY"]`，不得硬编码
- 代码生成用 `claude-sonnet-4-20250514`
- 意图分类和schema描述用 `claude-haiku-4-5-20251001`

### 地理数据规则
- 默认 CRS 统一为 EPSG:4326
- 读取任何数据后，第一步检查并转换 CRS
- 不得假设列名，必须从 ingestor 返回的 schema 里取

### 文件路径规则
- 数据文件只能读取 `data/raw/` 目录下的内容
- 输出文件统一写入 `outputs/`（单次运行）或 `experiment/results/`（实验）
- 所有路径用 `pathlib.Path`，不用字符串拼接

### 沙箱执行规则
- LLM 生成的代码必须通过 `core/executor.py` 执行，不得直接 `exec()`
- 执行超时设为 30 秒

## 禁止行为
- 不得在未列入 PLAN.md 的地方新增功能
- 不得修改 `data/raw/` 目录下的任何原始数据文件
- 不得在代码里硬编码任何数据集的列名或文件路径
- 生成的地图代码不得包含网络请求（除 Folium 的 tile 服务外）

## 每次任务开始前
1. 读取 PLAN.md 的 `## Current Task` 节，确认当前任务
2. 只做 Current Task 里描述的事，不超范围
3. 完成后告知"任务完成，请更新 Current Task"

## 常用命令备忘
```bash
# 安装依赖
pip install geopandas folium matplotlib streamlit anthropic pyyaml

# 运行实验
python experiment/run_experiment.py

# 启动 Streamlit
streamlit run app/main.py
```

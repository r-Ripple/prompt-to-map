import pandas as pd
import folium
from folium.plugins import HeatMap
import os

# 确保输出目录存在
output_dir = 'outputs'
if not os.path.exists(output_dir):
    os.makedirs(output_dir)

# 读取数据
data_path = r"D:\NUS\prompt_to_map\data\raw\dataset_1\202602-citibike-tripdata_2.csv"
df = pd.read_csv(data_path)

# 检查数据基本信息
print(f"数据总行数: {len(df)}")
print(f"数据列名: {df.columns.tolist()}")

# 清理数据，去除缺失值
df_clean = df.dropna(subset=['start_lat', 'start_lng'])
print(f"清理后数据行数: {len(df_clean)}")

# 检查经纬度范围是否合理（纽约市大致范围）
df_filtered = df_clean[
    (df_clean['start_lat'].between(40.4, 41.0)) & 
    (df_clean['start_lng'].between(-74.5, -73.5))
]
print(f"过滤后数据行数: {len(df_filtered)}")

# 准备热力图数据
heat_data = [[row['start_lat'], row['start_lng']] for idx, row in df_filtered.iterrows()]

# 计算地图中心点
center_lat = df_filtered['start_lat'].mean()
center_lng = df_filtered['start_lng'].mean()

# 创建基础地图
m = folium.Map(
    location=[center_lat, center_lng],
    zoom_start=12,
    tiles='OpenStreetMap'
)

# 添加热力图图层
HeatMap(
    heat_data,
    min_opacity=0.2,
    max_zoom=18,
    radius=15,
    blur=10,
    gradient={
        0.2: 'blue',
        0.4: 'lime', 
        0.6: 'yellow',
        0.8: 'orange',
        1.0: 'red'
    }
).add_to(m)

# 添加标题
title_html = '''
<div style="position: fixed; 
            top: 10px; 
            left: 50%; 
            transform: translateX(-50%);
            width: auto; 
            height: 50px; 
            background-color: white;
            border: 2px solid grey;
            border-radius: 10px;
            z-index: 9999; 
            font-size: 18px;
            font-weight: bold;
            padding: 10px;
            text-align: center;
            box-shadow: 0 4px 8px rgba(0,0,0,0.1);">
<p style="margin: 0;">纽约 Citi Bike 骑行起点密度热力图</p>
</div>
'''
m.get_root().html.add_child(folium.Element(title_html))

# 添加图例
legend_html = '''
<div style="position: fixed; 
            bottom: 50px; 
            left: 50px; 
            width: 200px; 
            height: 90px; 
            background-color: white;
            border: 2px solid grey;
            border-radius: 5px;
            z-index: 9999; 
            font-size: 12px;
            padding: 10px;
            box-shadow: 0 4px 8px rgba(0,0,0,0.1);">
<p style="margin: 0; font-weight: bold;">骑行密度</p>
<div style="margin-top: 5px;">
<div style="display: inline-block; width: 15px; height: 15px; background-color: blue; margin-right: 5px;"></div>低<br>
<div style="display: inline-block; width: 15px; height: 15px; background-color: yellow; margin-right: 5px;"></div>中<br>
<div style="display: inline-block; width: 15px; height: 15px; background-color: red; margin-right: 5px;"></div>高
</div>
</div>
'''
m.get_root().html.add_child(folium.Element(legend_html))

# 保存地图
output_path = os.path.join(output_dir, 'map.html')
m.save(output_path)

print(f"\n热力图已成功保存到: {output_path}")
print(f"地图中心点: ({center_lat:.4f}, {center_lng:.4f})")
print(f"包含 {len(heat_data)} 个骑行起点数据")
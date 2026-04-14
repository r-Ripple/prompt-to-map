from pathlib import Path
import pandas as pd
import folium

Path("outputs").mkdir(exist_ok=True)

# 读取CSV数据
df = pd.read_csv(r"D:\NUS\prompt_to_map\data\raw\dataset_1\202602-citibike-tripdata_2.csv")

# 移除缺失坐标的记录
df = df.dropna(subset=['start_lat', 'start_lng', 'member_casual'])

# 计算地图中心点
center_lat = df['start_lat'].mean()
center_lng = df['start_lng'].mean()

# 创建folium地图
m = folium.Map(location=[center_lat, center_lng], zoom_start=12)

# 定义颜色映射
color_map = {'member': 'blue', 'casual': 'orange'}

# 为了提高性能，对数据进行采样（可选，如果数据量太大）
sample_size = min(10000, len(df))
df_sample = df.sample(n=sample_size, random_state=42)

# 添加起点散点
for _, row in df_sample.iterrows():
    color = color_map.get(row['member_casual'], 'gray')
    
    folium.CircleMarker(
        location=[row['start_lat'], row['start_lng']],
        radius=3,
        color=color,
        fill=True,
        fill_color=color,
        fill_opacity=0.6,
        weight=1,
        tooltip=f"站点：{row['start_station_name']}<br>用户类型：{row['member_casual']}"
    ).add_to(m)

# 添加图例
legend_html = '''
<div style="position: fixed; 
            bottom: 50px; left: 50px; width: 150px; height: 80px; 
            background-color: white; border:2px solid grey; z-index:9999; 
            font-size:14px; padding: 10px">
<p><b>用户类型</b></p>
<p><i class="fa fa-circle" style="color:blue"></i>&nbsp;会员 (member)</p>
<p><i class="fa fa-circle" style="color:orange"></i>&nbsp;普通用户 (casual)</p>
</div>
'''
m.get_root().html.add_child(folium.Element(legend_html))

# 添加标题
title_html = '''
<h3 style="position:fixed;
           top:10px;left:50%;transform:translateX(-50%);
           z-index:1000;background:white;
           padding:6px 12px;border-radius:4px;
           border:2px solid grey;">
纽约 Citi Bike 骑行起点分布图
</h3>
'''
m.get_root().html.add_child(folium.Element(title_html))

# 保存地图
m.save("outputs/map.html")
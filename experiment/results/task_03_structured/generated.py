from pathlib import Path
import pandas as pd
import folium
from folium import plugins

Path("outputs").mkdir(exist_ok=True)

# 读取数据
df = pd.read_csv(Path("D:/NUS/prompt_to_map/data/raw/dataset_1/202602-citibike-tripdata_2.csv"))

# 移除缺失坐标的记录
df = df.dropna(subset=['start_lat', 'start_lng', 'end_lat', 'end_lng'])

# 计算地图中心点
center_lat = (df['start_lat'].mean() + df['end_lat'].mean()) / 2
center_lng = (df['start_lng'].mean() + df['end_lng'].mean()) / 2

# 创建地图
m = folium.Map(location=[center_lat, center_lng], zoom_start=12)

# 获取唯一的起点站点
start_stations = df[['start_lat', 'start_lng', 'start_station_name']].drop_duplicates()

# 添加起点（蓝色）
for _, row in start_stations.iterrows():
    if pd.notna(row['start_station_name']):
        folium.CircleMarker(
            location=[row['start_lat'], row['start_lng']],
            radius=5,
            color='blue',
            fill=True,
            fillColor='blue',
            fillOpacity=0.7,
            popup=folium.Popup(f"<b>起点站:</b><br>{row['start_station_name']}", max_width=200),
            tooltip=row['start_station_name']
        ).add_to(m)

# 获取唯一的终点站点
end_stations = df[['end_lat', 'end_lng', 'end_station_name']].drop_duplicates()

# 添加终点（红色）
for _, row in end_stations.iterrows():
    if pd.notna(row['end_station_name']):
        folium.CircleMarker(
            location=[row['end_lat'], row['end_lng']],
            radius=5,
            color='red',
            fill=True,
            fillColor='red',
            fillOpacity=0.7,
            popup=folium.Popup(f"<b>终点站:</b><br>{row['end_station_name']}", max_width=200),
            tooltip=row['end_station_name']
        ).add_to(m)

# 添加图例
legend_html = '''
<div style="position: fixed; 
            bottom: 50px; left: 50px; width: 150px; height: 80px; 
            background-color: white; border:2px solid grey; z-index:9999; 
            font-size:14px; padding: 10px">
<p><b>图例</b></p>
<p><i class="fa fa-circle" style="color:blue"></i> 起点站</p>
<p><i class="fa fa-circle" style="color:red"></i> 终点站</p>
</div>
'''
m.get_root().html.add_child(folium.Element(legend_html))

# 添加标题
title_html = '''
<h3 style="position: fixed; 
           top: 10px; left: 50%; transform: translateX(-50%);
           z-index: 1000; background: white; 
           padding: 8px 15px; border-radius: 5px; 
           border: 2px solid #ccc; margin: 0;">
Citi Bike 起终点站分布图
</h3>
'''
m.get_root().html.add_child(folium.Element(title_html))

# 保存地图
m.save("outputs/map.html")
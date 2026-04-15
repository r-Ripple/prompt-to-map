import pandas as pd
import folium
import os
from collections import Counter

# 确保输出目录存在
output_dir = 'outputs'
if not os.path.exists(output_dir):
    os.makedirs(output_dir)

# 读取数据
data_path = r"D:\NUS\prompt_to_map\data\raw\dataset_1\202602-citibike-tripdata_2.csv"
try:
    df = pd.read_csv(data_path)
    print(f"数据加载成功，共 {len(df)} 条记录")
    print("数据列名：", df.columns.tolist())
except FileNotFoundError:
    print(f"文件未找到：{data_path}")
    exit()

# 检查必要的列是否存在
required_columns = ['start_lat', 'start_lng', 'end_lat', 'end_lng', 'start_station_name', 'end_station_name']
missing_columns = [col for col in required_columns if col not in df.columns]
if missing_columns:
    print(f"缺少必要的列：{missing_columns}")
    exit()

# 清理数据，移除缺失值
df_clean = df.dropna(subset=required_columns)
print(f"清理后数据：{len(df_clean)} 条记录")

# 为了避免地图上点过多，我们对站点进行去重和统计
# 统计起点站点
start_stations = df_clean[['start_lat', 'start_lng', 'start_station_name']].drop_duplicates()
start_station_counts = df_clean['start_station_name'].value_counts()

# 统计终点站点
end_stations = df_clean[['end_lat', 'end_lng', 'end_station_name']].drop_duplicates()
end_station_counts = df_clean['end_station_name'].value_counts()

# 创建地图，以纽约市中心为中心
ny_center = [40.7589, -73.9851]  # 纽约时代广场附近
m = folium.Map(
    location=ny_center,
    zoom_start=12,
    tiles='OpenStreetMap'
)

# 添加起点（蓝色）
for idx, row in start_stations.iterrows():
    if pd.notna(row['start_lat']) and pd.notna(row['start_lng']):
        # 获取该站点的使用次数
        usage_count = start_station_counts.get(row['start_station_name'], 0)
        
        folium.CircleMarker(
            location=[row['start_lat'], row['start_lng']],
            radius=6,
            popup=folium.Popup(
                f"<b>起点站：</b>{row['start_station_name']}<br>"
                f"<b>使用次数：</b>{usage_count}",
                max_width=300
            ),
            color='darkblue',
            fillColor='blue',
            fillOpacity=0.7,
            weight=2
        ).add_to(m)

# 添加终点（红色）
for idx, row in end_stations.iterrows():
    if pd.notna(row['end_lat']) and pd.notna(row['end_lng']):
        # 获取该站点的使用次数
        usage_count = end_station_counts.get(row['end_station_name'], 0)
        
        folium.CircleMarker(
            location=[row['end_lat'], row['end_lng']],
            radius=6,
            popup=folium.Popup(
                f"<b>终点站：</b>{row['end_station_name']}<br>"
                f"<b>使用次数：</b>{usage_count}",
                max_width=300
            ),
            color='darkred',
            fillColor='red',
            fillOpacity=0.7,
            weight=2
        ).add_to(m)

# 添加图例
legend_html = '''
<div style="position: fixed; 
     top: 10px; right: 10px; width: 200px; height: 90px; 
     background-color: white; border:2px solid grey; z-index:9999; 
     font-size:14px; padding: 10px">
<p><b>纽约 Citi Bike 站点地图</b></p>
<p><i class="fa fa-circle" style="color:blue"></i> 起点站</p>
<p><i class="fa fa-circle" style="color:red"></i> 终点站</p>
</div>
'''
m.get_root().html.add_child(folium.Element(legend_html))

# 添加标题
title_html = '''
<h3 align="center" style="font-size:20px"><b>纽约 Citi Bike 骑行起点与终点分布图</b></h3>
'''
m.get_root().html.add_child(folium.Element(title_html))

# 保存地图
output_path = os.path.join(output_dir, 'map.html')
m.save(output_path)

print(f"\n地图已成功保存至：{output_path}")
print(f"起点站点数量：{len(start_stations)}")
print(f"终点站点数量：{len(end_stations)}")
print(f"总骑行记录：{len(df_clean)}")

# 显示最受欢迎的起点和终点
print(f"\n最受欢迎的起点站（前5）：")
for station, count in start_station_counts.head().items():
    print(f"  {station}: {count}次")

print(f"\n最受欢迎的终点站（前5）：")
for station, count in end_station_counts.head().items():
    print(f"  {station}: {count}次")
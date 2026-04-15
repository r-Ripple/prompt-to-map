from pathlib import Path
import pandas as pd
import folium
from folium.plugins import HeatMap

Path("outputs").mkdir(exist_ok=True)

df = pd.read_csv(Path("D:/NUS/prompt_to_map/data/raw/dataset_1/202602-citibike-tripdata_2.csv"))

# 过滤掉缺失坐标的记录
df_clean = df.dropna(subset=['start_lat', 'start_lng'])

center = [df_clean['start_lat'].mean(), df_clean['start_lng'].mean()]
m = folium.Map(location=center, zoom_start=12)

heat_data = [[row['start_lat'], row['start_lng']] for _, row in df_clean.iterrows()]
HeatMap(heat_data, radius=12, blur=15, min_opacity=0.4).add_to(m)

title_html = '<h3 style="position:fixed;top:10px;left:50%;transform:translateX(-50%);z-index:1000;background:white;padding:6px 12px;border-radius:4px;">Citi Bike 骑行起点密度热力图</h3>'
m.get_root().html.add_child(folium.Element(title_html))

m.save("outputs/map.html")
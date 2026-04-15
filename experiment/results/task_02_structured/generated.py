from pathlib import Path
import pandas as pd
import folium
from folium.plugins import HeatMap

Path("outputs").mkdir(exist_ok=True)

df = pd.read_csv("data/raw/dataset_1/202602-citibike-tripdata_2.csv")

# Remove rows with missing coordinates
df = df.dropna(subset=['start_lat', 'start_lng'])

center = [df['start_lat'].mean(), df['start_lng'].mean()]
m = folium.Map(location=center, zoom_start=12)

heat_data = [[row['start_lat'], row['start_lng']] for _, row in df.iterrows()]
HeatMap(heat_data, radius=12, blur=15, min_opacity=0.4).add_to(m)

title_html = (
    '<h3 style="position:fixed;top:10px;left:50%;transform:translateX(-50%);'
    'z-index:1000;background:white;padding:6px 12px;border-radius:4px;">'
    'Citi Bike Ride Start Point Density Heatmap</h3>'
)
m.get_root().html.add_child(folium.Element(title_html))

legend_html = (
    '<div style="position:fixed;bottom:50px;left:50px;'
    'background-color:white;border:2px solid grey;'
    'z-index:9999;font-size:14px;'
    'padding:10px 14px;border-radius:4px;height:auto;">'
    '<b>Legend</b><br>'
    'Heat intensity represents ride start density<br>'
    '<span style="color:#ff0000;">●</span>&nbsp;High density<br>'
    '<span style="color:#ffff00;">●</span>&nbsp;Medium density<br>'
    '<span style="color:#0000ff;">●</span>&nbsp;Low density'
    '</div>'
)
m.get_root().html.add_child(folium.Element(legend_html))

m.save("outputs/map.html")
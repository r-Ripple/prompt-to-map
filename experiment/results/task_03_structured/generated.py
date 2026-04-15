from pathlib import Path
import pandas as pd
import folium

Path("outputs").mkdir(exist_ok=True)

df = pd.read_csv(r"D:\prompt_to_map\data\raw\dataset_1\202602-citibike-tripdata_2.csv")

# Remove rows with missing coordinates
df = df.dropna(subset=['start_lat', 'start_lng', 'end_lat', 'end_lng'])

# Calculate center for map
all_lats = pd.concat([df['start_lat'], df['end_lat']])
all_lngs = pd.concat([df['start_lng'], df['end_lng']])
center = [all_lats.mean(), all_lngs.mean()]

m = folium.Map(location=center, zoom_start=11)

# Add start points (blue)
for _, row in df.iterrows():
    if pd.notna(row['start_station_name']):
        folium.CircleMarker(
            location=[row['start_lat'], row['start_lng']],
            radius=4,
            color="blue",
            fill=True,
            fill_color="blue",
            fill_opacity=0.6,
            popup=folium.Popup(f"<b>Start Station</b><br>{row['start_station_name']}", max_width=200),
        ).add_to(m)

# Add end points (red)
for _, row in df.iterrows():
    if pd.notna(row['end_station_name']):
        folium.CircleMarker(
            location=[row['end_lat'], row['end_lng']],
            radius=4,
            color="red",
            fill=True,
            fill_color="red",
            fill_opacity=0.6,
            popup=folium.Popup(f"<b>End Station</b><br>{row['end_station_name']}", max_width=200),
        ).add_to(m)

# Add title
title_html = (
    '<h3 style="position:fixed;top:10px;left:50%;transform:translateX(-50%);'
    'z-index:1000;background:white;padding:6px 12px;border-radius:4px;">'
    'NYC Citi Bike Start and End Stations</h3>'
)
m.get_root().html.add_child(folium.Element(title_html))

# Add legend
legend_html = (
    '<div style="position:fixed;bottom:50px;left:50px;'
    'background-color:white;border:2px solid grey;'
    'z-index:9999;font-size:14px;'
    'padding:10px 14px;border-radius:4px;height:auto;">'
    '<b>Legend</b><br>'
    '<i class="fa fa-circle" style="color:blue"></i>&nbsp;Start Station<br>'
    '<i class="fa fa-circle" style="color:red"></i>&nbsp;End Station'
    '</div>'
)
m.get_root().html.add_child(folium.Element(legend_html))

m.save("outputs/map.html")
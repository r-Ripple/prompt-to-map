from pathlib import Path
import pandas as pd
import folium

Path("outputs").mkdir(exist_ok=True)

# Read the CSV data
df = pd.read_csv("D:/prompt_to_map/data/raw/dataset_1/202602-citibike-tripdata_2.csv")

# Remove rows with missing coordinates or station names
df = df.dropna(subset=['start_lat', 'start_lng', 'start_station_name', 'member_casual'])

# Calculate center point for map
center_lat = df['start_lat'].mean()
center_lng = df['start_lng'].mean()

# Create base map
m = folium.Map(location=[center_lat, center_lng], zoom_start=12)

# Define colors for member types
color_map = {
    'member': 'blue',
    'casual': 'orange'
}

# Add points to map - sample data for performance (take every 10th row)
df_sample = df.iloc[::10].copy()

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
        tooltip=folium.Tooltip(f"Station: {row['start_station_name']}", max_width=200)
    ).add_to(m)

# Add title
title_html = (
    '<h3 style="position:fixed;top:10px;left:50%;transform:translateX(-50%);'
    'z-index:1000;background:white;padding:6px 12px;border-radius:4px;'
    'box-shadow:0 2px 4px rgba(0,0,0,0.1);">'
    'Citi Bike Trip Starting Points by User Type</h3>'
)
m.get_root().html.add_child(folium.Element(title_html))

# Add legend
legend_html = (
    '<div style="position:fixed;bottom:50px;left:50px;'
    'background-color:white;border:2px solid grey;'
    'z-index:9999;font-size:14px;'
    'padding:10px 14px;border-radius:4px;height:auto;">'
    '<b>User Type</b><br>'
    '<i class="fa fa-circle" style="color:blue"></i>&nbsp;Member<br>'
    '<i class="fa fa-circle" style="color:orange"></i>&nbsp;Casual'
    '</div>'
)
m.get_root().html.add_child(folium.Element(legend_html))

# Save the map
m.save("outputs/map.html")
import pandas as pd
import folium
from folium.plugins import HeatMap
import os

# Create outputs directory if it doesn't exist
os.makedirs('outputs', exist_ok=True)

# Read the data
data_path = r"D:\prompt_to_map\data\raw\dataset_1\202602-citibike-tripdata_2.csv"
df = pd.read_csv(data_path)

print(f"Data shape: {df.shape}")
print(f"Columns: {df.columns.tolist()}")

# Check for missing values in location columns
print(f"Missing start_lat: {df['start_lat'].isna().sum()}")
print(f"Missing start_lng: {df['start_lng'].isna().sum()}")

# Remove rows with missing coordinates
df_clean = df.dropna(subset=['start_lat', 'start_lng'])
print(f"Data shape after removing missing coordinates: {df_clean.shape}")

# Filter out invalid coordinates (basic sanity check for NYC area)
# NYC approximate bounds: lat 40.4-41.0, lng -74.5 to -73.7
df_clean = df_clean[
    (df_clean['start_lat'].between(40.4, 41.0)) & 
    (df_clean['start_lng'].between(-74.5, -73.7))
]
print(f"Data shape after coordinate validation: {df_clean.shape}")

# Prepare data for heat map
heat_data = [[row['start_lat'], row['start_lng']] for idx, row in df_clean.iterrows()]

# Create base map centered on NYC
nyc_center = [40.7589, -73.9851]  # NYC coordinates
m = folium.Map(
    location=nyc_center,
    zoom_start=12,
    tiles='OpenStreetMap'
)

# Add heat map layer
HeatMap(
    heat_data,
    min_opacity=0.3,
    max_zoom=18,
    radius=15,
    blur=10,
    gradient={0.4: 'blue', 0.65: 'lime', 0.8: 'orange', 1.0: 'red'}
).add_to(m)

# Add title
title_html = '''
<h2 style="position: fixed; 
    top: 10px; left: 50px; width: 400px; height: 40px; 
    background-color: white; border: 2px solid grey; z-index:9999; 
    font-size:16px; font-family:Arial, sans-serif; font-weight:bold;
    text-align:center; padding:10px">
    NYC Citi Bike Ride Starting Points Density Heat Map
</h2>
'''
m.get_root().html.add_child(folium.Element(title_html))

# Add a legend
legend_html = '''
<div style="position: fixed; 
    bottom: 50px; left: 50px; width: 200px; height: 120px; 
    background-color: white; border:2px solid grey; z-index:9999; 
    font-size:12px; font-family:Arial, sans-serif; padding:10px">
    <h4 style="margin:0 0 10px 0">Ride Density</h4>
    <div style="display: flex; align-items: center; margin: 5px 0;">
        <div style="width: 20px; height: 15px; background: blue; margin-right: 8px;"></div>
        <span>Low</span>
    </div>
    <div style="display: flex; align-items: center; margin: 5px 0;">
        <div style="width: 20px; height: 15px; background: lime; margin-right: 8px;"></div>
        <span>Medium</span>
    </div>
    <div style="display: flex; align-items: center; margin: 5px 0;">
        <div style="width: 20px; height: 15px; background: orange; margin-right: 8px;"></div>
        <span>High</span>
    </div>
    <div style="display: flex; align-items: center; margin: 5px 0;">
        <div style="width: 20px; height: 15px; background: red; margin-right: 8px;"></div>
        <span>Very High</span>
    </div>
</div>
'''
m.get_root().html.add_child(folium.Element(legend_html))

# Save the map
output_path = 'outputs/map.html'
m.save(output_path)

print(f"Interactive heat map saved to: {output_path}")
print(f"Total data points plotted: {len(heat_data):,}")
import pandas as pd
import folium
import os
from folium import plugins

# Ensure the outputs directory exists
os.makedirs('outputs', exist_ok=True)

# Load the data
data_path = r'D:\prompt_to_map\data\raw\dataset_1\202602-citibike-tripdata_2.csv'
df = pd.read_csv(data_path)

print(f"Dataset shape: {df.shape}")
print(f"Columns: {df.columns.tolist()}")

# Remove rows with missing coordinates or station names
df_clean = df.dropna(subset=['start_lat', 'start_lng', 'end_lat', 'end_lng', 
                            'start_station_name', 'end_station_name'])

print(f"Clean dataset shape: {df_clean.shape}")

# Get unique start and end stations to avoid duplicate markers
start_stations = df_clean[['start_lat', 'start_lng', 'start_station_name']].drop_duplicates()
end_stations = df_clean[['end_lat', 'end_lng', 'end_station_name']].drop_duplicates()

print(f"Unique start stations: {len(start_stations)}")
print(f"Unique end stations: {len(end_stations)}")

# Calculate the center of the map based on all coordinates
all_lats = pd.concat([start_stations['start_lat'], end_stations['end_lat']])
all_lngs = pd.concat([start_stations['start_lng'], end_stations['end_lng']])

center_lat = all_lats.mean()
center_lng = all_lngs.mean()

# Create the base map
m = folium.Map(
    location=[center_lat, center_lng],
    zoom_start=12,
    tiles='OpenStreetMap'
)

# Create feature groups for start and end points (for legend control)
start_group = folium.FeatureGroup(name='Start Stations (Blue)')
end_group = folium.FeatureGroup(name='End Stations (Red)')

# Add start station markers (blue)
for idx, row in start_stations.iterrows():
    folium.CircleMarker(
        location=[row['start_lat'], row['start_lng']],
        radius=5,
        popup=folium.Popup(f"Start Station: {row['start_station_name']}", max_width=300),
        color='blue',
        fillColor='blue',
        fillOpacity=0.7,
        weight=2
    ).add_to(start_group)

# Add end station markers (red)
for idx, row in end_stations.iterrows():
    folium.CircleMarker(
        location=[row['end_lat'], row['end_lng']],
        radius=5,
        popup=folium.Popup(f"End Station: {row['end_station_name']}", max_width=300),
        color='red',
        fillColor='red',
        fillOpacity=0.7,
        weight=2
    ).add_to(end_group)

# Add feature groups to the map
start_group.add_to(m)
end_group.add_to(m)

# Add layer control (acts as legend)
folium.LayerControl().add_to(m)

# Add a title using HTML
title_html = '''
             <h3 align="center" style="font-size:20px"><b>New York Citi Bike Station Locations</b></h3>
             <p align="center" style="font-size:14px">Blue markers: Start stations | Red markers: End stations</p>
             '''
m.get_root().html.add_child(folium.Element(title_html))

# Add a custom legend
legend_html = '''
<div style="position: fixed; 
            bottom: 50px; left: 50px; width: 200px; height: 80px; 
            background-color: white; border:2px solid grey; z-index:9999; 
            font-size:14px; padding: 10px">
<p><b>Legend</b></p>
<p><i class="fa fa-circle" style="color:blue"></i> Start Stations</p>
<p><i class="fa fa-circle" style="color:red"></i> End Stations</p>
</div>
'''
m.get_root().html.add_child(folium.Element(legend_html))

# Add minimap for better navigation
minimap = plugins.MiniMap()
m.add_child(minimap)

# Save the map
output_path = 'outputs/map.html'
m.save(output_path)

print(f"Interactive map saved to: {output_path}")
print(f"Total start stations plotted: {len(start_stations)}")
print(f"Total end stations plotted: {len(end_stations)}")
print("\nMap features:")
print("- Blue circles represent start stations")
print("- Red circles represent end stations") 
print("- Click on any marker to see the station name")
print("- Use the layer control (top right) to toggle station types")
print("- Map includes zoom controls and a minimap for navigation")
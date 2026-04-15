import pandas as pd
import folium
from folium import plugins
import os

# Ensure output directory exists
os.makedirs('outputs', exist_ok=True)

# Load the data
data_path = r'D:\prompt_to_map\data\raw\dataset_1\202602-citibike-tripdata_2.csv'
df = pd.read_csv(data_path)

print(f"Dataset shape: {df.shape}")
print(f"Columns: {df.columns.tolist()}")
print(f"User types: {df['member_casual'].value_counts()}")

# Remove rows with missing coordinates
df_clean = df.dropna(subset=['start_lat', 'start_lng', 'member_casual'])
print(f"Clean dataset shape: {df_clean.shape}")

# Calculate center point for the map
center_lat = df_clean['start_lat'].mean()
center_lng = df_clean['start_lng'].mean()

# Create base map
m = folium.Map(
    location=[center_lat, center_lng],
    zoom_start=12,
    tiles='OpenStreetMap'
)

# Add title
title_html = '''
<h3 align="center" style="font-size:20px"><b>New York Citi Bike Starting Points by User Type</b></h3>
'''
m.get_root().html.add_child(folium.Element(title_html))

# Define colors for different user types
colors = {
    'member': 'blue',
    'casual': 'orange'
}

# Sample data if too large (for performance)
max_points = 10000
if len(df_clean) > max_points:
    df_sample = df_clean.sample(n=max_points, random_state=42)
    print(f"Sampling {max_points} points for better performance")
else:
    df_sample = df_clean

# Add points to map for each user type
for user_type in df_sample['member_casual'].unique():
    user_data = df_sample[df_sample['member_casual'] == user_type]
    
    for idx, row in user_data.iterrows():
        # Create popup text with station name if available
        station_name = row.get('start_station_name', 'Unknown Station')
        if pd.isna(station_name):
            station_name = 'Unknown Station'
        
        popup_text = f"Station: {station_name}<br>User Type: {user_type.title()}"
        tooltip_text = f"{station_name}"
        
        folium.CircleMarker(
            location=[row['start_lat'], row['start_lng']],
            radius=3,
            popup=folium.Popup(popup_text, max_width=300),
            tooltip=tooltip_text,
            color=colors[user_type],
            fillColor=colors[user_type],
            fillOpacity=0.6,
            weight=1
        ).add_to(m)

# Add legend
legend_html = '''
<div style="position: fixed; 
            bottom: 50px; left: 50px; width: 150px; height: 80px; 
            background-color: white; border:2px solid grey; z-index:9999; 
            font-size:14px; padding: 10px">
<p><b>User Type Legend</b></p>
<p><i class="fa fa-circle" style="color:blue"></i> Member</p>
<p><i class="fa fa-circle" style="color:orange"></i> Casual User</p>
</div>
'''
m.get_root().html.add_child(folium.Element(legend_html))

# Add marker cluster plugin for better performance (optional)
# This can be enabled if there are performance issues
# marker_cluster = plugins.MarkerCluster().add_to(m)

# Save the map
output_path = 'outputs/map.html'
m.save(output_path)

print(f"Interactive map saved to: {output_path}")
print(f"Map contains {len(df_sample)} starting points")
print(f"User type distribution in sample:")
print(df_sample['member_casual'].value_counts())
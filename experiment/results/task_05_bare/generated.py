import geopandas as gpd
import folium
import os
import json

# Ensure output directory exists
os.makedirs('outputs', exist_ok=True)

# Load the GeoJSON data
data_path = r'D:\prompt_to_map\data\raw\dataset_2\MasterPlan2019SubzoneBoundaryNoSeaGEOJSON.geojson'
gdf = gpd.read_file(data_path)

# Check the data structure
print("Data shape:", gdf.shape)
print("Columns:", gdf.columns.tolist())
print("\nUnique regions:")
print(gdf['REGION_N'].unique())

# Define colors for each region
region_colors = {
    'CENTRAL REGION': '#e74c3c',      # Red
    'EAST REGION': '#3498db',         # Blue
    'NORTH REGION': '#2ecc71',        # Green
    'NORTH-EAST REGION': '#f39c12',   # Orange
    'WEST REGION': '#9b59b6'          # Purple
}

# Create a base map centered on Singapore
# Calculate the center of all geometries
bounds = gdf.total_bounds
center_lat = (bounds[1] + bounds[3]) / 2
center_lon = (bounds[0] + bounds[2]) / 2

# Create the map
m = folium.Map(
    location=[center_lat, center_lon],
    zoom_start=11,
    tiles='OpenStreetMap'
)

# Add each subzone to the map
for idx, row in gdf.iterrows():
    # Get the color for this region
    color = region_colors.get(row['REGION_N'], '#gray')
    
    # Create popup content with subzone and planning area names
    popup_text = f"""
    <b>Subzone:</b> {row['SUBZONE_N']}<br>
    <b>Planning Area:</b> {row['PLN_AREA_N']}<br>
    <b>Region:</b> {row['REGION_N']}
    """
    
    # Add the polygon to the map
    folium.GeoJson(
        row['geometry'],
        style_function=lambda feature, color=color: {
            'fillColor': color,
            'color': 'black',
            'weight': 0.5,
            'fillOpacity': 0.7,
            'opacity': 0.8
        },
        popup=folium.Popup(popup_text, max_width=300),
        tooltip=f"Subzone: {row['SUBZONE_N']}"
    ).add_to(m)

# Create a custom legend
legend_html = '''
<div style="position: fixed; 
     bottom: 50px; left: 50px; width: 200px; height: 160px; 
     background-color: white; border:2px solid grey; z-index:9999; 
     font-size:14px; padding: 10px">
<h4 style="margin-top:0; margin-bottom:10px;">Regions</h4>
'''

for region, color in region_colors.items():
    legend_html += f'''
    <p style="margin:5px 0;">
        <i style="background:{color}; width:18px; height:18px; float:left; margin-right:8px; margin-top:2px;"></i>
        {region}
    </p>
    '''

legend_html += '</div>'

# Add the legend to the map
m.get_root().html.add_child(folium.Element(legend_html))

# Add title
title_html = '''
<h2 style="position: absolute; top: 10px; left: 50%; transform: translateX(-50%); 
           z-index: 9999; background-color: rgba(255,255,255,0.8); 
           padding: 10px; border-radius: 5px; margin: 0;
           font-family: Arial, sans-serif; text-align: center;">
Singapore Subzones by Region Distribution
</h2>
'''
m.get_root().html.add_child(folium.Element(title_html))

# Save the map
output_path = 'outputs/map.html'
m.save(output_path)

print(f"Map saved successfully to {output_path}")

# Print summary statistics
print(f"\nMap Summary:")
print(f"Total subzones: {len(gdf)}")
for region in sorted(gdf['REGION_N'].unique()):
    count = len(gdf[gdf['REGION_N'] == region])
    print(f"{region}: {count} subzones")
import geopandas as gpd
import folium
import os
from shapely.geometry import Point
import numpy as np

# Ensure the output directory exists
os.makedirs('outputs', exist_ok=True)

# Load the GeoJSON data
data_path = r"D:\prompt_to_map\data\raw\dataset_2\MasterPlan2019SubzoneBoundaryNoSeaGEOJSON.geojson"
gdf = gpd.read_file(data_path)

# Calculate geometric center (centroid) for each polygon
gdf['centroid'] = gdf.geometry.centroid

# Extract coordinates for centroids
gdf['lat'] = gdf['centroid'].y
gdf['lon'] = gdf['centroid'].x

# Calculate the bounds of Singapore for map center
bounds = gdf.total_bounds
center_lat = (bounds[1] + bounds[3]) / 2
center_lon = (bounds[0] + bounds[2]) / 2

# Create a folium map centered on Singapore
m = folium.Map(
    location=[center_lat, center_lon],
    zoom_start=11,
    tiles='OpenStreetMap'
)

# Add a title to the map
title_html = '''
<h3 align="center" style="font-size:20px; margin-top:0;"><b>Singapore Subzone Centers Distribution</b></h3>
'''
m.get_root().html.add_child(folium.Element(title_html))

# Normalize the perimeter values for point sizing
# Scale the sizes to be between 3 and 15 pixels for better visibility
min_size = 3
max_size = 15
perimeters = gdf['SHAPE.LEN'].values
min_perimeter = perimeters.min()
max_perimeter = perimeters.max()

def scale_size(perimeter):
    """Scale perimeter to point size"""
    if max_perimeter == min_perimeter:
        return (min_size + max_size) / 2
    normalized = (perimeter - min_perimeter) / (max_perimeter - min_perimeter)
    return min_size + normalized * (max_size - min_size)

# Add scatter points for each subzone center
for idx, row in gdf.iterrows():
    # Calculate point size based on perimeter
    point_size = scale_size(row['SHAPE.LEN'])
    
    # Create popup content in English
    popup_content = f"""
    <b>Subzone:</b> {row['SUBZONE_N']}<br>
    <b>Planning Area:</b> {row['PLN_AREA_N']}<br>
    <b>Perimeter:</b> {row['SHAPE.LEN']:.2f}
    """
    
    # Add circle marker for each subzone center
    folium.CircleMarker(
        location=[row['lat'], row['lon']],
        radius=point_size,
        popup=folium.Popup(popup_content, max_width=300),
        tooltip=f"Click for details about {row['SUBZONE_N']}",
        color='blue',
        weight=1,
        fillColor='lightblue',
        fillOpacity=0.7
    ).add_to(m)

# Add a legend explaining the point sizes
legend_html = f'''
<div style="position: fixed; 
            bottom: 50px; left: 50px; width: 200px; height: 90px; 
            background-color: white; border:2px solid grey; z-index:9999; 
            font-size:14px; padding: 10px">
<p><b>Legend</b></p>
<p><i class="fa fa-circle" style="color:lightblue"></i> Subzone Centers</p>
<p>Point size represents<br>subzone perimeter length</p>
<p>Smaller ↔ Larger</p>
</div>
'''
m.get_root().html.add_child(folium.Element(legend_html))

# Save the map
output_path = 'outputs/map.html'
m.save(output_path)

print(f"Map saved successfully to {output_path}")
print(f"Total number of subzones plotted: {len(gdf)}")
print(f"Perimeter range: {min_perimeter:.2f} - {max_perimeter:.2f}")
print(f"Point size range: {min_size} - {max_size} pixels")
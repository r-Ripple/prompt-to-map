import folium
import geopandas as gpd
import numpy as np
import os
from folium import plugins

# Create output directory if it doesn't exist
output_dir = "outputs"
if not os.path.exists(output_dir):
    os.makedirs(output_dir)

# Load the GeoJSON data
data_path = r"D:\prompt_to_map\data\raw\dataset_2\MasterPlan2019SubzoneBoundaryNoSeaGEOJSON.geojson"
gdf = gpd.read_file(data_path)

# Check the data structure
print(f"Number of subzones: {len(gdf)}")
print(f"Columns: {gdf.columns.tolist()}")
print(f"Area range: {gdf['SHAPE.AREA'].min():.2f} - {gdf['SHAPE.AREA'].max():.2f}")

# Create a base map centered on Singapore
singapore_center = [1.3521, 103.8198]
m = folium.Map(
    location=singapore_center,
    zoom_start=11,
    tiles='OpenStreetMap'
)

# Define color scheme - darker colors for larger areas
def get_color(area, min_area, max_area):
    """Return color based on area value"""
    # Normalize the area value to 0-1 range
    normalized = (area - min_area) / (max_area - min_area)
    
    # Use a blue color scheme where darker blue = larger area
    if normalized <= 0.2:
        return '#f7fbff'
    elif normalized <= 0.4:
        return '#c6dbef'
    elif normalized <= 0.6:
        return '#6baed6'
    elif normalized <= 0.8:
        return '#2171b5'
    else:
        return '#08306b'

# Get min and max area values for color scaling
min_area = gdf['SHAPE.AREA'].min()
max_area = gdf['SHAPE.AREA'].max()

# Add choropleth layer
folium.Choropleth(
    geo_data=gdf,
    data=gdf,
    columns=['SUBZONE_N', 'SHAPE.AREA'],
    key_on='feature.properties.SUBZONE_N',
    fill_color='Blues',
    fill_opacity=0.7,
    line_opacity=0.8,
    line_weight=1,
    legend_name='Subzone Area (sq units)',
    highlight=True
).add_to(m)

# Add interactive features with tooltips
def style_function(feature):
    area = feature['properties']['SHAPE.AREA']
    return {
        'fillColor': get_color(area, min_area, max_area),
        'color': '#000000',
        'weight': 1,
        'fillOpacity': 0.7,
        'opacity': 0.8
    }

def highlight_function(feature):
    return {
        'fillColor': '#ffff00',
        'color': '#000000',
        'weight': 3,
        'fillOpacity': 0.9,
        'opacity': 1.0
    }

# Create GeoJson layer with interactive features
geojson_layer = folium.GeoJson(
    gdf,
    style_function=style_function,
    highlight_function=highlight_function,
    tooltip=folium.features.GeoJsonTooltip(
        fields=['SUBZONE_N', 'SHAPE.AREA'],
        aliases=['Subzone Name:', 'Area:'],
        localize=True,
        sticky=False,
        labels=True,
        style="""
            background-color: white;
            border: 2px solid black;
            border-radius: 3px;
            box-shadow: 3px;
        """,
        max_width=800,
    ),
    popup=folium.features.GeoJsonPopup(
        fields=['SUBZONE_N', 'SHAPE.AREA'],
        aliases=['Subzone Name:', 'Area:'],
        localize=True,
        labels=True,
        style="font-size: 12px;",
        max_width=300,
    )
)

geojson_layer.add_to(m)

# Add title
title_html = '''
             <h3 align="center" style="font-size:20px"><b>Singapore Subzone Area Distribution</b></h3>
             '''
m.get_root().html.add_child(folium.Element(title_html))

# Create custom legend
legend_html = f'''
<div style="position: fixed; 
            bottom: 50px; left: 50px; width: 200px; height: 120px; 
            background-color: white; border:2px solid grey; z-index:9999; 
            font-size:14px; padding: 10px">
<p><b>Subzone Area Legend</b></p>
<p><i class="fa fa-square" style="color:#08306b"></i> Large (> {max_area*0.8:.0f})</p>
<p><i class="fa fa-square" style="color:#2171b5"></i> Medium-Large ({max_area*0.6:.0f} - {max_area*0.8:.0f})</p>
<p><i class="fa fa-square" style="color:#6baed6"></i> Medium ({max_area*0.4:.0f} - {max_area*0.6:.0f})</p>
<p><i class="fa fa-square" style="color:#c6dbef"></i> Small-Medium ({max_area*0.2:.0f} - {max_area*0.4:.0f})</p>
<p><i class="fa fa-square" style="color:#f7fbff"></i> Small (< {max_area*0.2:.0f})</p>
</div>
'''
m.get_root().html.add_child(folium.Element(legend_html))

# Add fullscreen button
plugins.Fullscreen().add_to(m)

# Save the map
output_path = os.path.join(output_dir, "map.html")
m.save(output_path)

print(f"Map saved successfully to: {output_path}")
print(f"Total subzones mapped: {len(gdf)}")
print(f"Area statistics:")
print(f"  Minimum area: {min_area:.2f}")
print(f"  Maximum area: {max_area:.2f}")
print(f"  Average area: {gdf['SHAPE.AREA'].mean():.2f}")
import folium
import geopandas as gpd
from pathlib import Path

# Ensure outputs directory exists
Path("outputs").mkdir(exist_ok=True)

# Read the data
gdf = gpd.read_file(r"D:\prompt_to_map\data\raw\dataset_2\MasterPlan2019SubzoneBoundaryNoSeaGEOJSON.geojson")

# Check and convert CRS if needed
if gdf.crs != "EPSG:4326":
    gdf = gdf.to_crs(epsg=4326)

# Define color mapping for the 5 regions
region_colors = {
    'CENTRAL REGION': '#FF6B6B',
    'EAST REGION': '#4ECDC4', 
    'NORTH REGION': '#45B7D1',
    'NORTH-EAST REGION': '#96CEB4',
    'WEST REGION': '#FECA57'
}

# Create folium map centered on Singapore
center_lat = gdf.geometry.centroid.y.mean()
center_lon = gdf.geometry.centroid.x.mean()

m = folium.Map(
    location=[center_lat, center_lon],
    zoom_start=11,
    tiles='OpenStreetMap'
)

# Add title
title_html = '''
<h3 align="center" style="font-size:20px"><b>Singapore Subzone Distribution by Region</b></h3>
'''
m.get_root().html.add_child(folium.Element(title_html))

# Add polygons to map
for idx, row in gdf.iterrows():
    region = row['REGION_N']
    color = region_colors.get(region, '#808080')
    
    # Create popup text
    popup_text = f"""
    <b>Subzone:</b> {row['SUBZONE_N']}<br>
    <b>Planning Area:</b> {row['PLN_AREA_N']}
    """
    
    folium.GeoJson(
        row['geometry'],
        style_function=lambda x, color=color: {
            'fillColor': color,
            'color': '#000000',
            'weight': 0.5,
            'fillOpacity': 0.6
        },
        popup=folium.Popup(popup_text, max_width=300),
        tooltip=f"Subzone: {row['SUBZONE_N']}"
    ).add_to(m)

# Create legend HTML
legend_html = '''
<div style="position:fixed;bottom:50px;left:50px;
            background-color:white;border:2px solid grey;
            z-index:9999;font-size:14px;
            padding:10px 14px;border-radius:4px;height:auto;">
<b>Region Legend</b><br>
<i class="fa fa-circle" style="color:#FF6B6B"></i>&nbsp;Central Region<br>
<i class="fa fa-circle" style="color:#4ECDC4"></i>&nbsp;East Region<br>
<i class="fa fa-circle" style="color:#45B7D1"></i>&nbsp;North Region<br>
<i class="fa fa-circle" style="color:#96CEB4"></i>&nbsp;North-East Region<br>
<i class="fa fa-circle" style="color:#FECA57"></i>&nbsp;West Region
</div>
'''

# Add legend to map
m.get_root().html.add_child(folium.Element(legend_html))

# Save the map
m.save("outputs/map.html")
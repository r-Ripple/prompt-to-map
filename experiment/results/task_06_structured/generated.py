from pathlib import Path
import geopandas as gpd
import folium
import numpy as np

Path("outputs").mkdir(exist_ok=True)

gdf = gpd.read_file("D:/prompt_to_map/data/raw/dataset_2/MasterPlan2019SubzoneBoundaryNoSeaGEOJSON.geojson")
if gdf.crs is None or gdf.crs.to_epsg() != 4326:
    gdf = gdf.to_crs(epsg=4326)

# Calculate centroid points for each polygon
gdf['centroid'] = gdf.geometry.centroid

# Get center of map
center = [gdf['centroid'].y.mean(), gdf['centroid'].x.mean()]
m = folium.Map(location=center, zoom_start=11)

# Calculate radius scaling based on SHAPE.LEN
min_perimeter = gdf['SHAPE.LEN'].min()
max_perimeter = gdf['SHAPE.LEN'].max()
min_radius = 3
max_radius = 15

for _, row in gdf.iterrows():
    # Scale radius based on perimeter
    normalized_perimeter = (row['SHAPE.LEN'] - min_perimeter) / (max_perimeter - min_perimeter)
    radius = min_radius + normalized_perimeter * (max_radius - min_radius)
    
    folium.CircleMarker(
        location=[row['centroid'].y, row['centroid'].x],
        radius=radius,
        color="steelblue",
        fill=True,
        fillColor="lightblue",
        fill_opacity=0.7,
        weight=2,
        popup=folium.Popup(
            f"<b>Subzone:</b> {row['SUBZONE_N']}<br><b>Planning Area:</b> {row['PLN_AREA_N']}", 
            max_width=250
        ),
    ).add_to(m)

# Add title
title_html = (
    '<h3 style="position:fixed;top:10px;left:50%;transform:translateX(-50%);'
    'z-index:1000;background:white;padding:8px 16px;border-radius:4px;'
    'box-shadow:0 2px 4px rgba(0,0,0,0.3);">'
    'Singapore Subzone Center Point Distribution</h3>'
)
m.get_root().html.add_child(folium.Element(title_html))

# Add legend
legend_html = (
    '<div style="position:fixed;bottom:50px;left:50px;'
    'background-color:white;border:2px solid grey;'
    'z-index:9999;font-size:14px;'
    'padding:10px 14px;border-radius:4px;height:auto;">'
    '<b>Legend</b><br>'
    '<i class="fa fa-circle" style="color:steelblue"></i>&nbsp;Subzone Center Points<br>'
    '<small>Point size proportional to subzone perimeter</small>'
    '</div>'
)
m.get_root().html.add_child(folium.Element(legend_html))

m.save("outputs/map.html")
from pathlib import Path
import geopandas as gpd
import folium

Path("outputs").mkdir(exist_ok=True)

gdf = gpd.read_file("D:/prompt_to_map/data/raw/dataset_2/MasterPlan2019SubzoneBoundaryNoSeaGEOJSON.geojson")
if gdf.crs is None or gdf.crs.to_epsg() != 4326:
    gdf = gdf.to_crs(epsg=4326)

center = [gdf.geometry.centroid.y.mean(), gdf.geometry.centroid.x.mean()]
m = folium.Map(location=center, zoom_start=11)

choropleth = folium.Choropleth(
    geo_data=gdf,
    data=gdf,
    columns=["SUBZONE_N", "SHAPE.AREA"],
    key_on="feature.properties.SUBZONE_N",
    fill_color="YlOrRd",
    fill_opacity=0.7,
    line_opacity=0.3,
    legend_name="Subzone Area (sq meters)",
    name="Choropleth",
).add_to(m)

folium.GeoJson(
    gdf,
    style_function=lambda x: {"fillOpacity": 0, "weight": 0},
    tooltip=folium.GeoJsonTooltip(
        fields=["SUBZONE_N", "SHAPE.AREA"],
        aliases=["Subzone Name", "Area (sq meters)"],
        localize=True,
    ),
).add_to(m)

folium.LayerControl().add_to(m)

title_html = (
    '<h3 style="position:fixed;top:10px;left:50%;transform:translateX(-50%);'
    'z-index:1000;background:white;padding:6px 12px;border-radius:4px;">'
    'Singapore Subzone Area Distribution</h3>'
)
m.get_root().html.add_child(folium.Element(title_html))

m.save("outputs/map.html")
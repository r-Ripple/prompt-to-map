from pathlib import Path
import geopandas as gpd
import folium
import numpy as np

Path("outputs").mkdir(exist_ok=True)

gdf = gpd.read_file(r"D:\NUS\prompt_to_map\data\raw\dataset_2\MasterPlan2019SubzoneBoundaryNoSeaGEOJSON.geojson")
if gdf.crs is None or gdf.crs.to_epsg() != 4326:
    gdf = gdf.to_crs(epsg=4326)

# 计算每个多边形的几何中心点
gdf['centroid'] = gdf.geometry.centroid

# 计算散点大小，根据周长等比例缩放
min_len = gdf['SHAPE.LEN'].min()
max_len = gdf['SHAPE.LEN'].max()
gdf['point_size'] = 3 + (gdf['SHAPE.LEN'] - min_len) / (max_len - min_len) * 15

# 计算地图中心
center_lat = gdf['centroid'].y.mean()
center_lon = gdf['centroid'].x.mean()
center = [center_lat, center_lon]

# 创建交互式地图
m = folium.Map(location=center, zoom_start=11)

# 添加散点标注
for _, row in gdf.iterrows():
    folium.CircleMarker(
        location=[row['centroid'].y, row['centroid'].x],
        radius=row['point_size'],
        color="darkblue",
        fill=True,
        fillColor="lightblue",
        fillOpacity=0.7,
        weight=2,
        popup=folium.Popup(
            f"<b>子区域:</b> {row['SUBZONE_N']}<br><b>规划区:</b> {row['PLN_AREA_N']}", 
            max_width=250
        ),
    ).add_to(m)

# 添加标题
title_html = '''
<h3 style="position:fixed;
           top:10px;
           left:50%;
           transform:translateX(-50%);
           z-index:1000;
           background:white;
           padding:10px 15px;
           border-radius:5px;
           border:2px solid #333;
           font-family:Arial;">
新加坡子区域中心点分布
</h3>
'''
m.get_root().html.add_child(folium.Element(title_html))

# 保存地图
m.save("outputs/map.html")
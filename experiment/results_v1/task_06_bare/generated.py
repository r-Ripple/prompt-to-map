import geopandas as gpd
import folium
import os
from shapely.geometry import Point
import numpy as np

# 确保输出目录存在
output_dir = "outputs"
if not os.path.exists(output_dir):
    os.makedirs(output_dir)

# 读取数据
data_path = r"D:\NUS\prompt_to_map\data\raw\dataset_2\MasterPlan2019SubzoneBoundaryNoSeaGEOJSON.geojson"
gdf = gpd.read_file(data_path)

# 打印数据信息
print("数据基本信息：")
print(f"子区域数量: {len(gdf)}")
print(f"数据列: {list(gdf.columns)}")
print(f"坐标参考系统: {gdf.crs}")

# 如果需要，转换为地理坐标系统
if gdf.crs != 'EPSG:4326':
    gdf = gdf.to_crs('EPSG:4326')

# 计算每个多边形的几何中心点（质心）
gdf['centroid'] = gdf.geometry.centroid
gdf['center_lat'] = gdf.centroid.y
gdf['center_lon'] = gdf.centroid.x

# 处理周长数据，确保为数值型
gdf['SHAPE.LEN'] = pd.to_numeric(gdf['SHAPE.LEN'], errors='coerce')
gdf = gdf.dropna(subset=['SHAPE.LEN'])

# 计算地图中心点（所有中心点的平均值）
center_lat = gdf['center_lat'].mean()
center_lon = gdf['center_lon'].mean()

# 创建基础地图
m = folium.Map(
    location=[center_lat, center_lon],
    zoom_start=11,
    tiles='OpenStreetMap'
)

# 计算散点大小的比例缩放
# 使用对数缩放以避免极端值
min_perimeter = gdf['SHAPE.LEN'].min()
max_perimeter = gdf['SHAPE.LEN'].max()

# 设置散点大小范围（像素）
min_size = 5
max_size = 20

# 为每个子区域添加散点标记
for idx, row in gdf.iterrows():
    # 计算散点大小（等比例缩放）
    normalized_perimeter = (row['SHAPE.LEN'] - min_perimeter) / (max_perimeter - min_perimeter)
    point_size = min_size + (max_size - min_size) * normalized_perimeter
    
    # 创建弹出信息
    popup_text = f"""
    <div style="font-family: Arial; font-size: 12px; width: 200px;">
        <b>子区域信息</b><br>
        <b>子区域名称:</b> {row['SUBZONE_N']}<br>
        <b>所属规划区:</b> {row['PLN_AREA_N']}<br>
        <b>子区域周长:</b> {row['SHAPE.LEN']:.2f}
    </div>
    """
    
    # 添加散点标记
    folium.CircleMarker(
        location=[row['center_lat'], row['center_lon']],
        radius=point_size,
        popup=folium.Popup(popup_text, max_width=250),
        tooltip=f"点击查看 {row['SUBZONE_N']} 详细信息",
        color='blue',
        fillColor='lightblue',
        fillOpacity=0.7,
        weight=2
    ).add_to(m)

# 添加图例
legend_html = f"""
<div style="position: fixed; 
            bottom: 50px; left: 50px; width: 200px; height: 90px; 
            background-color: white; border:2px solid grey; z-index:9999; 
            font-size:14px; padding: 10px">
<p><b>散点大小说明</b></p>
<p>• 大小代表子区域周长</p>
<p>• 最小周长: {min_perimeter:.0f}</p>
<p>• 最大周长: {max_perimeter:.0f}</p>
</div>
"""
m.get_root().html.add_child(folium.Element(legend_html))

# 添加标题
title_html = """
<div style="position: fixed; 
            top: 10px; left: 50%; transform: translateX(-50%);
            width: 400px; height: 50px;
            background-color: rgba(255, 255, 255, 0.8);
            border: 2px solid grey;
            z-index: 9999;
            font-size: 20px;
            font-weight: bold;
            text-align: center;
            padding-top: 15px;
            font-family: Arial;">
新加坡子区域中心点分布
</div>
"""
m.get_root().html.add_child(folium.Element(title_html))

# 保存地图
output_path = os.path.join(output_dir, "map.html")
m.save(output_path)

print(f"\n地图已保存至: {output_path}")
print(f"共显示了 {len(gdf)} 个子区域的中心点")
print(f"子区域周长范围: {min_perimeter:.2f} - {max_perimeter:.2f}")
print(f"地图中心坐标: ({center_lat:.4f}, {center_lon:.4f})")

# 显示一些统计信息
print("\n数据统计：")
print(f"规划区数量: {gdf['PLN_AREA_N'].nunique()}")
print("前5个最大周长的子区域:")
top_5 = gdf.nlargest(5, 'SHAPE.LEN')[['SUBZONE_N', 'PLN_AREA_N', 'SHAPE.LEN']]
for _, row in top_5.iterrows():
    print(f"  {row['SUBZONE_N']} ({row['PLN_AREA_N']}): {row['SHAPE.LEN']:.2f}")
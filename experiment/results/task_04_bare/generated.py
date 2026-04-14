import geopandas as gpd
import folium
import os
import numpy as np
from folium import plugins

# 确保输出目录存在
output_dir = "outputs"
if not os.path.exists(output_dir):
    os.makedirs(output_dir)

# 读取GeoJSON数据
data_path = r"D:\NUS\prompt_to_map\data\raw\dataset_2\MasterPlan2019SubzoneBoundaryNoSeaGEOJSON.geojson"
gdf = gpd.read_file(data_path)

# 检查数据
print(f"数据形状: {gdf.shape}")
print(f"列名: {gdf.columns.tolist()}")
print(f"面积字段统计信息:")
print(gdf['SHAPE.AREA'].describe())

# 创建地图，以新加坡为中心
singapore_center = [1.3521, 103.8198]
m = folium.Map(
    location=singapore_center,
    zoom_start=11,
    tiles='OpenStreetMap'
)

# 计算面积的分位数用于颜色分级
area_values = gdf['SHAPE.AREA'].values
area_min = area_values.min()
area_max = area_values.max()

# 添加分级填色图层
folium.Choropleth(
    geo_data=gdf,
    name='新加坡子区域面积分布',
    data=gdf,
    columns=['SUBZONE_N', 'SHAPE.AREA'],
    key_on='feature.properties.SUBZONE_N',
    fill_color='YlOrRd',  # 黄-橙-红色谱，颜色越深面积越大
    fill_opacity=0.7,
    line_opacity=0.2,
    legend_name='子区域面积 (平方米)',
    nan_fill_color='lightgray'
).add_to(m)

# 添加详细的悬停信息
def style_function(feature):
    return {
        'fillOpacity': 0,
        'color': 'transparent',
        'weight': 0
    }

def highlight_function(feature):
    return {
        'fillOpacity': 0.3,
        'color': 'black',
        'weight': 2
    }

# 创建带有详细信息的图层
geojson_layer = folium.GeoJson(
    gdf,
    style_function=style_function,
    highlight_function=highlight_function,
    tooltip=folium.features.GeoJsonTooltip(
        fields=['SUBZONE_N', 'SHAPE.AREA'],
        aliases=['子区域名称:', '面积 (平方米):'],
        localize=True,
        sticky=False,
        labels=True,
        style="""
            background-color: white;
            border: 2px solid black;
            border-radius: 3px;
            box-shadow: 3px;
        """,
        max_width=300
    )
)

geojson_layer.add_to(m)

# 添加标题
title_html = '''
             <h3 align="center" style="font-size:20px; font-family: Arial, sans-serif; 
             margin-top: 10px; margin-bottom: 10px; background-color: rgba(255,255,255,0.8); 
             padding: 10px; border-radius: 5px;">
             <b>新加坡子区域面积分布</b>
             </h3>
             '''
m.get_root().html.add_child(folium.Element(title_html))

# 添加全屏插件
plugins.Fullscreen().add_to(m)

# 添加图层控制
folium.LayerControl().add_to(m)

# 添加自定义的统计信息
stats_html = f'''
<div style="position: fixed; 
     top: 60px; right: 10px; width: 280px; height: 120px; 
     background-color: rgba(255, 255, 255, 0.9);
     border:2px solid grey; z-index:9999; font-size:12px;
     padding: 10px; border-radius: 5px;
     font-family: Arial, sans-serif;">
<h4 style="margin-top:0; margin-bottom:10px;">统计信息</h4>
<p><b>子区域总数:</b> {len(gdf)}</p>
<p><b>最大面积:</b> {area_max:,.0f} 平方米</p>
<p><b>最小面积:</b> {area_min:,.0f} 平方米</p>
<p><b>平均面积:</b> {area_values.mean():,.0f} 平方米</p>
</div>
'''
m.get_root().html.add_child(folium.Element(stats_html))

# 保存地图
output_path = os.path.join(output_dir, "map.html")
m.save(output_path)

print(f"交互式地图已保存到: {output_path}")
print(f"地图包含 {len(gdf)} 个子区域")
print(f"面积范围: {area_min:,.0f} - {area_max:,.0f} 平方米")

# 显示面积最大和最小的子区域
largest_subzone = gdf.loc[gdf['SHAPE.AREA'].idxmax()]
smallest_subzone = gdf.loc[gdf['SHAPE.AREA'].idxmin()]

print(f"\n面积最大的子区域: {largest_subzone['SUBZONE_N']} ({largest_subzone['SHAPE.AREA']:,.0f} 平方米)")
print(f"面积最小的子区域: {smallest_subzone['SUBZONE_N']} ({smallest_subzone['SHAPE.AREA']:,.0f} 平方米)")
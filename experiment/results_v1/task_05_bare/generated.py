import geopandas as gpd
import folium
import os

# 确保输出目录存在
output_dir = "outputs"
if not os.path.exists(output_dir):
    os.makedirs(output_dir)

# 读取GeoJSON数据
file_path = r"D:\NUS\prompt_to_map\data\raw\dataset_2\MasterPlan2019SubzoneBoundaryNoSeaGEOJSON.geojson"
gdf = gpd.read_file(file_path)

# 检查数据
print(f"数据形状: {gdf.shape}")
print(f"地区列表: {gdf['REGION_N'].unique()}")

# 定义每个地区的颜色
region_colors = {
    'CENTRAL REGION': '#FF6B6B',      # 红色
    'EAST REGION': '#4ECDC4',         # 青色
    'NORTH REGION': '#45B7D1',        # 蓝色
    'NORTH-EAST REGION': '#96CEB4',   # 绿色
    'WEST REGION': '#FFEAA7'          # 黄色
}

# 为每个子区域分配颜色
gdf['color'] = gdf['REGION_N'].map(region_colors)

# 计算地图中心点
bounds = gdf.total_bounds
center_lat = (bounds[1] + bounds[3]) / 2
center_lon = (bounds[0] + bounds[2]) / 2

# 创建folium地图
m = folium.Map(
    location=[center_lat, center_lon],
    zoom_start=11,
    tiles='OpenStreetMap'
)

# 添加每个子区域到地图
for idx, row in gdf.iterrows():
    # 创建弹出窗口内容
    popup_content = f"""
    <div style="font-family: Arial, sans-serif; width: 200px;">
        <h4 style="margin-bottom: 10px; color: #333;">子区域信息</h4>
        <p><strong>子区域名称:</strong><br>{row['SUBZONE_N']}</p>
        <p><strong>规划区名称:</strong><br>{row['PLN_AREA_N']}</p>
        <p><strong>所属地区:</strong><br>{row['REGION_N']}</p>
    </div>
    """
    
    # 添加多边形到地图
    folium.GeoJson(
        row.geometry,
        style_function=lambda x, color=row['color']: {
            'fillColor': color,
            'color': '#000000',
            'weight': 0.5,
            'fillOpacity': 0.7,
            'opacity': 0.8
        },
        popup=folium.Popup(popup_content, max_width=300),
        tooltip=f"{row['SUBZONE_N']} ({row['REGION_N']})"
    ).add_to(m)

# 创建图例HTML
legend_html = '''
<div style="position: fixed; 
            bottom: 50px; left: 50px; width: 200px; height: 160px; 
            background-color: white; border:2px solid grey; z-index:9999; 
            font-size:14px; padding: 10px; box-shadow: 2px 2px 5px rgba(0,0,0,0.3);
            ">
<h4 style="margin-top:0; margin-bottom:10px; text-align:center;">地区图例</h4>
'''

# 为每个地区添加图例项
for region, color in region_colors.items():
    region_display = region.replace(' REGION', '')  # 简化显示名称
    legend_html += f'''
    <div style="margin-bottom: 5px;">
        <i style="background:{color}; width: 18px; height: 18px; 
           float: left; margin-right: 8px; border: 1px solid #000;
           display: inline-block;"></i>
        <span style="font-size: 12px;">{region_display}</span>
    </div>
    '''

legend_html += '</div>'

# 添加图例到地图
m.get_root().html.add_child(folium.Element(legend_html))

# 添加标题
title_html = '''
<h3 align="center" style="font-size:20px; font-family: Arial, sans-serif; 
    margin-top:0; color: #333; background-color: rgba(255,255,255,0.8); 
    padding: 10px; border-radius: 5px; box-shadow: 2px 2px 5px rgba(0,0,0,0.2);">
    新加坡子区域按地区分布
</h3>
'''
m.get_root().html.add_child(folium.Element(title_html))

# 保存地图
output_path = os.path.join(output_dir, 'map.html')
m.save(output_path)

print(f"地图已成功保存到: {output_path}")
print(f"共处理了 {len(gdf)} 个子区域")
print("地区分布统计:")
for region in gdf['REGION_N'].value_counts().items():
    print(f"  {region[0]}: {region[1]} 个子区域")
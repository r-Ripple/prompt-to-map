import folium
import geopandas as gpd
import matplotlib.colors as mcolors
from pathlib import Path

# 确保输出目录存在
Path("outputs").mkdir(exist_ok=True)

# 读取数据
data_path = Path("D:/NUS/prompt_to_map/data/raw/dataset_2/MasterPlan2019SubzoneBoundaryNoSeaGEOJSON.geojson")
gdf = gpd.read_file(data_path)

# 检查并转换坐标系
if gdf.crs != 'EPSG:4326':
    gdf = gdf.to_crs(epsg=4326)

# 获取所有唯一的地区
regions = gdf['REGION_N'].unique()

# 为每个地区分配颜色
colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FFEAA7']
region_colors = dict(zip(regions, colors))

# 创建地图
m = folium.Map(
    location=[1.3521, 103.8198],  # 新加坡中心坐标
    zoom_start=11,
    tiles='OpenStreetMap'
)

# 添加子区域到地图
for idx, row in gdf.iterrows():
    # 弹出窗口内容
    popup_content = f"""
    <b>子区域:</b> {row['SUBZONE_N']}<br>
    <b>规划区:</b> {row['PLN_AREA_N']}
    """
    
    # 添加多边形
    folium.GeoJson(
        row['geometry'],
        style_function=lambda x, color=region_colors[row['REGION_N']]: {
            'fillColor': color,
            'color': 'black',
            'weight': 1,
            'fillOpacity': 0.7
        },
        popup=folium.Popup(popup_content, max_width=300),
        tooltip=row['SUBZONE_N']
    ).add_to(m)

# 创建图例
legend_html = '''
<div style="position: fixed; 
     bottom: 50px; left: 50px; width: 200px; height: 160px; 
     background-color: white; border:2px solid grey; z-index:9999; 
     font-size:14px; padding: 10px">
<p style="margin-top:0; font-weight:bold;">新加坡子区域按地区分布</p>
'''

for region, color in region_colors.items():
    legend_html += f'''
    <p style="margin: 5px 0;">
        <i class="fa fa-square" style="color:{color}; margin-right: 5px;"></i>
        {region}
    </p>
    '''

legend_html += '</div>'

# 添加图例到地图
m.get_root().html.add_child(folium.Element(legend_html))

# 添加标题
title_html = '''
<h3 align="center" style="font-size:20px; margin-top:0; color: #333333;">
新加坡子区域按地区分布
</h3>
'''
m.get_root().html.add_child(folium.Element(title_html))

# 保存地图
m.save('outputs/map.html')
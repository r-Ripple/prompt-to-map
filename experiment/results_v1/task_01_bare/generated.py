import pandas as pd
import folium
import os
from folium import plugins

# 确保输出目录存在
output_dir = 'outputs'
if not os.path.exists(output_dir):
    os.makedirs(output_dir)

# 读取数据
data_path = r"D:\NUS\prompt_to_map\data\raw\dataset_1\202602-citibike-tripdata_2.csv"
df = pd.read_csv(data_path)

print(f"数据集形状: {df.shape}")
print(f"列名: {df.columns.tolist()}")
print("\n前几行数据:")
print(df.head())
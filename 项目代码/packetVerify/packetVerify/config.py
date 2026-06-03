import os

# 从环境变量获取数据平面服务器地址，如果没有设置则使用默认值
DATA_PLANE_HOST = os.getenv('DATA_PLANE_HOST', 'http://127.0.0.1:8001') 
from django.contrib import admin
from django.urls import path
from controller.views import *

urlpatterns = [
    path("index", index),
    path("registe", registe),
    path("genTopo", genTopo),
    path("rib", RIB),
    path("fib", FIB),
    path("verifyTable", verifyTable),
    path("topoLink", topoLink),
    path("topoNode", topoNode),
    path("showController", showController),
    path('delete_rib', delete_rib_entries),
    path("update_rib", update_rib_entries),
    path("showRibInfo", show_rib_info),  # 显示 rib_wgy 数据
    path('srv6_convert_path', srv6_convert_path_to_routes, name='convert_path'),
    path('reverse_srv6_convert_path', reverse_srv6_convert_path_to_routes, name='convert_path'),
    path('convert_path', convert_path_to_routes, name='convert_path'),
    path('random_path', random_path, name='random_path'),
    path('random_all_paths', random_all_paths, name='random_all_paths'),
    path('proxy/route_table', proxy_route_table, name='proxy_route_table'),
    path('proxy_srv6_operations', proxy_srv6_operations, name='proxy_srv6_operations'),
]
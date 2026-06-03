#!/usr/bin/env python3
"""
测试路由器路径检查功能的脚本
"""

import sys
import os

# 添加项目路径到Python路径
sys.path.append('/Users/wanggeyuan/源地址验证/项目代码/packetVerify')

# 设置Django环境变量
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'packetVerify.settings')

import django
django.setup()

from controller.views import is_router_in_current_paths, current_generated_paths

def test_router_check_function():
    """测试路由器检查功能"""
    global current_generated_paths
    
    print("=== 测试路由器路径检查功能 ===")
    
    # 模拟一些路径数据
    test_paths = [
        {
            'sender': 'A',
            'receiver': 'B', 
            'visual_path': 'A → S1 → S2 → S5 → B',
            'path_numbers': [1, 2, 5]
        },
        {
            'sender': 'C',
            'receiver': 'D',
            'visual_path': 'C → S4 → S3 → S5 → D', 
            'path_numbers': [4, 3, 5]
        }
    ]
    
    # 设置测试路径数据
    current_generated_paths = test_paths
    print(f"设置测试路径数据: {len(current_generated_paths)} 条路径")
    for path in current_generated_paths:
        print(f"  - {path['visual_path']} (编号: {path['path_numbers']})")
    
    print("\n=== 测试路由器检查 ===")
    
    # 测试各个路由器
    test_routers = ['S1', 'S2', 'S3', 'S4', 'S5', 'S6']  # S6 不存在于路径中
    
    for router in test_routers:
        is_used, using_paths = is_router_in_current_paths(router)
        print(f"\n路由器 {router}:")
        print(f"  是否被使用: {'是' if is_used else '否'}")
        if is_used:
            print(f"  使用该路由器的路径数量: {len(using_paths)}")
            for path in using_paths:
                print(f"    - {path['sender']} → {path['receiver']}: {path['visual_path']}")
        else:
            print("  未被任何路径使用")
    
    print("\n=== 测试无效输入 ===")
    
    # 测试无效的路由器名称
    invalid_names = ['S0', 'S99', 'ABC', '', 'S1a']
    for name in invalid_names:
        is_used, using_paths = is_router_in_current_paths(name)
        print(f"'{name}': 被使用 = {is_used}, 路径数 = {len(using_paths)}")
    
    print("\n=== 测试空路径 ===")
    
    # 清空路径
    current_generated_paths = []
    is_used, using_paths = is_router_in_current_paths('S2')
    print(f"空路径情况下 S2: 被使用 = {is_used}, 路径数 = {len(using_paths)}")
    
    print("\n测试完成!")

if __name__ == '__main__':
    test_router_check_function()
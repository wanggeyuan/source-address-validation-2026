import json
import time
import os
import subprocess
from collections import deque
from threading import Timer, Lock
import traceback

from django.shortcuts import render
from django.http import HttpResponse, JsonResponse
# import cmdCPU
from device.models import *
from django.db import transaction
from device.config import CURRENT_DEVICE_NAME

import sys

# 在文件顶部添加一个全局变量来存储上一次的路由表
last_printed_routes = None
print_timer = None
route_queue = deque()
route_lock = Lock()

# 在文件开头添加接口映射关系
# INTERFACE_MAPPING = {
#     'v6_1': 'eth5',
#     'v6_3': 'eth3',
#     'v6_4': 'eth2'
# }
# # 在文件开头添加接口映射关系
# INTERFACE_MAPPING = {
#     'v6_1': 'eth5',
#     'v6_3': 'eth3',
#     'v6_2': 'eth2',
#     'v6_4': 'eth1'
# }
# # 在文件开头添加接口映射关系
INTERFACE_MAPPING = {
    'v6_1': 'eth5',
    'v6_3': 'eth3',
    'v6_2': 'eth2'
}
# # 在文件开头添加接口映射关系
# INTERFACE_MAPPING = {
#     'v6_1': 'eth5',
#     'v6_3': 'eth3',
#     'v6_2': 'eth2',
#     'v6_4': 'eth1'
# }
# # 在文件开头添加接口映射关系
# INTERFACE_MAPPING = {
#     'v6_1': 'eth5',
#     'v6_3': 'eth3',
#     'v6_2': 'eth2',
#     'v6_4': 'eth1'
# }

def index(request):
    return HttpResponse("Hello, world. You're at the device index.")


def infoSet(request):
    response = {'infoSet success'}
    return HttpResponse(response)


def netInfo(request):
    try:
        infos = netInfoModel.objects.all()
    except Exception as e:
        return HttpResponse(type(e).__name__ + " " + str(e), status=500)

    response = {}
    for info in infos:
        response[info.id] = {
            'ipAddress': info.ipAddress,
            'mask': info.mask,
            'arriveSpeed': info.arriveSpeed,
        }
    return JsonResponse(response)


def portInfo(request):
    try:
        # 获取设备名称参数
        device_name = request.GET.get('deviceName')
        
        if device_name:
            # 如果提供了设备名称,只返回该设备的端口信息
            infos = portInfoModel.objects.filter(deviceName=device_name)
        else:
            # 否则返回所有端口信息
            infos = portInfoModel.objects.all()
            
        if not infos.exists():
            return JsonResponse({
                'code': 404,
                'message': f'未找到设备 {device_name} 的端口信息' if device_name else '未找到任何端口信息',
                'data': []
            })
            
        # 构建响应数据
        port_list = []
        for info in infos:
            port_list.append({
                'ipAddress': info.ipAddress,
                'mask': info.mask,
                'arriveSpeed': info.arriveSpeed,
                'rx': info.rx,
                'tx': info.tx,
                'portName': info.portName,
                'deviceName': info.deviceName
            })
            
        response = {
            'code': 200,
            'message': 'success',
            'data': port_list
        }
        
        return JsonResponse(response)
        
    except Exception as e:
        return JsonResponse({
            'code': 500,
            'message': f'获取端口信息失败: {str(e)}',
            'data': []
        })
    
def addPortInfo(request):
    try:
        # 获取POST请求中的数据
        data = json.loads(request.body)
        
        # 验证必要字段
        required_fields = ['ipAddress', 'mask', 'arriveSpeed', 'rx', 'tx', 'portName', 'deviceName']
        for field in required_fields:
            if field not in data:
                return JsonResponse({
                    'code': 400,
                    'message': f'缺少必要字段: {field}',
                    'data': []
                })
        
        # 创建新的端口信息记录
        new_port = portInfoModel(
            ipAddress=data['ipAddress'],
            mask=data['mask'],
            arriveSpeed=data['arriveSpeed'],
            rx=data['rx'],
            tx=data['tx'],
            portName=data['portName'],
            deviceName=data['deviceName']
        )
        new_port.save()
        
        # 返回成功响应
        return JsonResponse({
            'code': 200,
            'message': '端口信息添加成功',
            'data': {
                'ipAddress': new_port.ipAddress,
                'mask': new_port.mask,
                'arriveSpeed': new_port.arriveSpeed,
                'rx': new_port.rx,
                'tx': new_port.tx,
                'portName': new_port.portName,
                'deviceName': new_port.deviceName
            }
        })
        
    except Exception as e:
        return JsonResponse({
            'code': 500,
            'message': f'添加端口信息失败: {str(e)}',
            'data': []
        })


def verifySwitch(request):
    payload = json.loads(request.body)
    device_id = payload.get('id')

    if device_id is not None:
        try:
            info = deviceInfoModel.objects.get(id=device_id)
            info.verifyMode = not info.verifyMode
            info.save()
            response = {'verifyMode': info.verifyMode}
            return JsonResponse(response, safe=False)
        except deviceInfoModel.DoesNotExist:
            return JsonResponse({'error': 'Device not found'}, status=404)
    else:
        return JsonResponse({'error': 'ID not provided'}, status=400)
    
def addDevice(request):
    try:
        # 解析请求数据
        print("开始解析请求数据...")
        payload = json.loads(request.body)
        print(f"请求数据: {payload}")
        
        # 检查设备名是否已存在
        device_name = payload.get('deviceName')
        print(f"检查设备名 '{device_name}' 是否已存在...")
        
        if deviceInfoModel.objects.filter(deviceName=device_name).exists():
            print(f"设备名 '{device_name}' 已存在")
            return JsonResponse({
                'success': False,
                'message': f"设备名 '{device_name}' 已存在，请使用其他设备名"
            })
        
        # 创建新设备
        print("开始创建新设备...")
        new_device = deviceInfoModel(
            deviceType=payload.get('deviceType'),
            deviceName=device_name,
            throughput=payload.get('throughput', 0),
            verifySpeed=payload.get('verifySpeed', 0),
            avgDelay=payload.get('avgDelay', 0.0),
            verifyMode=payload.get('verifyMode', False),
            tableUsage=payload.get('tableUsage', 0.0)
        )
        print(f"新设备对象创建完成: {new_device.__dict__}")
        
        # 保存到数据库
        print("正在保存到数据库...")
        new_device.save()
        print(f"设备保存成功,ID为: {new_device.id}")
        
        # 返回成功响应
        response_data = {
            'success': True,
            'message': '设备添加成功',
            'data': {
                'id': new_device.id,
                'deviceType': new_device.deviceType,
                'deviceName': new_device.deviceName,
                'throughput': new_device.throughput,
                'verifySpeed': new_device.verifySpeed,
                'avgDelay': new_device.avgDelay,
                'verifyMode': new_device.verifyMode,
                'tableUsage': new_device.tableUsage
            }
        }
        print(f"返回响应: {response_data}")
        return JsonResponse(response_data)
        
    except Exception as e:
        print(f"添加设备时发生错误: {str(e)}")
        return JsonResponse({
            'success': False,
            'message': f'添加设备失败: {str(e)}'
        }, status=500)
    
def deleteDevice(request):
    try:
        print("开始解析请求数据...")
        payload = json.loads(request.body)
        device_name = payload.get('deviceName')
        print(f"请求删除设备: {device_name}")
        
        # 使用事务确保原子性
        with transaction.atomic():
            try:
                # 先删除设备
                device = deviceInfoModel.objects.get(deviceName=device_name)
                device.delete()
                print(f"设备 {device_name} 删除成功")
                
                # 返回成功响应
                return JsonResponse({
                    'data': {
                        'success': True,
                        'message': f'设备 {device_name} 删除成功'
                    }
                })
                
            except deviceInfoModel.DoesNotExist:
                print(f"设备 {device_name} 不存在")
                return JsonResponse({
                    'data': {
                        'success': False,
                        'message': f'设备 {device_name} 不存在'
                    }
                }, status=404)
            
    except Exception as e:
        print(f"删除设备时发生错误: {str(e)}")
        return JsonResponse({
            'data': {
                'success': False,
                'message': f'删除设备失败: {str(e)}'
            }
        }, status=500)

def deleteDevicePorts(request):
    try:
        payload = json.loads(request.body)
        device_name = payload.get('deviceName')
        
        # 删除设备相关的所有端口
        ports = portInfoModel.objects.filter(deviceName=device_name)
        if ports.exists():
            ports.delete()
            return JsonResponse({
                'data': {
                    'success': True,
                    'message': f'设备 {device_name} 的端口信息删除成功'
                }
            })
        else:
            return JsonResponse({
                'data': {
                    'success': True,
                    'message': f'设备 {device_name} 没有相关的端口信息'
                }
            })
            
    except Exception as e:
        return JsonResponse({
            'data': {
                'success': False,
                'message': f'删除端口信息失败: {str(e)}'
            }
        }, status=500)
    
def deletePort(request):
    try:
        payload = json.loads(request.body)
        device_name = payload.get('deviceName')
        port_name = payload.get('portName')
        
        # 查找并删除指定的端口
        try:
            port = portInfoModel.objects.get(
                deviceName=device_name,
                portName=port_name
            )
            port.delete()
            
            return JsonResponse({
                'data': {
                    'success': True,
                    'message': f'端口 {port_name} 删除成功'
                }
            })
            
        except portInfoModel.DoesNotExist:
            return JsonResponse({
                'data': {
                    'success': False,
                    'message': f'端口不存在'
                }
            }, status=404)
            
    except Exception as e:
        return JsonResponse({
            'data': {
                'success': False,
                'message': f'删除端口失败: {str(e)}'
            }
        }, status=500)

def routeAdd(request):
    response = {'routeAdd success'}
    return HttpResponse(response)


def routeDel(request):
    response = {'routeDel success'}
    return HttpResponse(response)


def routeList(request):
    response = ['10.0.0.0/24 => 0', '10.0.1.0/24 => 1']
    return JsonResponse(response, safe=False)


def verifyAdd(request):
    response = {'verifyAdd success'}
    return HttpResponse(response)


def verifyDel(request):
    response = {'verifyDel success'}
    return HttpResponse(response)


def verifyList(request):
    response = ['10.0.0.0/24 & 0', '10.0.1.0/24 & 1']
    return JsonResponse(response, safe=False)


def deviceInfo(request):
    try:
        all_info = deviceInfoModel.objects.all()
        response = []
        for info in all_info:
            response.append({
                'id': info.id,
                'throughput': info.throughput,
                'verifySpeed': info.verifySpeed,
                'avgDelay': info.avgDelay,
                'verifyMode': info.verifyMode,
                'tableUsage': info.tableUsage,
                'deviceType': info.deviceType,  # 添加设备类型
                'deviceName': info.deviceName  # 添加设备名称
            })
        return JsonResponse(response, safe=False)
    except Exception as e:
        return HttpResponse(type(e).__name__ + " " + str(e), status=500)


def log(request):
    response = {"log......"}
    return HttpResponse(response)


def vpn(request):
    return HttpResponse("Hello, world. You're at the device vpn.")


def generate_and_execute_openwrt_commands(routes):
    """生成OpenWrt命令并执行"""
    commands = []
    processed_rules = set()  # 改用processed_rules来跟踪已处理的规则组合
    created_tables = set()  # 用于跟踪已创建的表
    table_counter = 100  # 从100开始分配表格编号
    
    # 添加脚本头部
    commands.extend([
        "#!/bin/sh",
        "",
        "# 自动生成的路由配置脚本",
        "",
        "# 删除所有与 table_from 相关的规则",
        "ip -6 rule show | grep 'table_from' | while read line; do",
        "    rule_num=$(echo $line | cut -d ':' -f 1)",
        "    ip -6 rule del prio $rule_num",
        "done",
        "",
        "# 删除旧的自定义路由表",
        "sed -i '/table_from/d' /etc/iproute2/rt_tables",
        "",
    ])
    
    for route in routes["根据路径转换后的路由表"]:
        try:
            source_network = route["源地址"]
            target_network = route["目标"]
            table_name = f"table_from_{source_network.split(':')[1].split('/')[0]}_{INTERFACE_MAPPING[route['入接口']]}"
            # print(f"处理路由: 源地址={source_network}, 目标={target_network}, 表名={table_name}")  # 调试语句
            
            # 检查接口映射是否存在
            if route['入接口'] not in INTERFACE_MAPPING:
                # print(f"跳过路由: 接口 {route['入接口']} 未配置映射关系")
                continue
            if route['出接口'] not in INTERFACE_MAPPING:
                # print(f"跳过路由: 接口 {route['出接口']} 未配置映射关系")
                continue
            
            # 生成规则的唯一标识（源地址+入接口）
            rule_key = f"{source_network}_{route['入接口']}"
            # print(f"规则唯一标识: {rule_key}")  # 打印规则的唯一标识
            
            # 如果是新的规则组合，添加规则
            if rule_key not in processed_rules:
                # print(f"添加新的规则组合: {rule_key}")  # 调试语句
                
                # 如果表还没有创建，创建新表
                if table_name not in created_tables:
                    commands.extend([
                        f"# 创建路由表 {table_name}",
                        f"cat /etc/iproute2/rt_tables | grep {table_name} || echo \"{table_counter} {table_name}\" >> /etc/iproute2/rt_tables",
                        "",
                        f"# 清空路由表 {table_name}",
                        f"ip -6 route flush table {table_name}",
                        ""
                    ])
                    created_tables.add(table_name)
                    table_counter += 1
                    # print(f"路由表 {table_name} 已创建并清空")  # 调试语句
                
                # 添加新的规则
                commands.extend([
                    f"# 添加规则到 {table_name} (入接口: {route['入接口']})",
                    f"ip -6 rule add from {source_network} iif {INTERFACE_MAPPING[route['入接口']]} lookup {table_name} prio 32764",
                    ""
                ])
                processed_rules.add(rule_key)
                # print(f"规则已添加到 {table_name}: {source_network} 通过 {route['入接口']}")  # 调试语句
            
            # 添加具体路由命令
            commands.append(f"# 添加从 {source_network} 到 {target_network} 的路由")
            commands.append(
                f"ip -6 route add {target_network} via {route['网关']} dev {INTERFACE_MAPPING[route['出接口']]} table {table_name}"
            )
            commands.append("")
            # print(f"路由命令已添加: {source_network} -> {target_network} via {route['网关']}")  # 调试语句
            
        except KeyError as e:
            # print(f"错误: 处理路由时发生错误，缺少必要的字段: {e}")
            continue
        except Exception as e:
            # print(f"错误: 处理路由时发生未知错误: {e}")
            continue
    
    # 创建tmp目录并保存命令到脚本文件
    try:
        # 获取当前文件所在目录
        current_dir = os.path.dirname(os.path.abspath(__file__))
        # print(f"当前目录: {current_dir}")  # 调试语句
        # 创建tmp目录
        tmp_dir = os.path.join(current_dir, 'tmp')
        if not os.path.exists(tmp_dir):
            os.makedirs(tmp_dir)
            # print(f"创建tmp目录: {tmp_dir}")  # 调试语句
        
        # 生成脚本文件路径
        script_path = os.path.join(tmp_dir, 'route_config.sh')
        
        # 保存命令到脚本文件
        with open(script_path, "w") as f:
            f.write("\n".join(commands))
            # print(f"命令已保存到脚本文件: {script_path}")  # 调试语句
        
        # 设置脚本可执行权限
        os.chmod(script_path, 0o755)
        # print(f"已设置脚本可执行权限: {script_path}")  # 调试语句
        
        # 执行脚本
        result = subprocess.run([script_path], capture_output=True, text=True)
        if result.returncode != 0:
            # print(f"脚本执行出错: {result.stderr}")
            pass
        else:
            # print(f"路由配置脚本执行成功，脚本保存在: {script_path}")
            pass
            
    except Exception as e:
        # print(f"脚本处理错误: {str(e)}")
        pass

def receiveRouteTable(request):
    try:
        global print_timer
        print(f"当前设备名称: {CURRENT_DEVICE_NAME}")
        payload = json.loads(request.body)
        route_table = payload.get('routeTable')

        if route_table is None:
            return JsonResponse({
                'code': 400,
                'message': '缺少路由表数据'
            }, status=400)
            
        # 过滤当前设备的路由表内容
        device_routes = [route for route in route_table if route['deviceName'] == CURRENT_DEVICE_NAME]
        
        # 构建格式化的路由表数据
        formatted_routes = {
            "设备名称": CURRENT_DEVICE_NAME,
            "根据路径转换后的路由表": [
                {
                    "入接口": route['in_interface'],
                    "出接口": route['out_interface'],
                    "源地址": route['source_network'],
                    "目标": route['target'],
                    "网关": route['gateway'],
                    "度量值": route['metric'],
                    "表": route['table'],
                    "说明": f"到达终端{route['target'][-1]}的路由：通过{route['deviceName']}转发到终端{route['target'][-1]}"
                }
                for route in device_routes
            ]
        }

        # 使用锁保护队列操作
        with route_lock:
            route_queue.append(formatted_routes)

        # 如果有定时器在运行，取消它
        if print_timer:
            print_timer.cancel()

        # 设置新的定时器
        def delayed_print():
            with route_lock:
                if route_queue:
                    # 找出路由表条目最多的那个路由表
                    final_routes = max(route_queue, 
                        key=lambda x: len(x["根据路径转换后的路由表"]))
                    route_queue.clear()  # 清空队列
                    print("\n最终路由表内容:")
                    print(json.dumps(final_routes, ensure_ascii=False, indent=2))
                    # 生成并执行OpenWrt命令
                    generate_and_execute_openwrt_commands(final_routes)

        print_timer = Timer(1.5, delayed_print)
        print_timer.start()

        return JsonResponse({
            'code': 200,
            'message': '路由表信息接收并配置成功'
        })

    except Exception as e:
        print(f"\n处理路由表时发生错误: {str(e)}")
        return JsonResponse({
            'code': 500,
            'message': f'接收路由表信息失败: {str(e)}'
        }, status=500)

def executeSRv6Operations(request):
    print(f"\n[DEBUG] 请求对象: {request.__dict__}")
    """执行SRv6路由操作"""
    try:
        print("\n[DEBUG] ====== 开始执行SRv6操作 ======")
        print(f"[DEBUG] 当前设备名称: {CURRENT_DEVICE_NAME}")
        
        # 打印原始请求数据
        print(f"[DEBUG] 原始请求体: {request.body.decode('utf-8')}")
        
        # 先执行固定的删除命令
        delete_commands = [
            "ip -6 route del fd00:12::/64 dev eth2 encap seg6 mode encap segs fd00:f::2 metric 1024 pref medium",
            "ip -6 route del fd00:12::/64 dev eth1 encap seg6 mode encap segs fd00:c::1,fd00:d::2 metric 1024 pref medium"
        ]
        
        print("\n[DEBUG] ====== 执行固定删除命令 ======")
        delete_results = []
        for cmd in delete_commands:
            print(f"\n[DEBUG] 执行删除命令: {cmd}")
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            delete_results.append({
                'command': cmd,
                'success': result.returncode == 0,
                'output': result.stdout,
                'error': result.stderr
            })
            print(f"[DEBUG] 删除命令执行结果:")
            print(f"[DEBUG] 返回码: {result.returncode}")
            print(f"[DEBUG] 标准输出: {result.stdout}")
            print(f"[DEBUG] 错误输出: {result.stderr}")
        
        # 继续处理请求中的操作
        payload = json.loads(request.body)
        print(f"[DEBUG] 解析后的payload: {json.dumps(payload, indent=2)}")

        # 获取operations并处理嵌套结构，只保留deviceName为S4的命令
        operations = payload.get('data', [])
        flat_operations = []
        for op in operations:
            if isinstance(op, dict) and 'data' in op:
                # 只添加deviceName为S4的命令
                s4_commands = [cmd for cmd in op['data'] if cmd.get('deviceName') == 'S4']
                flat_operations.extend(s4_commands)

        print(f"[DEBUG] 过滤后的S4操作列表: {json.dumps(flat_operations, indent=2)}")

        if not flat_operations:
            print("[DEBUG] 未找到S4的操作数据")
            return JsonResponse({
                'code': 200,
                'message': '没有需要执行的S4操作',
                'data': delete_results
            })

        print("\n[DEBUG] ====== 开始执行S4命令 ======")
        results = delete_results  # 将删除命令的结果加入到总结果中
        for op in flat_operations:
            if 'command' not in op:
                print(f"[WARN] 跳过无command字段的操作: {op}")
                continue
                
            print(f"\n[DEBUG] 准备执行命令: {op['command']}")
            
            # 执行命令
            result = subprocess.run(op['command'], shell=True, capture_output=True, text=True)
            
            execution_result = {
                'command': op['command'],
                'success': result.returncode == 0,
                'output': result.stdout,
                'error': result.stderr
            }
            results.append(execution_result)
            
            print(f"[DEBUG] 命令执行结果:")
            print(f"[DEBUG] 返回码: {result.returncode}")
            print(f"[DEBUG] 标准输出: {result.stdout}")
            print(f"[DEBUG] 错误输出: {result.stderr}")

        print("\n[DEBUG] ====== 所有命令执行完成 ======")
        print(f"[DEBUG] 完整执行结果: {json.dumps(results, indent=2)}")

        return JsonResponse({
            'code': 200,
            'message': 'S4的SRv6操作执行完成',
            'data': results
        })

    except json.JSONDecodeError as je:
        error_msg = f"JSON解析错误: {str(je)}"
        print(f"\n[ERROR] {error_msg}")
        return JsonResponse({
            'code': 400,
            'message': error_msg
        }, status=400)
    except Exception as e:
        error_msg = f"执行SRv6操作时发生错误: {str(e)}"
        print(f"\n[ERROR] {error_msg}")
        print(f"[ERROR] 错误类型: {type(e)}")
        print(f"[ERROR] 错误追踪:\n{traceback.format_exc()}")
        return JsonResponse({
            'code': 500,
            'message': error_msg
        }, status=500)

def executeReverseSRv6Operations(request):
    """执行反向SRv6分段路由操作"""
    try:
        print("\n[DEBUG] ====== 开始执行反向SRv6分段路由操作 ======")
        print(f"[DEBUG] 当前设备名称: {CURRENT_DEVICE_NAME}")
        
        # 打印原始请求数据
        print(f"[DEBUG] 原始请求体: {request.body.decode('utf-8')}")
        
        # 先执行固定的删除命令
        delete_commands = [
            "ip -6 route del fd00:10::/64 encap seg6 mode encap segs fd00:d::1,fd00:c::2 dev eth3 metric 1024 pref medium",
            "ip -6 route del fd00:10::2/64 dev eth2 encap seg6 mode encap segs fd00:f::1"
        ]
        
        print("\n[DEBUG] ====== 执行固定删除命令 ======")
        delete_results = []
        for cmd in delete_commands:
            print(f"\n[DEBUG] 执行删除命令: {cmd}")
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            delete_results.append({
                'command': cmd,
                'success': result.returncode == 0,
                'output': result.stdout,
                'error': result.stderr
            })
            print(f"[DEBUG] 删除命令执行结果:")
            print(f"[DEBUG] 返回码: {result.returncode}")
            print(f"[DEBUG] 标准输出: {result.stdout}")
            print(f"[DEBUG] 错误输出: {result.stderr}")
        
        payload = json.loads(request.body)
        print(f"[DEBUG] 解析后的payload: {json.dumps(payload, indent=2)}")

        # 获取operations并处理嵌套结构
        operations = payload.get('data', [])
        # 展平嵌套的数据结构并只保留S5的命令
        flat_operations = []
        for op in operations:
            if isinstance(op, dict) and 'data' in op:
                # 如果是嵌套结构，只添加deviceName为S5的命令
                s5_commands = [cmd for cmd in op['data'] if cmd.get('deviceName') == 'S5']
                flat_operations.extend(s5_commands)
            elif isinstance(op, dict) and 'command' in op and op.get('deviceName') == 'S5':
                # 如果是直接的命令结构且是S5的命令，直接添加
                flat_operations.append(op)

        print(f"[DEBUG] 过滤后的S5操作列表: {json.dumps(flat_operations, indent=2)}")

        if not flat_operations:
            print("[DEBUG] 未找到S5的操作数据")
            return JsonResponse({
                'code': 200,
                'message': '没有需要执行的S5操作',
                'data': delete_results  # 返回删除命令的结果
            })

        print("\n[DEBUG] ====== 开始执行S5的反向SRv6命令 ======")
        results = delete_results  # 将删除命令的结果加入到总结果中
        
        # 执行每个SRv6命令
        for op in flat_operations:
            if 'command' not in op:
                print(f"[WARN] 跳过无command字段的操作: {op}")
                continue
                
            print(f"\n[DEBUG] 准备执行S5的反向SRv6命令: {op['command']}")
            
            # 执行命令
            result = subprocess.run(op['command'], shell=True, capture_output=True, text=True)
            
            execution_result = {
                'command': op['command'],
                'success': result.returncode == 0,
                'output': result.stdout,
                'error': result.stderr
            }
            results.append(execution_result)
            
            print(f"[DEBUG] S5反向SRv6命令执行结果:")
            print(f"[DEBUG] 返回码: {result.returncode}")
            print(f"[DEBUG] 标准输出: {result.stdout}")
            print(f"[DEBUG] 错误输出: {result.stderr}")

        print("\n[DEBUG] ====== 所有S5反向SRv6命令执行完成 ======")
        print(f"[DEBUG] 完整执行结果: {json.dumps(results, indent=2)}")

        return JsonResponse({
            'code': 200,
            'message': 'S5的反向SRv6分段路由操作执行完成',
            'data': results
        })

    except json.JSONDecodeError as je:
        error_msg = f"JSON解析错误: {str(je)}"
        print(f"\n[ERROR] {error_msg}")
        return JsonResponse({
            'code': 400,
            'message': error_msg
        }, status=400)
    except Exception as e:
        error_msg = f"执行反向SRv6分段路由操作时发生错误: {str(e)}"
        print(f"\n[ERROR] {error_msg}")
        print(f"[ERROR] 错误类型: {type(e)}")
        print(f"[ERROR] 错误追踪:\n{traceback.format_exc()}")
        return JsonResponse({
            'code': 500,
            'message': error_msg
        }, status=500)

def health(request):
    """健康检查端点"""
    return JsonResponse({'status': 'ok'})

def router_name(request):
    """返回路由器名称"""
    print("CURRENT_DEVICE_NAME:", CURRENT_DEVICE_NAME)
    return JsonResponse({'router_name': CURRENT_DEVICE_NAME}) 
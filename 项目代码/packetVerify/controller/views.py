import json
import requests
from django.shortcuts import render
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from controller.models import *
from controller.funs import *
from api.models import *
from .models import RIB_Model, FIB_Model, verifyTable_Model, RIB_WGY_Model
from .route_converter import path_to_route_tables, generate_random_path, srv6, reverse_srv6, Network
from packetVerify.config import DATA_PLANE_HOST
import os
from concurrent.futures import ThreadPoolExecutor
import threading
import time
from django.conf import settings

# 全局变量存储网络实例
network_instance = Network()

# 添加一个常量或全局变量来存储已知的所有路由器名称
KNOWN_ROUTERS = ['S1', 'S2', 'S3', 'S4', 'S5']

# 添加一个缓存来存储主机和路由器名称的映射
router_name_cache = {}

# 全局变量存储当前生成的路径
current_generated_paths = []

def is_router_in_current_paths(router_name):
    """检查指定的路由器是否在当前生成的路径中被使用
    
    参数:
        router_name: 路由器名称，如 'S2'
        
    返回:
        tuple: (是否被使用, 使用该路由器的路径列表)
    """
    global current_generated_paths
    
    if not current_generated_paths:
        return False, []
    
    # 将路由器名称转换为编号 (S1->1, S2->2, etc.)
    router_number = None
    if router_name.startswith('S') and len(router_name) == 2:
        try:
            router_number = int(router_name[1:])
        except ValueError:
            return False, []
    else:
        return False, []
    
    using_paths = []
    for path in current_generated_paths:
        # 检查路径中是否包含该路由器编号
        if router_number in path.get('path_numbers', []):
            using_paths.append({
                'sender': path['sender'],
                'receiver': path['receiver'],
                'visual_path': path.get('visual_path', ''),
                'path_numbers': path.get('path_numbers', [])
            })
    
    return len(using_paths) > 0, using_paths

def index(request):
    response = HttpResponse("Hello, world. You're at the index.")
    return response

def registe(request):
    return HttpResponse("registe success")


def RIB(request):
    rib = RIB_Model.objects.all()
    response = {}
    for r in rib:
        if response.get(r.deviceId.id) is None:
            response[r.deviceId.id] = []
        response[r.deviceId.id].append({
            'srcIP': r.srcIP,
            'dstIP': r.dstIP,
            'nextHop': r.nextHop,
            'inInterfaceId': r.inInterfaceId,
            'outInterfaceId': r.outInterfaceId,
            'controller_ip': r.controller_ip
        })
        # 临时展示，控制3条路由表
        if len(response)> 2:
            break
    return JsonResponse(response)

def genTopo(request):
    topoInfo = analyze_routing_topology()
    try:
        response = []
        for deviceID, srcIP, dstIP, next_hop, inInterface, outInterface, controller_ip in topoInfo:
            response.append({
                'deviceId': deviceID,
                'srcIP': srcIP,
                'dstIP': dstIP,
                'next_hop': next_hop,
                'inInterface': inInterface,
                'outInterface': outInterface,
                'controller_ip':  controller_ip
            })
        return JsonResponse(response, safe=False)
    except Exception as e:
        print("error!!!", str(e))
        return HttpResponse(type(e).__name__ + " " + str(e), status=500)

def FIB(request):
    fib = analyze_fib()
    try:
        response = []
        for node, entries in fib.items():
            device = deviceModel.objects.get(id=int(node))  # 直接使用 node 作为设备ID
            for entry in entries:
                # 存入数据库操作，注意这里是更新覆盖的
                FIB_Model.objects.update_or_create(
                    deviceId_id=device,
                    dstIP=entry['dstIP'],
                    outInterfaceId=entry['outInterface']
                )
                response.append({
                    'deciceID': int(node),
                    'dstIP': entry['dstIP'],
                    'outInterfaceId': entry['outInterface']
                })
        return JsonResponse(response,safe=False)
    except Exception as e:
        return HttpResponse(f"Internal Server Error: {str(e)}", status=500)

def verifyTable(request):
    vt = analyze_vt()
    try:
        response = []
        for node, entries in vt.items():
            device = deviceModel.objects.get(id=int(node))  # 直接使用 node 作为设备ID
            for entry in entries:
                #存入数据库操作，注意这里是更新覆盖的
                verifyTable_Model.objects.update_or_create(
                    deviceId_id=device,
                    srcIP=entry['srcIP'],
                    inInterfaceId=entry['inInterface']
                )
                response.append({
                    'deciceID': int(node),
                    'srcIP': entry['srcIP'],
                    'inInterface': entry['inInterface']
                })
        return JsonResponse(response,safe=False)
    except Exception as e:
        return HttpResponse(f"Internal Server Error: {str(e)}", status=500)


# 拓扑链路信息
def topoLink(request):
    link_performance = analyze_link_performance()
    try:
        response = []  #
        for deviceID, performance in link_performance.items():
            response.append({
                'deviceID': deviceID,
                'link_performance': performance
            })
        return JsonResponse(response, safe=False)
    except Exception as e:
        print("error!!!", str(e))
        return HttpResponse(f"{type(e).__name__} {str(e)}", status=500)

def topoNode(request):
    node_performance = analyze_node_performance()
    try:
        response = []
        for deviceID, performance in node_performance.items():
            response.append( {
                'deviceID': deviceID,
                'node_performance': performance
            })
        return JsonResponse(response, safe=False)
    except Exception as e:
        print("error!!!", str(e))
        return HttpResponse(f"{type(e).__name__} {str(e)}", status=500)

def showController(request):
    rib_count = RIB_Model.objects.count()
    device_count = RIB_Model.objects.values('deviceId').distinct().count()
    path_num = 1
    deviceID = 1 #控制器只有一个只能先这一个
    rib = RIB_Model.objects.all()
    response = [{'deviceId':deviceID, 'ribLen': rib_count, 'pathNum': path_num, 'deviceNum': device_count}]
    return JsonResponse(response, safe=False)


#post请求来删掉RIB表项
@require_http_methods(["POST"])
def delete_rib_entries(request):
    device_id = request.GET.get('device_id') # 注意是从Get请求中提取device_id
    if not device_id:
        return JsonResponse({'status': 'error', 'message': 'Device ID is required'}, status=400)
    RIB_Model.objects.filter(deviceId_id=device_id).delete()
    return JsonResponse({
        'status': 'success'
    })

#post请求修改RIB表项
@require_http_methods(["POST"])
def update_rib_entries(request):
    device_id = request.GET.get('device_id')
    if not device_id:
        return JsonResponse({'status': 'error', 'message': 'Device ID is required'}, status=400)

    try:
        # 打印请求体用于调试
        request_body = request.body.decode('utf-8')
        print(f"Request body: {request_body}")

        data = json.loads(request_body)

        # 验证数据是否包含所有必需的字段
        required_fields = ['srcIP', 'dstIP', 'nextHop', 'inInterfaceId', 'outInterfaceId']
        if not all(field in data for field in required_fields):
            return JsonResponse({'status': 'error', 'message': 'Missing required fields'}, status=400)

        srcIP = data['srcIP']
        dstIP = data['dstIP']
        nextHop = data['nextHop']
        inInterfaceId = data['inInterfaceId']
        outInterfaceId = data['outInterfaceId']

        # 尝试根据 device_id 查找记录
        rib_entry = RIB_Model.objects.filter(deviceId_id=device_id).first()
        if not rib_entry:
            return JsonResponse({'status': 'error', 'message': 'Record not found'}, status=404)

        # 更新记录字段
        rib_entry.srcIP = srcIP
        rib_entry.dstIP = dstIP
        rib_entry.nextHop = nextHop
        rib_entry.inInterfaceId = inInterfaceId
        rib_entry.outInterfaceId = outInterfaceId
        rib_entry.save()

        return JsonResponse({'status': 'success'})
    except json.JSONDecodeError:
        return JsonResponse({'status': 'error', 'message': 'Invalid JSON format'}, status=400)
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=400)

def show_rib_info(request):
    ribs = RIB_WGY_Model.objects.all()  # 获取所有 rib_wgy 数据
    response = []
    for rib in ribs:
        response.append({
            'interface': rib.interface,
            'target': rib.target,
            'gateway': rib.gateway,
            'metric': rib.metric,
            'table': rib.table,
            'description': rib.description,
            'deviceName': rib.deviceName,
        })
    return JsonResponse(response, safe=False, json_dumps_params={'ensure_ascii': False})

def srv6_convert_path_to_routes(request):
    """处理路径转换请求"""
    try:
        # 获取参数
        sender = request.GET.get('sender')
        receiver = request.GET.get('receiver')
        path = request.GET.get('path')
        
        if not all([sender, receiver, path]):
            return JsonResponse({
                'success': False,
                'message': '缺少必要参数'
            })
        
        # 将路径字符串转换为数字列表
        path_numbers = [int(x) for x in path.split()]
        
        # 调用转换函数
        result = srv6(sender, receiver, path_numbers)
        print("result:", result)
        
        return JsonResponse(result)
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        })

def reverse_srv6_convert_path_to_routes(request):
    """处理路径转换请求"""
    try:
        # 获取参数
        sender = request.GET.get('sender')
        receiver = request.GET.get('receiver')
        path = request.GET.get('path')
        
        if not all([sender, receiver, path]):
            return JsonResponse({
                'success': False,
                'message': '缺少必要参数'
            })
        
        # 将路径字符串转换为数字列表
        path_numbers = [int(x) for x in path.split()]
        
        # 调用转换函数
        result = reverse_srv6(sender, receiver, path_numbers)
        print("result:", result)
        
        return JsonResponse(result)
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        })

def convert_path_to_routes(request):
    """处理路径转换请求"""
    try:
        # 获取参数
        sender = request.GET.get('sender')
        receiver = request.GET.get('receiver')
        path = request.GET.get('path')
        
        if not all([sender, receiver, path]):
            return JsonResponse({
                'success': False,
                'message': '缺少必要参数'
            })
        
        # 将路径字符串转换为数字列表
        path_numbers = [int(x) for x in path.split()]
        
        # 调用转换函数
        result = path_to_route_tables(sender, receiver, path_numbers)
        print("result:", result)
        
        return JsonResponse(result)
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        })

def random_path(request):
    """处理随机生成路径的请求"""
    try:
        sender = request.GET.get('sender')
        receiver = request.GET.get('receiver')
        
        if not all([sender, receiver]):
            return JsonResponse({
                'success': False,
                'message': '缺少必要参数'
            })
        
        # 使用全局网络实例
        success, result = generate_random_path(sender, receiver, network=network_instance)
        
        if success:
            return JsonResponse({
                'success': True,
                'data': result
            })
        else:
            return JsonResponse({
                'success': False,
                'message': result
            })
            
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        })

def random_all_paths(request):
    """为所有终端对生成随机路径"""
    global current_generated_paths  # 声明使用全局变量
    try:
        # 获取优先级路由器参数
        priority_router = request.GET.get('priority_router', '').strip()
        
        # 所有终端列表
        terminals = ['A', 'B', 'C', 'D']
        all_paths = []
        failed_paths = []
        
        # 为每对终端生成路径
        for i in range(len(terminals)):
            for j in range(i + 1, len(terminals)):
                sender = terminals[i]
                receiver = terminals[j]
                
                # 使用全局的 network_instance 而不是创建新的实例
                # 传递优先级路由器参数
                success, result = network_instance.find_random_path(sender, receiver, priority_router)
                
                if success:
                    all_paths.append({
                        'sender': sender,
                        'receiver': receiver,
                        'visual_path': result['visual_path'],
                        'path_numbers': result['path_numbers']
                    })
                else:
                    failed_paths.append({
                        'sender': sender,
                        'receiver': receiver,
                        'error': result
                    })
        
        # 存储当前生成的路径到全局变量
        current_generated_paths = all_paths.copy()
        
        # 如果没有找到任何路径，返回相应的错误信息
        if not all_paths and failed_paths:
            error_messages = [f"{path['sender']} -> {path['receiver']}: {path['error']}" for path in failed_paths]
            return JsonResponse({
                'data': {
                    'success': False,
                    'message': "无法在当前拓扑中生成任何有效路径。当前有路由器离线，请检查网络连接。",
                    'failed_paths': error_messages
                }
            })

        return JsonResponse({
            'data': {
                'success': True,
                'data': all_paths
            }
        })
    except Exception as e:
        return JsonResponse({
            'data': {
                'success': False,
                'message': str(e)
            }
        })

def route_table_view(request):
    return render(request, 'route_table.html', {
        'DATA_PLANE_HOST': DATA_PLANE_HOST
    })

@csrf_exempt
def proxy_route_table(request):
    """
    代理转发路由表到多个数据平面服务器
    """
    if request.method == 'POST':
        try:
            # 同时支持 DATA_PLANE_HOST 和 DATA_PLANE_HOSTS 环境变量
            data_plane_host = os.environ.get('DATA_PLANE_HOSTS', '') or os.environ.get('DATA_PLANE_HOST', '')
            data_plane_hosts = [host.strip() for host in data_plane_host.split(',') if host.strip()]
            
            print("data_plane_hosts:", data_plane_hosts)
            if not data_plane_hosts:
                return JsonResponse({
                    'code': 400,
                    'message': '未配置数据平面地址'
                })

            # 从请求体获取路由表数据
            route_table_data = json.loads(request.body)
            
            def send_to_data_plane(host):
                try:
                    response = requests.post(
                        f"{host.strip()}/device/receiveRouteTable",
                        json=route_table_data,
                        headers={'Content-Type': 'application/json'},
                        timeout=5
                    )
                    return {
                        'host': host,
                        'success': response.status_code == 200,
                        'message': response.json().get('message', str(response.status_code))
                    }
                except Exception as e:
                    return {
                        'host': host,
                        'success': False,
                        'message': str(e)
                    }
            
            # 并行发送到所有数据平面
            with ThreadPoolExecutor(max_workers=len(data_plane_hosts)) as executor:
                results = list(executor.map(send_to_data_plane, data_plane_hosts))
            
            return JsonResponse({
                'code': 200,
                'message': '路由表发送完成',
                'data': {
                    'results': results
                }
            })
            
        except Exception as e:
            return JsonResponse({
                'code': 500,
                'message': f'发送路由表失败: {str(e)}'
            })
    
    return JsonResponse({
        'code': 405,
        'message': 'Only POST method is allowed'
    })

@csrf_exempt
def proxy_srv6_operations(request):
    """代理转发SRv6路由操作到数据平面服务器"""
    if request.method == 'POST':
        try:
            # 获取数据平面地址
            data_plane_host = os.environ.get('DATA_PLANE_HOSTS', '') or os.environ.get('DATA_PLANE_HOST', '')
            data_plane_hosts = [host.strip() for host in data_plane_host.split(',') if host.strip()]
            
            if not data_plane_hosts:
                return JsonResponse({
                    'code': 400,
                    'message': '未配置数据平面地址'
                })

            # 从请求体获取操作数据
            operations_data = json.loads(request.body)
            
            def send_to_data_plane(host):
                try:
                    response = requests.post(
                        f"{host.strip()}/device/executeSRv6Operations",
                        json=operations_data,
                        headers={'Content-Type': 'application/json'},
                        timeout=5
                    )
                    return {
                        'host': host,
                        'success': response.status_code == 200,
                        'message': response.json().get('message', str(response.status_code))
                    }
                except Exception as e:
                    return {
                        'host': host,
                        'success': False,
                        'message': str(e)
                    }
            
            # 并行发送到所有数据平面
            with ThreadPoolExecutor(max_workers=len(data_plane_hosts)) as executor:
                results = list(executor.map(send_to_data_plane, data_plane_hosts))
            
            return JsonResponse({
                'code': 200,
                'message': 'SRv6操作发送完成',
                'data': {
                    'results': results
                }
            })
            
        except Exception as e:
            return JsonResponse({
                'code': 500,
                'message': f'发送SRv6操作失败: {str(e)}'
            })
    
    return JsonResponse({
        'code': 405,
        'message': 'Only POST method is allowed'
    })

def check_router_health(router_host):
    """检查单个路由器的健康状态"""
    try:
        response = requests.get(f"{router_host}/device/health", timeout=2)
        return response.status_code == 200
    except:
        return False

def get_router_name_from_host(host):
    """从主机地址中提取路由器名称，并缓存结果"""
    try:
        # 如果已经有缓存的名称，直接返回
        if host in router_name_cache:
            return router_name_cache[host]
            
        # 否则请求路由器获取名称
        response = requests.get(f"{host}/device/router_name", timeout=2)
        if response.status_code == 200:
            data = response.json()
            router_name = data.get('data', {}).get('router_name')
            if router_name:
                # 缓存结果
                router_name_cache[host] = router_name
                return router_name
    except Exception as e:
        print(f"请求错误: {e}")
        # 如果请求失败，检查是否有缓存的名称
        if host in router_name_cache:
            return router_name_cache[host]
    return None

def heartbeat_monitor():
    """心跳监控主函数"""
    global router_name_cache
    
    # 完整的路由器列表
    full_router_set = set(KNOWN_ROUTERS)
    
    # 上一次在线的路由器集合，初始为空
    last_online_routers = set()
    
    while True:
        data_plane_hosts = os.environ.get('DATA_PLANE_HOSTS', '').split(',')
        online_routers = set()
        host_router_map = {}  # 临时存储主机和路由器的映射
        
        for host in data_plane_hosts:
            host = host.strip()
            if not host:
                continue
                
            is_alive = check_router_health(host)
            router_name = get_router_name_from_host(host)
            
            if is_alive and router_name:
                online_routers.add(router_name)
                host_router_map[host] = router_name
                print(f"路由器 {router_name} ({host}) 在线")
            elif router_name:
                print(f"路由器 {router_name} ({host}) 离线")
                # 如果有名称但不在线，删除缓存
                if host in router_name_cache:
                    del router_name_cache[host]
            else:
                print(f"未知路由器 ({host}) 离线")
        
        # 更新缓存
        router_name_cache = {h: r for h, r in host_router_map.items()}
        
        # 检查在线路由器列表是否发生变化
        if online_routers != last_online_routers:
            print("\n检测到路由器在线状态发生变化")
            print(f"上次在线: {', '.join(sorted(last_online_routers)) if last_online_routers else '无'}")
            print(f"当前在线: {', '.join(sorted(online_routers)) if online_routers else '无'}")
            
            # 重新初始化网络拓扑
            print("\n重新初始化网络拓扑...")
            network_instance.__init__()  # 重新初始化网络实例，恢复到完整拓扑
            
            # 找出所有当前离线的路由器
            offline_routers = full_router_set - online_routers
            
            # 从拓扑中移除所有离线路由器的连接
            if offline_routers:
                print(f"从拓扑中移除离线路由器: {', '.join(sorted(offline_routers))}")
                for router in offline_routers:
                    network_instance.remove_router_connections(router)
            
            # 显示更新后的拓扑
            print("\n更新后的拓扑结构：")
            network_instance.show_current_topology()
            
            # 检查当前拓扑是否能连通所有终端
            print("\n检查当前拓扑连通性:")
            terminals = ['A', 'B', 'C', 'D']
            for i in range(len(terminals)):
                for j in range(i + 1, len(terminals)):
                    sender = terminals[i]
                    receiver = terminals[j]
                    success, result = network_instance.find_random_path(sender, receiver)
                    status = "✓ 可达" if success else "✗ 不可达"
                    print(f"  {sender} -> {receiver}: {status}")
        
        print("\n当前在线路由器列表:")
        if online_routers:
            for router in sorted(online_routers):
                print(f"- {router}")
        else:
            print("- 没有路由器在线")
        print("-" * 50)
        
        # 更新上次在线的路由器列表
        last_online_routers = online_routers
        
        time.sleep(5)  # 每5秒检查一次

# 在views.py的顶部，启动心跳监控线程
heartbeat_thread = threading.Thread(target=heartbeat_monitor, daemon=True)
heartbeat_thread.start()
import requests
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
import json
from packetVerify.config import DATA_PLANE_HOST
from controller.views import is_router_in_current_paths


def showDevice(request):
    # device_url = f'{DATA_PLANE_HOST}/device'
    device_url = 'http://127.0.0.1:8001/device'
    response = []

    try:
        device_info = json.loads(requests.get(f'{device_url}/deviceInfo').text).get('data')
        for device in device_info:
            response.append({
                'deviceId': device['id'],
                'deviceInfo': {
                    'throughput': device['throughput'],
                    'verifySpeed': device['verifySpeed'],
                    'avgDelay': device['avgDelay'],
                    'verifyMode': device['verifyMode'],
                    'tableUsage': device['tableUsage'],
                    'deviceType': device['deviceType'],  # 添加设备类型
                    'deviceName': device['deviceName']  # 添加设备名称
                }
            })
        return JsonResponse(response, safe=False)

    except requests.exceptions.RequestException as e:
        return JsonResponse({'error': 'Failed to fetch device info', 'details': str(e)}, status=500)
    except Exception as e:
        return JsonResponse({'error': 'An error occurred', 'details': str(e)}, status=500)

def getPort(request):
    # 从请求参数中获取设备名称
    device_name = request.GET.get('deviceName')
    print(f"设备名称: {device_name}")
    
    if not device_name:
        return JsonResponse({'code': 400, 'message': '设备名称不能为空'})
        
    # device_url = f'{DATA_PLANE_HOST}/device'
    device_url = 'http://127.0.0.1:8001/device'
    try:
        # 使用设备名称作为参数获取端口信息
        port_response = requests.get(f'{device_url}/portInfo', params={'deviceName': device_name})
        port_data = port_response.json()
        # print(f"端口响应: {port_data}")
        # print(f"端口响应状态码: {port_response.status_code}")
        if port_response.status_code == 200:
            # 获取嵌套的data中的code
            inner_code = port_data.get('data', {}).get('code')
            print(f"内部code: {inner_code}")    
            if inner_code == 404:
                # 如果内部code是404,返回错误信息
                response = {
                    'code': 404,
                    'message': port_data.get('data', {}).get('message', '获取端口信息失败'),
                    'data': []
                }
            else:
                # 否则返回成功和端口数据
                devicePort = port_data.get('data', {}).get('data', [])
                print(f"端口数据: {devicePort}")
                response = {
                    'code': 200,
                    'message': 'success', 
                    'data': {
                        'devicePort': devicePort
                    }
                }
        else:
            response = {
                'code': port_response.status_code,
                'message': port_data.get('message', '获取端口信息失败')
            }
            
        return JsonResponse(response)
        
    except requests.exceptions.RequestException as e:
        return JsonResponse({
            'code': 500,
            'message': f'请求端口信息失败: {str(e)}'
        })
    except Exception as e:
        return JsonResponse({
            'code': 500, 
            'message': f'发生未知错误: {str(e)}'
        })

# 用于跟踪请求次数的全局计数器
def verifySet(request):
    payload = json.loads(request.body)
    device_id = payload.get('id')

    if device_id is not None:
        # device_url = f'{DATA_PLANE_HOST}/device'
        device_url = 'http://127.0.0.1:8001/device'
        response = requests.post(device_url + '/verifySwitch', json={'id': device_id})
        response_data = response.json().get('data')
        return JsonResponse(response_data, safe=False)
    else:
        return JsonResponse({'error': 'ID not provided'}, status=400)

def addDevice(request):
    try:
        # 从请求中获取数据
        payload = json.loads(request.body)
        print(f"添加设备请求数据: {payload}")
        
        # 转发请求到远程服务器
        # device_url = f'{DATA_PLANE_HOST}/device'
        device_url = 'http://127.0.0.1:8001/device'
        response = requests.post(device_url + '/addDevice', json=payload)
        
        # 获取响应数据
        response_data = response.json()
        
        # 返回响应
        return JsonResponse(response_data, safe=False)
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'添加设备失败: {str(e)}'
        }, status=500)

def addPort(request):
    try:
        # 从请求中获取数据
        payload = json.loads(request.body)
        print(f"添加端口信息请求数据: {payload}")
        
        # 转发请求到远程服务器
        # device_url = f'{DATA_PLANE_HOST}/device'
        device_url = 'http://127.0.0.1:8001/device'
        response = requests.post(f'{device_url}/addPortInfo', json=payload)
        
        # 获取响应数据
        response_data = response.json()
        
        # 返回响应
        return JsonResponse(response_data, safe=False)
        
    except Exception as e:
        return JsonResponse({
            'code': 500,
            'message': f'添加端口信息失败: {str(e)}',
            'data': []
        })

def deleteDevice(request):
    try:
        # 从请求中获取数据
        payload = json.loads(request.body)
        print(f"删除设备请求数据: {payload}")
        
        # 获取设备名称
        device_name = payload.get('deviceName')
        if not device_name:
            return JsonResponse({
                'data': {
                    'data': {
                        'success': False,
                        'message': '缺少设备名称参数'
                    }
                }
            })
        
        # 检查设备是否在当前生成的路径中被使用
        is_used, using_paths = is_router_in_current_paths(device_name)
        
        if is_used:
            # 构建详细的路径信息用于错误提示
            path_details = []
            for path in using_paths:
                path_details.append(f"{path['sender']} → {path['receiver']} (路径: {path['visual_path']})")
            
            return JsonResponse({
                'data': {
                    'data': {
                        'success': False,
                        'message': f'无法删除设备 {device_name}：该设备正在被以下路径使用，请先清除相关路径后再删除设备。\n\n正在使用的路径：\n' + '\n'.join(path_details),
                        'error_code': 'DEVICE_IN_USE',
                        'using_paths': using_paths
                    }
                }
            })
        
        # 如果设备没有被使用，继续正常的删除流程
        # 转发请求到远程服务器删除设备
        # device_url = f'{DATA_PLANE_HOST}/device'
        device_url = 'http://127.0.0.1:8001/device'
        device_response = requests.post(f'{device_url}/deleteDevice', json=payload)
        
        # 如果设备删除成功，再删除端口信息
        if device_response.status_code == 200:
            # 转发请求到远程服务器删除端口
            port_response = requests.post(f'{device_url}/deleteDevicePorts', json=payload)
            
            if port_response.status_code == 200:
                return JsonResponse({
                    'data': {
                        'data': {
                            'success': True,
                            'message': f'设备及其端口信息删除成功'
                        }
                    }
                })
            else:
                return JsonResponse({
                    'data': {
                        'data': {
                            'success': False,
                            'message': f'设备删除成功但端口删除失败'
                        }
                    }
                })
        
        # 获取响应数据
        response_data = device_response.json()
        return JsonResponse(response_data)
        
    except Exception as e:
        return JsonResponse({
            'data': {
                'data': {
                    'success': False,
                    'message': f'删除设备失败: {str(e)}'
                }
            }
        }, status=500)

def deletePort(request):
    try:
        # 从请求中获取数据
        payload = json.loads(request.body)
        print(f"删除端口请求数据: {payload}")
        
        # 转发请求到远程服务器
        # device_url = f'{DATA_PLANE_HOST}/device'
        device_url = 'http://127.0.0.1:8001/device'
        response = requests.post(f'{device_url}/deletePort', json=payload)
        
        # 获取响应数据
        response_data = response.json()
        
        # 返回响应
        return JsonResponse(response_data)
        
    except Exception as e:
        return JsonResponse({
            'data': {
                'success': False,
                'message': f'删除端口失败: {str(e)}'
            }
        }, status=500)

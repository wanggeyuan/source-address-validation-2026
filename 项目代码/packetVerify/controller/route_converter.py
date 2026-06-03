import random

class Router:
    """路由器类，用于表示网络中的路由器设备"""
    def __init__(self, name):
        self.name = name
        self.interfaces = {}
        self.routing_table = []

class Network:
    """网络类，用于管理整个网络拓扑和路由表生成
    
    属性:
        routers: 存储网络中所有路由器的字典
        terminals: 存储网络中所有终端设备的字典
    """
    def __init__(self):
        self.routers = {}  # 存储网络中的所有路由器
        self.terminals = {}  # 存储网络中的所有终端设备
        self.initialize_network()  # 初始化网络拓扑结构

    def initialize_network(self):
        """初始化网络拓扑结构包括终端设备和路由器连接信息"""
        # 定义终端设备的网络配置，包括名称、网段和IP地址
        self.terminals = {
            "A": {"name": "终端A", "network": "fd00:5::/64", "address": "fd00:5::2/64"},  # 终端A的网络配置
            "B": {"name": "终端B", "network": "fd00:6::/64", "address": "fd00:6::2/64"},  # 终端B的网络配置
            "C": {"name": "终端C", "network": "fd00:10::/64", "address": "fd00:10::2/64"},  # 终端C的网络配置
            "D": {"name": "终端D", "network": "fd00:12::/64", "address": "fd00:12::2/64"}  # 终端D的网络配置
        }

        # 定义网络拓扑连接关系列表
        connections = [
            ("S1", "v6_1", "A", "v6_1", "fd00:5::/64", "fd00:5::1/64", "fd00:5::2/64"),  # S1与终端A的连接
            # ("S1", "v6_2", "B", "v6_1", "fd00:6::/64", "fd00:6::1/64", "fd00:6::2/64"),  # S1与终端B的连接
            ("S1", "v6_3", "S2", "v6_1", "fd00:7::/64", "fd00:7::1/64", "fd00:7::2/64"),
            ("S1", "v6_4", "S4", "v6_3", "fd00:8::/64", "fd00:8::1/64", "fd00:8::2/64"),
            ("S2", "v6_2", "S3", "v6_1", "fd00:A::/64", "fd00:A::1/64", "fd00:A::2/64"),
            ("S3", "v6_2", "S4", "v6_4", "fd00:C::/64", "fd00:C::1/64", "fd00:C::2/64"),
            ("S3", "v6_3", "S5", "v6_3", "fd00:D::/64", "fd00:D::1/64", "fd00:D::2/64"),
            ("S4", "v6_1", "C", "v6_1", "fd00:10::/64", "fd00:10::1/64", "fd00:10::2/64"),
            ("S4", "v6_2", "S5", "v6_2", "fd00:F::/64", "fd00:F::1/64", "fd00:F::2/64"),
            ("S5", "v6_1", "D", "v6_1", "fd00:12::/64", "fd00:12::1/64", "fd00:12::2/64"),
            ("S5", "v6_4", "B", "v6_1", "fd00:6::/64", "fd00:6::1/64", "fd00:6::2/64")
        ]

        # 遍历连接列表并建立每个连接
        for r1, i1, r2, i2, net, addr1, addr2 in connections:
            self.add_connection(r1, i1, r2, i2, net, addr1, addr2)  # 建立每个连接

    def add_router(self, name):
        """添加路由器到网络中
        
        参数:
            name: 路由器名称
        """
        if name not in self.routers:  # 检查路由器是否已存在
            self.routers[name] = Router(name)  # 如果不存在，创建新的路由器对象

    def add_connection(self, router1, interface1, router2, interface2, network, addr1, addr2):
        """添加设备之间的连接
        
        参数:
            router1: 第一个设备名称
            interface1: 第一个设备的接口名称
            router2: 第二个设备名称
            interface2: 第二个设备的接口名称
            network: 连接的网段
            addr1: 第一个设备的IP地址
            addr2: 第二个设备的IP地址
        """
        if router1.startswith('S'):  # 检查第一个设备是否为路由器（以'S'开头）
            self.add_router(router1)  # 如果是路由器，确保路由器对象存在
        if router2.startswith('S'):  # 检查第二个设备是否为路由器
            self.add_router(router2)  # 如果是路由器，确保路由器对象存在
        
        if router1.startswith('S'):  # 如果第一个设备是路由器
            self.routers[router1].interfaces[interface1] = {  # 为第一个路由器添加接口配置
                "connected_to": router2,  # 连接的对端设备名称
                "network": network,       # 接口所属的网段
                "address": addr1          # 接口的IP地址
            }
        if router2.startswith('S'):  # 如果第二个设备是路由器
            self.routers[router2].interfaces[interface2] = {  # 为第二个路由器添加接口配置
                "connected_to": router1,  # 连接的对端设备名称
                "network": network,       # 接口所属的网段
                "address": addr2          # 接口的IP地址
            }

    def validate_path(self, source, target, path_numbers):
        """验证通信路径的有效性
        
        参数:
            source: 源终端设备
            target: 目标终端设备
            path_numbers: 路径上的路由器编号列表
            
        返回:
            tuple: (是否有效, 错误信息)
        """
        # 构建完整路径
        # 将源终端设备、路径上的路由器(每个路由器编号前加"S"前缀)和目标终端设备组合成一个完整的路径列表
        full_path = [source] + [f"S{num}" for num in path_numbers] + [target]
        
        # 检查每对相邻节点是否直接相连
        for i in range(len(full_path)-1):
            current = full_path[i]
            next_hop = full_path[i+1]
            
            # 检查当前节点是路由器的情况
            if current.startswith('S'):
                router = self.routers[current]
                # 检查是否有通向下一跳的接口
                if not any(info['connected_to'] == next_hop for info in router.interfaces.values()):
                    return False, f"错误：{current} 和 {next_hop} 之间没有直接连接"
            
            # 检查当前节点是终端的情况
            else:
                first_router = full_path[i+1]
                if not any(info['connected_to'] == current for info in self.routers[first_router].interfaces.values()):
                    return False, f"错误：终端 {current} 和路由器 {first_router} 之间没有直接连接"
        
        return True, "路径有效"

    def convert_path_to_routing_tables(self, source, target, path_numbers):
        """根据指定的通信路径生成双向路由表
        
        参数:
            source: 源终端设备
            target: 目标终端设备
            path_numbers: 路径上的路由器编号列表
            
        异常:
            ValueError: 当路径无效时抛出
        """
        # 首先验证路径
        is_valid, message = self.validate_path(source, target, path_numbers)
        if not is_valid:
            raise ValueError(message)
        
        # 清空之前的路由表
        for router in self.routers.values():
            router.routing_table = []
        
        # 构建完整路径（包括终端设备）
        full_path = [source] + [f"S{num}" for num in path_numbers] + [target]
        
        # 只为路径上的路由器添加路由表项
        if f"S{path_numbers[-1]}" in self.routers:  # 检查最后一个路由器
            last_router = self.routers[f"S{path_numbers[-1]}"]
            # 如果最后一个路由器直连目标终端，不添加路由表
            if any(info['connected_to'] == target for info in last_router.interfaces.values()):
                path_numbers = path_numbers[:-1]  # 移除最后一个路由器
        
        # 添加正向路径（source -> target）的路由表
        self.add_path(full_path[0], self.terminals[target], full_path)
        
        # 添加反向路径（target -> source）的路由表
        reverse_path = list(reversed(full_path))  # 反转路径
        self.add_path(reverse_path[0], self.terminals[source], reverse_path)

    def get_router_table(self, router_name):
        """获取指定路由器的路由表
        
        参数:
            router_name: 路由器名称
            
        返回:
            list: 路由表项列表
        """
        if router_name not in self.routers:
            return []
        
        router = self.routers[router_name]
        if not router.routing_table:
            return []

        return [{
            'out_interface': entry['out_interface'],
            'in_interface': entry['in_interface'],
            'source_network': entry['source_network'],
            'target': entry['target'],
            'gateway': entry['gateway'],
            'metric': entry['metric'],
            'table': entry['table'],
            'description': entry['description'],
            'deviceName': router_name
        } for entry in router.routing_table]
    
    def add_path(self, source, target, path):
        """根据通信路径为路由器生成路由表项"""
        # 获取源终端的网络地址作为源地址
        source_network = self.terminals[path[0]]["network"] if path[0] in self.terminals else None
        
        # 遍历路径中的每个路由器
        for i in range(len(path)-1):
            current = path[i]
            next_hop = path[i+1]
            prev_hop = path[i-1] if i > 0 else path[0]  # 获取上一跳设备
            
            # 如果当前节点是路由器
            if current.startswith('S'):
                # 如果目标是直连的终端设备，不需要添加路由表项
                if next_hop == target and not next_hop.startswith('S'):
                    continue
                
                # 找到出接口和下一跳的地址
                out_interface = None
                in_interface = None  # 新增入接口
                gateway = None
                
                # 确定入接口
                for intf, info in self.routers[current].interfaces.items():
                    if info['connected_to'] == prev_hop:
                        in_interface = intf
                    elif info['connected_to'] == next_hop:
                        out_interface = intf
                        # 如果下一跳是路由器，使用下一跳的接口地址作为网关
                        if next_hop.startswith('S'):
                            for next_intf, next_info in self.routers[next_hop].interfaces.items():
                                if next_info['connected_to'] == current:
                                    gateway = next_info['address'].split('/')[0]
                                    break
                        # 如果下一跳是终端，用终端地址作为网关
                        else:
                            gateway = self.terminals[next_hop]['address'].split('/')[0]
                
                if out_interface and gateway:
                    route_entry = {
                        "out_interface": out_interface,  # 改名为out_interface
                        "in_interface": in_interface,    # 新增入接口
                        "source_network": source_network,  # 新增源地址
                        "target": target["network"],
                        "gateway": gateway,
                        "metric": "auto",
                        "table": "auto",
                        "description": f"到达{target['name']}的路由：通过{next_hop}转发到{target['name']}"
                    }
                    
                    if not any(r["target"] == route_entry["target"] and 
                              r["gateway"] == route_entry["gateway"] 
                              for r in self.routers[current].routing_table):
                        self.routers[current].routing_table.append(route_entry)

    def find_random_path(self, source, target, priority_router=None):
        """随机生成一条从源到目标的有效路径
        
        参数:
            source: 源终端设备（如 'A'）
            target: 目标终端设备（如 'D'）
            priority_router: 优先经过的路由器（如 'S1'），可选
            
        返回:
            tuple: (是否成功, 路径或错误信息)
        """
        def get_neighbors(node):
            """获取节点的所有邻居"""
            neighbors = []
            if node.startswith('S'):
                # 如果是路由器，从接口信息获取邻居
                for info in self.routers[node].interfaces.values():
                    neighbors.append(info['connected_to'])
            else:
                # 如果是终端，找到与之相连的路由器
                for router in self.routers.values():
                    for info in router.interfaces.values():
                        if info['connected_to'] == node:
                            neighbors.append(router.name)
            return neighbors

        def find_path(current, target, visited):
            """使用DFS找到一条随机路径"""
            if current == target:
                return [current]
            
            neighbors = get_neighbors(current)
            random.shuffle(neighbors)  # 随机化邻居顺序
            
            for next_node in neighbors:
                if next_node not in visited:
                    visited.add(next_node)
                    path = find_path(next_node, target, visited)
                    if path:
                        return [current] + path
            return None

        try:
            # 如果指定了优先路由器，必须经过该路由器且避免重复节点
            if priority_router and priority_router.strip():
                priority_router = priority_router.strip()
                
                # 检查优先路由器是否存在于拓扑中
                if priority_router not in self.routers:
                    return False, f"指定的优先路由器 {priority_router} 不存在于当前拓扑中"
                
                # 使用改进的BFS算法避免重复节点
                def find_path_via_priority(source, target, must_visit):
                    """使用BFS找到经过指定节点且无重复的最短路径"""
                    from collections import deque
                    
                    # 第一段：从源到优先路由器
                    queue1 = deque([(source, [source])])
                    visited1 = {source}
                    path_to_priority = None
                    
                    while queue1:
                        current, path = queue1.popleft()
                        if current == must_visit:
                            path_to_priority = path
                            break
                        
                        for neighbor in get_neighbors(current):
                            if neighbor not in visited1:
                                visited1.add(neighbor)
                                queue1.append((neighbor, path + [neighbor]))
                    
                    if not path_to_priority:
                        return None
                    
                    # 第二段：从优先路由器到目标，避免重复第一段的节点
                    forbidden = set(path_to_priority[:-1])  # 不能重复经过第一段的节点
                    queue2 = deque([(must_visit, [must_visit])])
                    visited2 = {must_visit}
                    
                    while queue2:
                        current, path = queue2.popleft()
                        if current == target:
                            # 合并路径，去掉重复的优先路由器节点
                            return path_to_priority + path[1:]
                        
                        for neighbor in get_neighbors(current):
                            if neighbor not in visited2 and neighbor not in forbidden:
                                visited2.add(neighbor)
                                queue2.append((neighbor, path + [neighbor]))
                    
                    return None
                
                full_path = find_path_via_priority(source, target, priority_router)
                
                if not full_path:
                    return False, f"无法找到经过优先路由器 {priority_router} 且无重复节点的有效路径"
                
            else:
                # 没有指定优先路由器，使用DFS找简单路径
                visited = {source}
                full_path = find_path(source, target, visited)
                
                if not full_path:
                    return False, "找不到有效路径"
            
            # 验证路径中是否有重复节点
            if len(full_path) != len(set(full_path)):
                return False, "生成的路径包含重复节点，算法需要优化"
            
            # 提取路由器编号
            router_numbers = []
            for node in full_path[1:-1]:  # 排除源终端和目标终端
                if node.startswith('S'):
                    router_numbers.append(int(node[1:]))
            
            # 生成可视化路径
            visual_path = ' -> '.join(full_path)
            
            return True, {
                'path_numbers': router_numbers,
                'visual_path': visual_path,
                'full_path': ','.join(full_path),  # 添加完整路径字符串
                'priority_router': priority_router if priority_router else None  # 记录使用的优先路由器
            }
                
        except Exception as e:
            return False, f"生成路径时出错: {str(e)}"

    def remove_router_connections(self, router_name):
        """删除指定路由器相关的所有连接"""
        if router_name not in self.routers:
            print(f"路由器 {router_name} 不存在于拓扑中")
            return
            
        # 找出所有与该路由器相关的接口和连接
        connected_routers = set()
        
        # 获取该路由器所有的连接信息
        router = self.routers[router_name]
        for interface_name, interface_info in list(router.interfaces.items()):
            connected_to = interface_info['connected_to']
            
            # 找到连接到的另一端是路由器的情况
            if connected_to.startswith('S'):
                connected_routers.add(connected_to)
                
                # 删除另一端路由器的相应连接
                if connected_to in self.routers:
                    other_router = self.routers[connected_to]
                    # 找到对应的接口并删除
                    for other_if_name, other_if_info in list(other_router.interfaces.items()):
                        if other_if_info['connected_to'] == router_name:
                            del other_router.interfaces[other_if_name]
                            print(f"从路由器 {connected_to} 删除到 {router_name} 的连接")
            
            # 终端连接无需特殊处理
        
        # 删除当前路由器
        if router_name in self.routers:
            del self.routers[router_name]
            print(f"路由器 {router_name} 从拓扑中移除")
            
        return connected_routers
        
    def show_current_topology(self):
        """显示当前的网络拓扑连接情况"""
        print("\n当前网络拓扑连接:")
        for router_name, router in self.routers.items():
            print(f"\n{router_name} 的连接:")
            for interface_name, interface_info in router.interfaces.items():
                print(f"  - 接口 {interface_name} 连接到 {interface_info['connected_to']}")

def generate_random_path(source, target, network=None):
    """生成随机路径函数"""
    if network is None:
        network = Network()  # 如果未提供网络实例，创建一个新的
    return network.find_random_path(source, target)

def path_to_route_tables(source, target, path):
    """将通信路径转换为所有路由器的路由表
    
    参数:
        source: 源终端设备（如 'A'）
        target: 目标终端设备（如 'D'）
        path: 通信路径上的路由器编号列表（如 [1,2,3,5]）
    
    返回:
        dict: 包含所有路由器路由表的字典
    """
    try:
        network = Network()
        network.convert_path_to_routing_tables(source, target, path)
        
        # 收集所有路由器的路由表
        all_tables = []
        for router in [f'S{num}' for num in path]:
            router_table = network.get_router_table(router)
            all_tables.extend(router_table)
        
        return {
            'success': True,
            'data': all_tables
        }
    except ValueError as e:
        return {
            'success': False,
            'message': str(e)
        } 
    
def srv6(source, target, path):
    """将通信路径转换为路由表配置，支持SRv6分段路由"""
    try:
        print(f"\n[DEBUG] 开始处理路径: {source} -> {' -> '.join(f'S{n}' for n in path)} -> {target}")
        
        network = Network()
        route_operations = []
        
        # 清空所有路由器的路由表
        for router in network.routers.values():
            router.routing_table = []
        print("[DEBUG] 已清空所有路由器的路由表")

        # 定义接口映射关系
        interface_mapping = {
            'v6_1': 'eth5',
            'v6_2': 'eth2',
            'v6_3': 'eth3',
            'v6_4': 'eth1'
        }
        
        # 构建完整路径
        full_path = [source] + [f'S{num}' for num in path] + [target]
        print(f"[DEBUG] 完整路径: {' -> '.join(full_path)}")
        
        # 获取目标终端的网络地址
        target_network = network.terminals[target]["address"].split('/')[0]
        print(f"[DEBUG] 目标网络地址: {target_network}")
        
        # 只在第一个路由器上执行操作
        first_router = f'S{path[0]}'
        next_router = f'S{path[1]}' if len(path) > 1 else target
        print(f"[DEBUG] 执行操作的路由器: {first_router}")
        print(f"[DEBUG] 下一跳: {next_router}")
        
        # 1. 添加清空路由表的操作
        flush_command = 'ip -6 route flush table table_from_10_gre1'
        route_operations.append({
            'deviceName': first_router,
            'operation': 'flush',
            'command': flush_command
        })
        print(f"[DEBUG] 清空路由表命令: {flush_command}")
        
        # 2. 找到第一个路由器到下一跳的出接口并进行映射
        out_interface = None
        for interface, info in network.routers[first_router].interfaces.items():
            if info['connected_to'] == next_router:
                out_interface = interface
                break
        
        if not out_interface:
            raise ValueError(f"找不到从{first_router}到{next_router}的出接口")
        
        print(f"[DEBUG] 原始出接口: {out_interface}")
            
        # 将v6接口映射为eth接口
        eth_interface = interface_mapping.get(out_interface)
        if not eth_interface:
            raise ValueError(f"找不到接口{out_interface}的映射关系")
        
        print(f"[DEBUG] 映射后的出接口: {eth_interface}")
        
        # 3. 构建段地址列表（只获取下一跳的入口IP，如果有下下跳则再获取下下跳的入口IP）
        segments = []
        print("\n[DEBUG] 构建段地址列表:")
        
        # 获取下一跳路由器的入口IP
        for interface, info in network.routers[next_router].interfaces.items():
            if info['connected_to'] == first_router:
                segment_addr = info['address'].split('/')[0]
                segments.append(segment_addr)
                print(f"  - {next_router}的入口IP: {segment_addr}")
                break
        
        # 只有在有下下跳，且下下跳是路由器时，才获取下下跳的入口IP
        if len(path) > 2:
            next_next_router = f'S{path[2]}'
            for interface, info in network.routers[next_next_router].interfaces.items():
                if info['connected_to'] == next_router:
                    segment_addr = info['address'].split('/')[0]
                    segments.append(segment_addr)
                    print(f"  - {next_next_router}的入口IP: {segment_addr}")
                    break
        
        # 4. 构建SRv6路由命令，使用映射后的eth接口
        srv6_command = f'ip -6 route add {target_network}/64 dev {eth_interface} encap seg6 mode encap segs {",".join(segments)} table table_from_10_gre1'
        route_operations.append({
            'deviceName': first_router,
            'operation': 'add',
            'command': srv6_command
        })
        print(f"\n[DEBUG] SRv6路由命令: {srv6_command}")
        
        print("\n[DEBUG] 所有操作:")
        for op in route_operations:
            print(f"  在 {op['deviceName']} 上执行: {op['command']}")
        
        return {
            'success': True,
            'data': route_operations
        }
        
    except Exception as e:
        print(f"\n[ERROR] 发生错误: {str(e)}")
        return {
            'success': False,
            'message': str(e)
        }

def reverse_srv6(source, target, path):
    """将反向通信路径转换为路由表配置，支持SRv6分段路由（从target到source）"""
    try:
        print(f"\n[DEBUG] 开始处理反向路径: {target} -> {' -> '.join(f'S{n}' for n in reversed(path))} -> {source}")
        
        network = Network()
        route_operations = []
        
        # 清空所有路由器的路由表
        for router in network.routers.values():
            router.routing_table = []
        print("[DEBUG] 已清空所有路由器的路由表")

        # 定义接口映射关系
        interface_mapping = {
            'v6_1': 'eth5',
            'v6_2': 'eth2',
            'v6_3': 'eth3',
            'v6_4': 'eth1'
        }
        
        # 构建反向完整路径
        full_path = [target] + [f'S{num}' for num in reversed(path)] + [source]
        print(f"[DEBUG] 完整反向路径: {' -> '.join(full_path)}")
        
        # 获取目标终端（原source）的网络地址
        target_network = network.terminals[source]["address"].split('/')[0]
        print(f"[DEBUG] 目标网络地址: {target_network}")
        
        # 在最后一个路由器上执行操作（反向路径的第一个路由器）
        first_router = f'S{path[-1]}'  # 使用原路径的最后一个路由器
        next_router = f'S{path[-2]}' if len(path) > 1 else source  # 下一跳是原路径的倒数第二个路由器
        print(f"[DEBUG] 执行操作的路由器: {first_router}")
        print(f"[DEBUG] 下一跳: {next_router}")
        
        # 1. 添加清空路由表的操作（两个表）
        flush_commands = [
            'ip -6 route flush table table_from_12_gre1'
        ]
        for flush_command in flush_commands:
            route_operations.append({
                'deviceName': first_router,
                'operation': 'flush',
                'command': flush_command
            })
            print(f"[DEBUG] 清空路由表命令: {flush_command}")
        
        # 2. 找到第一个路由器到下一跳的出接口并进行映射
        out_interface = None
        for interface, info in network.routers[first_router].interfaces.items():
            if info['connected_to'] == next_router:
                out_interface = interface
                break
        
        if not out_interface:
            raise ValueError(f"找不到从{first_router}到{next_router}的出接口")
        
        print(f"[DEBUG] 原始出接口: {out_interface}")
            
        # 将v6接口映射为eth接口
        eth_interface = interface_mapping.get(out_interface)
        if not eth_interface:
            raise ValueError(f"找不到接口{out_interface}的映射关系")
        
        print(f"[DEBUG] 映射后的出接口: {eth_interface}")
        
        # 3. 构建反向段地址列表
        segments = []
        print("\n[DEBUG] 构建反向段地址列表:")
        
        # 获取下一跳路由器的入口IP
        for interface, info in network.routers[next_router].interfaces.items():
            if info['connected_to'] == first_router:
                segment_addr = info['address'].split('/')[0]
                segments.append(segment_addr)
                print(f"  - {next_router}的入口IP: {segment_addr}")
                break
        
        # 如果有下下跳，获取下下跳的入口IP
        if len(path) > 2:
            next_next_router = f'S{path[-3]}'  # 使用原路径的倒数第三个路由器
            for interface, info in network.routers[next_next_router].interfaces.items():
                if info['connected_to'] == next_router:
                    segment_addr = info['address'].split('/')[0]
                    segments.append(segment_addr)
                    print(f"  - {next_next_router}的入口IP: {segment_addr}")
                    break
        
        # 4. 构建反向SRv6路由命令
        srv6_command = f'ip -6 route add {target_network}/64 dev {eth_interface} encap seg6 mode encap segs {",".join(segments)} table table_from_12_gre1'
        route_operations.append({
            'deviceName': first_router,
            'operation': 'add',
            'command': srv6_command
        })
        print(f"\n[DEBUG] 反向SRv6路由命令: {srv6_command}")
        
        print("\n[DEBUG] 所有反向操作:")
        for op in route_operations:
            print(f"  在 {op['deviceName']} 上执行: {op['command']}")
        
        return {
            'success': True,
            'data': route_operations
        }
        
    except Exception as e:
        print(f"\n[ERROR] 发生错误: {str(e)}")
        return {
            'success': False,
            'message': str(e)
        }
#!/usr/bin/env python3
# traffic_generator.py  ——  高速发包器 TUI + 速率控制 (基于 probe_shell.py)

import socket, threading, time, asyncio, queue, os, math
from prompt_toolkit import Application
from prompt_toolkit.layout import Layout, HSplit, Window
from prompt_toolkit.widgets import TextArea
from prompt_toolkit.patch_stdout import patch_stdout
from scapy.all import IPv6, UDP, Raw, send, Ether, sendp
import struct

# ───────────────────── 配 置 ───────────────────── #
ENDPOINTS = {
    "A": "fd00:5::2",
    "B": "fd00:6::2", 
    "C": "fd00:10::2",
    "D": "fd00:12::2",
}
PORT = 5005
DEFAULT_RATE_MBPS = 10    # 默认发包速率 10 Mbps
DEFAULT_PKT_SIZE = 1024   # 默认包大小 1024 bytes
MAX_RATE_MBPS = 1000     # 最大速率限制 1000 Mbps

# ──────────────── 速率控制类 ──────────────── #
class RateController:
    def __init__(self, rate_mbps, packet_size):
        self.rate_mbps = rate_mbps
        self.packet_size = packet_size
        self.bits_per_packet = packet_size * 8
        self.target_pps = (rate_mbps * 1e6) / self.bits_per_packet  # packets per second
        self.interval = 1.0 / self.target_pps if self.target_pps > 0 else 0
        self.last_send_time = 0
        
    def wait(self):
        """等待到下一个发包时间"""
        if self.interval <= 0:
            return
        current_time = time.perf_counter()
        elapsed = current_time - self.last_send_time
        if elapsed < self.interval:
            time.sleep(self.interval - elapsed)
        self.last_send_time = time.perf_counter()
    
    def update_rate(self, rate_mbps, packet_size=None):
        """更新发包速率"""
        self.rate_mbps = rate_mbps
        if packet_size:
            self.packet_size = packet_size
            self.bits_per_packet = packet_size * 8
        self.target_pps = (rate_mbps * 1e6) / self.bits_per_packet
        self.interval = 1.0 / self.target_pps if self.target_pps > 0 else 0

# ──────────────── 统计收集器 ──────────────── #
class TrafficStats:
    def __init__(self):
        self.lock = threading.Lock()
        self.reset()
    
    def reset(self):
        with self.lock:
            self.start_time = time.perf_counter()
            self.packets_sent = 0
            self.bytes_sent = 0
            self.last_update = self.start_time
            self.current_pps = 0
            self.current_mbps = 0
    
    def update(self, packet_size):
        with self.lock:
            current_time = time.perf_counter()
            self.packets_sent += 1
            self.bytes_sent += packet_size
            
            # 计算实时速率 (每秒更新一次)
            if current_time - self.last_update >= 1.0:
                duration = current_time - self.start_time
                if duration > 0:
                    self.current_pps = self.packets_sent / duration
                    self.current_mbps = (self.bytes_sent * 8) / (duration * 1e6)
                self.last_update = current_time
    
    def get_stats(self):
        with self.lock:
            duration = time.perf_counter() - self.start_time
            if duration > 0:
                avg_pps = self.packets_sent / duration
                avg_mbps = (self.bytes_sent * 8) / (duration * 1e6)
            else:
                avg_pps = avg_mbps = 0
            
            return {
                'packets_sent': self.packets_sent,
                'bytes_sent': self.bytes_sent,
                'duration': duration,
                'avg_pps': avg_pps,
                'avg_mbps': avg_mbps,
                'current_pps': self.current_pps,
                'current_mbps': self.current_mbps
            }

# ──────────────── 发包函数 ──────────────── #
def traffic_generator(local_ip, dst_ip, rate_mbps, packet_size, duration, log_q, stats, stop_event):
    """
    高速发包函数 - 参考probe_shell.py的发包方式
    """
    controller = RateController(rate_mbps, packet_size)
    log_q.put(f"[TRAFFIC] 开始发包: {local_ip} → {dst_ip}")
    log_q.put(f"[TRAFFIC] 速率: {rate_mbps} Mbps, 包大小: {packet_size} bytes, 持续: {duration}s")
    log_q.put(f"[TRAFFIC] 目标PPS: {controller.target_pps:.2f}")
    
    # 创建UDP socket，参考probe_shell.py
    s = socket.socket(socket.AF_INET6, socket.SOCK_DGRAM)
    s.bind((local_ip, 0))
    
    stats.reset()
    start_time = time.perf_counter()
    seq = 0
    
    try:
        while not stop_event.is_set():
            current_time = time.perf_counter()
            if duration > 0 and (current_time - start_time) >= duration:
                break
                
            # 发送数据包 - 使用与probe_shell.py相同的方式
            try:
                # 生成载荷，确保达到指定的包大小
                seq_str = f"DATA:{seq:06d}"
                padding_size = packet_size - len(seq_str.encode())
                if padding_size > 0:
                    payload = seq_str.encode() + b"X" * padding_size
                else:
                    payload = seq_str.encode()
                
                # 使用socket.sendto发送，与probe_shell.py相同
                s.sendto(payload, (dst_ip, PORT))
                
                stats.update(len(payload))
                seq += 1
                
            except Exception as e:
                log_q.put(f"[ERROR] 发包失败: {e}")
                continue
            
            # 速率控制
            controller.wait()
            
    except KeyboardInterrupt:
        pass
    finally:
        s.close()
    
    final_stats = stats.get_stats()
    log_q.put(f"[TRAFFIC] 发包完成")
    log_q.put(f"[TRAFFIC] 总包数: {final_stats['packets_sent']}")
    log_q.put(f"[TRAFFIC] 总字节: {final_stats['bytes_sent']:,}")
    log_q.put(f"[TRAFFIC] 平均速率: {final_stats['avg_mbps']:.2f} Mbps ({final_stats['avg_pps']:.2f} PPS)")

def burst_generator(local_ip, dst_ip, packet_count, packet_size, log_q, stats, stop_event):
    """
    突发发包函数 - 参考probe_shell.py的发包方式
    """
    log_q.put(f"[BURST] 突发发包: {local_ip} → {dst_ip}")
    log_q.put(f"[BURST] 包数量: {packet_count}, 包大小: {packet_size} bytes")
    
    # 创建UDP socket，参考probe_shell.py
    s = socket.socket(socket.AF_INET6, socket.SOCK_DGRAM)
    s.bind((local_ip, 0))
    
    stats.reset()
    
    try:
        for seq in range(packet_count):
            if stop_event.is_set():
                break
                
            # 生成载荷，确保达到指定的包大小
            seq_str = f"BURST:{seq:06d}"
            padding_size = packet_size - len(seq_str.encode())
            if padding_size > 0:
                payload = seq_str.encode() + b"X" * padding_size
            else:
                payload = seq_str.encode()
            
            try:
                # 使用socket.sendto发送，与probe_shell.py相同
                s.sendto(payload, (dst_ip, PORT))
                stats.update(len(payload))
                
            except Exception as e:
                log_q.put(f"[ERROR] 突发发包失败: {e}")
                continue
                
    except KeyboardInterrupt:
        pass
    finally:
        s.close()
    
    final_stats = stats.get_stats()
    log_q.put(f"[BURST] 突发发包完成")
    log_q.put(f"[BURST] 总包数: {final_stats['packets_sent']}")
    log_q.put(f"[BURST] 实际速率: {final_stats['avg_mbps']:.2f} Mbps ({final_stats['avg_pps']:.2f} PPS)")

# ──────────────── 接收函数 ──────────────── #
def receiver(local_ip, log_q, recv_stats):
    """数据包接收器 - 统计接收性能"""
    s = socket.socket(socket.AF_INET6, socket.SOCK_DGRAM)
    s.bind((local_ip, PORT))
    s.settimeout(1.0)
    log_q.put(f"[RECV] 监听 {local_ip}:{PORT}")
    
    while True:
        try:
            data, addr = s.recvfrom(2048)
            peer = addr[0]
            try:
                txt = data.decode()
                recv_stats.update(len(data))
                
                if txt.startswith("DATA:") or txt.startswith("BURST:"):
                    # 静默接收，不打印每个包的信息以避免日志刷屏
                    pass
                else:
                    log_q.put(f"[RECV] {txt[:20]}... ← {peer}")
                    
            except UnicodeDecodeError:
                log_q.put(f"[RECV] 二进制数据 {len(data)} bytes ← {peer}")
                recv_stats.update(len(data))
                
        except socket.timeout:
            pass
        except Exception as e:
            log_q.put(f"[RECV] 接收错误: {e}")

# ────────────────────── T U I ────────────────────── #
def run_tui(term):
    local_ip = ENDPOINTS[term]
    
    log_q = queue.Queue()
    send_stats = TrafficStats()
    recv_stats = TrafficStats()
    stop_event = threading.Event()
    
    log_area = TextArea(scrollbar=True, wrap_lines=False, focusable=False)
    help_text = (
        "发包器命令:\n"
        "  traffic <目标> <速率Mbps> [包大小] [持续时间s]   按指定速率发包\n"
        "  burst <目标> <包数量> [包大小]                   突发发包(最高速)\n"
        "  stop                                           停止当前发包\n"
        "  stats                                          显示统计信息\n"
        "  clear                                          清空统计\n"
        "  quit / exit                                    退出\n"
        "例子:\n"
        "  traffic B 50 1024 30    # 向B发包50Mbps, 1024字节, 持续30秒\n"
        "  burst C 10000 512       # 向C突发10000个512字节的包\n"
    )
    
    # 命令解析
    def handle_cmd(line: str):
        line = line.strip()
        if not line:
            return
        parts = line.split()
        cmd, *args = parts
        
        if cmd == "traffic":
            if len(args) < 2:
                log_q.put("用法: traffic <目标> <速率Mbps> [包大小] [持续时间s]")
                return
            dst = args[0].upper()
            log_q.put(f"[DEBUG] 当前终端: {term}, 目标终端: {dst}")
            log_q.put(f"[DEBUG] 目标IP: {ENDPOINTS.get(dst, 'NOT_FOUND')}")
            if dst not in ENDPOINTS or dst == term:
                log_q.put("目标必须是其他终端 (A/B/C/D)")
                return
            
            try:
                rate_mbps = float(args[1])
                if rate_mbps <= 0 or rate_mbps > MAX_RATE_MBPS:
                    log_q.put(f"速率必须在 0-{MAX_RATE_MBPS} Mbps 之间")
                    return
                
                packet_size = int(args[2]) if len(args) > 2 else DEFAULT_PKT_SIZE
                if packet_size < 64 or packet_size > 9000:
                    log_q.put("包大小必须在 64-9000 字节之间")
                    return
                
                duration = float(args[3]) if len(args) > 3 else 0  # 0表示无限持续
                
                stop_event.set()  # 停止当前发包
                time.sleep(0.1)
                stop_event.clear()
                
                threading.Thread(target=traffic_generator,
                               args=(local_ip, ENDPOINTS[dst], rate_mbps, packet_size, 
                                   duration, log_q, send_stats, stop_event),
                               daemon=True).start()
                               
            except ValueError:
                log_q.put("参数格式错误")
                
        elif cmd == "burst":
            if len(args) < 2:
                log_q.put("用法: burst <目标> <包数量> [包大小]")
                return
            dst = args[0].upper()
            if dst not in ENDPOINTS or dst == term:
                log_q.put("目标必须是其他终端 (A/B/C/D)")
                return
            
            try:
                packet_count = int(args[1])
                if packet_count <= 0:
                    log_q.put("包数量必须大于0")
                    return
                
                packet_size = int(args[2]) if len(args) > 2 else DEFAULT_PKT_SIZE
                if packet_size < 64 or packet_size > 9000:
                    log_q.put("包大小必须在 64-9000 字节之间")
                    return
                
                stop_event.set()  # 停止当前发包
                time.sleep(0.1)
                stop_event.clear()
                
                threading.Thread(target=burst_generator,
                               args=(local_ip, ENDPOINTS[dst], packet_count, packet_size,
                                   log_q, send_stats, stop_event),
                               daemon=True).start()
                               
            except ValueError:
                log_q.put("参数格式错误")
                
        elif cmd == "stop":
            stop_event.set()
            log_q.put("[STOP] 正在停止发包...")
            
        elif cmd == "stats":
            send_s = send_stats.get_stats()
            recv_s = recv_stats.get_stats()
            log_q.put("=== 发送统计 ===")
            log_q.put(f"  包数: {send_s['packets_sent']:,}")
            log_q.put(f"  字节: {send_s['bytes_sent']:,}")
            log_q.put(f"  持续: {send_s['duration']:.2f}s")
            log_q.put(f"  平均: {send_s['avg_mbps']:.2f} Mbps ({send_s['avg_pps']:.2f} PPS)")
            log_q.put(f"  当前: {send_s['current_mbps']:.2f} Mbps ({send_s['current_pps']:.2f} PPS)")
            log_q.put("=== 接收统计 ===")
            log_q.put(f"  包数: {recv_s['packets_sent']:,}")
            log_q.put(f"  字节: {recv_s['bytes_sent']:,}")
            log_q.put(f"  平均: {recv_s['avg_mbps']:.2f} Mbps ({recv_s['avg_pps']:.2f} PPS)")
            
        elif cmd == "clear":
            send_stats.reset()
            recv_stats.reset()
            log_q.put("[CLEAR] 统计已清空")
            
        elif cmd in ("help", "?"):
            for line in help_text.splitlines():
                log_q.put(line)
                
        elif cmd in ("quit", "exit"):
            stop_event.set()
            app.exit()
            
        else:
            log_q.put("未知命令，输入 'help' 查看帮助")
    
    # 输入框
    input_area = TextArea(height=1, prompt=f"traffic-gen[{term}]> ",
                          multiline=False,
                          accept_handler=lambda buf: handle_cmd(buf.text))
    
    # 布局
    root = HSplit([
        Window(height=1, char="-"),
        log_area,
        Window(height=1, char="-"),
        input_area,
    ])
    app = Application(layout=Layout(root, focused_element=input_area),
                      full_screen=True, refresh_interval=0.5)
    
    # 启动接收线程
    threading.Thread(target=receiver, args=(local_ip, log_q, recv_stats), daemon=True).start()
    
    # 日志刷新协程
    async def refresh():
        while True:
            while not log_q.empty():
                log_area.buffer.insert_text(log_q.get_nowait()+"\n", overwrite=False)
                log_area.buffer.cursor_down()
                app.invalidate()
            await asyncio.sleep(0.1)
    
    app.pre_run_callables.append(
        lambda: asyncio.get_running_loop().create_task(refresh()))
    
    with patch_stdout():
        # 显示帮助信息
        for l in help_text.splitlines():
            log_q.put(l)
        app.run()

# ──────────────────────── 入口 ──────────────────────── #
def main():
    os.environ.setdefault("PTK_ALLOW_CPR", "0")
    term = ""
    
    # 自动检测终端
    try:
        local_ips = []
        
        # 尝试绑定每个终端IP来检测本地IP
        for ep_id, ep_ip in ENDPOINTS.items():
            try:
                s = socket.socket(socket.AF_INET6, socket.SOCK_DGRAM)
                s.bind((ep_ip, 0))
                local_ips.append(ep_ip)
                s.close()
            except Exception:
                pass
        
        # 找到匹配的终端
        for ep_id, ep_ip in ENDPOINTS.items():
            if ep_ip in local_ips:
                term = ep_id
                print(f"自动检测到终端 {term} ({ep_ip})")
                break
        
        if not term:
            print("自动检测失败，未找到匹配的IP")
            print(f"本地IPs: {local_ips}")
            print(f"寻找: {list(ENDPOINTS.values())}")
    except Exception as e:
        print(f"自动检测错误: {e}")
    
    while term not in ENDPOINTS:
        term = input("选择终端 (A/B/C/D): ").strip().upper()
    
    print(f"启动发包器，终端: {term} ({ENDPOINTS[term]})")
    run_tui(term)

if __name__ == "__main__":
    main()
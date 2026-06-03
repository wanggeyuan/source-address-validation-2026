#!/usr/bin/env python3
# probe_shell.py  ——  IPv6 收发包交互 TUI + 源地址欺骗 (prompt_toolkit ≥3.0)

import socket, threading, time, asyncio, queue, os
from prompt_toolkit import Application
from prompt_toolkit.layout import Layout, HSplit, Window
from prompt_toolkit.widgets import TextArea
from prompt_toolkit.patch_stdout import patch_stdout
from scapy.all import IPv6, UDP, Raw, send, Ether, sendp  # 用于伪造报文

# ───────────────────── 配 置 ───────────────────── #
ENDPOINTS = {
    "A": "fd00:5::2",
    "B": "fd00:6::2",
    "C": "fd00:10::2",
    "D": "fd00:12::2",
}
PORT          = 5005       # 固定 UDP 端口
DEFAULT_CNT   = 10         # probe / cheat 默认包数
ACK_TIMEOUT   = 1.0        # probe 等 ACK 超时 (秒)

# ──────────────── 发 / 收 基础逻辑 ──────────────── #
def receiver(local_ip, log_q, stat):
    s = socket.socket(socket.AF_INET6, socket.SOCK_DGRAM)
    s.bind((local_ip, PORT))
    s.settimeout(1.0)
    log_q.put(f"[RECV] listening {local_ip}%{PORT}")
    while True:
        try:
            data, addr = s.recvfrom(1024)
            peer, txt = addr[0], data.decode()
            if txt.startswith("REQ:"):
                seq = int(txt[4:])
                stat.setdefault(peer, set()).add(seq)
                s.sendto(f"ACK:{seq}".encode(), addr)
                log_q.put(f"[RECV] REQ {seq:02d} ← {peer}")
            elif txt.startswith("CHEAT:"):
                seq = txt[6:]
                log_q.put(f"[RECV] CHEAT {seq:02s} ← {peer}")
        except socket.timeout:
            pass

def probe(local_ip, dst_ip, cnt, log_q):
    s = socket.socket(socket.AF_INET6, socket.SOCK_DGRAM)
    s.bind((local_ip, 0))
    s.settimeout(ACK_TIMEOUT)

    acked = 0
    log_q.put(f"[PROBE] {local_ip} → {dst_ip}  ({cnt} pkts)")
    for seq in range(cnt):
        payload = f"REQ:{seq}".encode()
        t0 = time.perf_counter()
        s.sendto(payload, (dst_ip, PORT))
        try:
            data, _ = s.recvfrom(1024)
            if data.decode() == f"ACK:{seq}":
                rtt = (time.perf_counter() - t0) * 1e3
                acked += 1
                log_q.put(f"  • seq {seq:02d}  ACK  {rtt:.1f} ms")
        except socket.timeout:
            log_q.put(f"  • seq {seq:02d}  *** timeout")
        time.sleep(0.05)

    loss = (cnt - acked) / cnt * 100
    log_q.put(f"[PROBE] done  acked={acked}/{cnt}  loss={loss:.1f}%")

def cheat(dst_ip, spoof_ip, cnt, log_q, iface=None):
    """
    伪造源地址发送 CHEAT:<seq> 报文
    """
    log_q.put(f"[CHEAT] {spoof_ip} ⇒ {dst_ip}  ({cnt} pkts)")
    for seq in range(cnt):
        data = f"CHEAT:{seq}".encode()

        if iface:
            # With interface, use layer 2 (Ethernet + IP)
            pkt = (Ether(dst="ff:ff:ff:ff:ff:ff") /
                   IPv6(dst=dst_ip, src=spoof_ip) /
                   UDP(dport=PORT, sport=40000) /
                   Raw(load=data))
            sendp(pkt, iface=iface, verbose=False)
        else:
            # Without interface, use only layer 3 (IP)
            pkt = (IPv6(dst=dst_ip, src=spoof_ip) /
                   UDP(dport=PORT, sport=40000) /
                   Raw(load=data))
            send(pkt, verbose=False)

        log_q.put(f"  • seq {seq:02d}  sent")
        time.sleep(0.05)

    log_q.put(f"[CHEAT] done  sent={cnt}")

def cheat_via_kernel(dst_ip, spoof_ip, cnt, log_q):
    # s 带 IPPROTO_RAW，就让内核来做路由/GRE/下一跳
    s = socket.socket(socket.AF_INET6, socket.SOCK_RAW, socket.IPPROTO_RAW)
    for seq in range(cnt):
        data = f"CHEAT:{seq}".encode()
        pkt = IPv6(dst=dst_ip, src=spoof_ip) / UDP(dport=PORT, sport=40000) / Raw(load=data)
        raw = bytes(pkt)
        s.sendto(raw, (dst_ip, 0, 0, 0))
        log_q.put(f"  • seq {seq:02d}  sent")
        time.sleep(0.05)
    log_q.put(f"[CHEAT] done  sent={cnt}")

# ────────────────────── T U I ────────────────────── #
def run_tui(term):
    local_ip = ENDPOINTS[term]

    log_q, stat = queue.Queue(), {}
    log_area = TextArea(scrollbar=True, wrap_lines=False, focusable=False)
    help_text = (
        "命令:\n"
        "  probe <目标> [次数]            主动探测并统计 ACK\n"
        "  cheat <目标> <伪源> [次数]     伪造源地址发送 (不等 ACK)\n"
        "  stats                         查看接收统计\n"
        "  clear                         清空统计\n"
        "  quit / exit                   退出\n"
    )

    # —— 命令解析 ——
    def handle_cmd(line: str):
        line = line.strip()
        if not line:
            return
        parts = line.split()
        cmd, *args = parts
        if cmd == "probe":
            if len(args) == 0:
                log_q.put("usage: probe <A|B|C|D> [count]"); return
            dst = args[0].upper()
            if dst not in ENDPOINTS or dst == term:
                log_q.put("target must be another endpoint"); return
            cnt = int(args[1]) if len(args) > 1 else DEFAULT_CNT
            threading.Thread(target=probe,
                             args=(local_ip, ENDPOINTS[dst], cnt, log_q),
                             daemon=True).start()
        elif cmd == "cheat":
            if len(args) < 2:
                log_q.put("usage: cheat <DST> <SRC> [count]"); return
            dst, spoof = args[0].upper(), args[1].upper()
            if dst not in ENDPOINTS or spoof not in ENDPOINTS:
                log_q.put("DST/SRC must be A/B/C/D"); return
            cnt = int(args[2]) if len(args) > 2 else DEFAULT_CNT
            threading.Thread(target=cheat_via_kernel,
                             args=(ENDPOINTS[dst], ENDPOINTS[spoof], cnt, log_q),
                             daemon=True).start()
        elif cmd == "stats":
            if not stat:
                log_q.put("[STAT] no packets yet"); return
            for peer, seqs in stat.items():
                exp = max(seqs) + 1
                loss = (exp - len(seqs)) / exp * 100
                log_q.put(f"[STAT] ↓ {peer}  {len(seqs)}/{exp}  loss={loss:.1f}%")
        elif cmd == "clear":
            stat.clear(); log_q.put("[STAT] cleared")
        elif cmd in ("help", "?"):
            for line in help_text.splitlines(): log_q.put(line)
        elif cmd in ("quit", "exit"):
            app.exit()
        else:
            log_q.put("unknown cmd, type 'help'")

    # —— 输入框 ——  
    input_area = TextArea(height=1, prompt="probe-shell> ",
                          multiline=False,
                          accept_handler=lambda buf: handle_cmd(buf.text))

    # —— 布局 ——  
    root = HSplit([
        Window(height=1, char="-"),
        log_area,
        Window(height=1, char="-"),
        input_area,
    ])
    app = Application(layout=Layout(root, focused_element=input_area),
                      full_screen=True, refresh_interval=0.5)

    # —— 后台收包线程 ——  
    threading.Thread(target=receiver, args=(local_ip, log_q, stat), daemon=True).start()

    # —— 日志刷新协程 ——  
    async def refresh():
        while True:
            while not log_q.empty():
                log_area.buffer.insert_text(log_q.get_nowait()+"\n", overwrite=False)
                log_area.buffer.cursor_down(); app.invalidate()
            await asyncio.sleep(0.1)
    app.pre_run_callables.append(
        lambda: asyncio.get_running_loop().create_task(refresh()))

    with patch_stdout():
        # 首次打印帮助
        for l in help_text.splitlines(): log_q.put(l)
        app.run()

# ────────────────────────── 入口 ───────────────────────── #
def main():
    os.environ.setdefault("PTK_ALLOW_CPR", "0")   # 关闭 CPR 警告
    term = ""

    # Try to auto-detect endpoint based on local IPv6 addresses
    try:
        local_ips = []
        
        # Method 1: Get addresses from hostname
        try:
            for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET6):
                addr = info[4][0].split('%')[0]  # Remove scope ID
                if addr not in local_ips:
                    local_ips.append(addr)
        except Exception:
            pass
        
        # Method 2: Try to bind to each endpoint IP
        for ep_id, ep_ip in ENDPOINTS.items():
            try:
                s = socket.socket(socket.AF_INET6, socket.SOCK_DGRAM)
                s.bind((ep_ip, 0))  # If we can bind, this IP is local
                local_ips.append(ep_ip)
                s.close()
            except Exception:
                pass  # This is not a local IP
        
        # Find matching endpoint
        for ep_id, ep_ip in ENDPOINTS.items():
            if ep_ip in local_ips:
                term = ep_id
                print(f"Auto-detected endpoint {term} ({ep_ip})")
                break
        
        if not term:
            print("Auto-detection failed. No matching IP found.")
            print(f"Local IPs: {local_ips}")
            print(f"Looking for one of: {list(ENDPOINTS.values())}")
    except Exception as e:
        print(f"Auto-detection error: {e}")
    while term not in ENDPOINTS:
        term = input("choose endpoint (A/B/C/D): ").strip().upper()
    run_tui(term)

if __name__ == "__main__":
    main()
#!/bin/bash
set -euo pipefail

PYTHON_BIN="/Users/wanggeyuan/anaconda3/bin/python"

if [ ! -x "$PYTHON_BIN" ]; then
    echo "错误: 未找到 Python: $PYTHON_BIN"
    exit 1
fi

"$PYTHON_BIN" - "$@" <<'PY'
import sys
import time

try:
    import paramiko
except ImportError:
    print("错误: 当前 Python 没有安装 paramiko。")
    print("请先执行: /Users/wanggeyuan/anaconda3/bin/python -m pip install paramiko")
    sys.exit(1)

PASSWORD = "password"
ROUTERS = {
    "S1": "192.168.0.101",
    "S2": "192.168.0.102",
    "S3": "192.168.0.103",
    "S4": "192.168.0.104",
    "S5": "192.168.0.105",
}


def run(client, command, timeout=10):
    stdin, stdout, stderr = client.exec_command(command, timeout=timeout)
    out = stdout.read().decode(errors="replace").strip()
    err = stderr.read().decode(errors="replace").strip()
    code = stdout.channel.recv_exit_status()
    return code, out, err


targets = [arg.upper() for arg in sys.argv[1:]]
if targets:
    invalid = [target for target in targets if target not in ROUTERS]
    if invalid:
        print("错误: 不支持的路由器参数: " + ", ".join(invalid))
        print("可用参数: S1 S2 S3 S4 S5")
        sys.exit(1)
else:
    targets = list(ROUTERS.keys())

failed = []

for name in targets:
    host = ROUTERS[name]
    print("=" * 38)
    print(f"正在连接 {name} {host} ...")

    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

    try:
        client.connect(
            hostname=host,
            username="root",
            password=PASSWORD,
            timeout=8,
            banner_timeout=8,
            auth_timeout=8,
            look_for_keys=False,
            allow_agent=False,
        )

        find_command = (
            "ps | grep '[m]anage.py runserver 0.0.0.0:8001' "
            "|| netstat -lntp 2>/dev/null | grep ':8001' "
            "|| ss -lntp 2>/dev/null | grep ':8001' "
            "|| true"
        )
        _, before, before_err = run(client, find_command)
        if before:
            print("发现数据平面进程:")
            print(before)
        else:
            print("未发现 8001 数据平面进程")

        stop_command = """
ps | grep '[m]anage.py runserver 0.0.0.0:8001' | awk '{print $1}' | xargs -r kill 2>/dev/null || true
sleep 1
ps | grep '[m]anage.py runserver 0.0.0.0:8001' | awk '{print $1}' | xargs -r kill -9 2>/dev/null || true
"""
        code, _, stop_err = run(client, stop_command)
        if code != 0:
            failed.append(f"{name} 关闭命令失败，退出码 {code}")
            if stop_err:
                print(stop_err)
            continue

        time.sleep(1)
        _, after, after_err = run(client, find_command)
        if after:
            print("警告: 关闭后仍检测到 8001 相关进程或监听:")
            print(after)
            failed.append(f"{name} 8001 未释放")
        else:
            print(f"{name} 数据平面已关闭，8001 已释放")

    except Exception as exc:
        failed.append(f"{name} 连接或关闭失败: {type(exc).__name__}: {exc}")
    finally:
        client.close()

    print(f"{name} 操作完成")

print("=" * 38)
if failed:
    print("部分路由器关闭失败:")
    for item in failed:
        print(f"- {item}")
    sys.exit(1)

print("目标路由器数据平面已关闭")
PY

#!/bin/bash
set -euo pipefail

PYTHON_BIN="/Users/wanggeyuan/anaconda3/bin/python"

if [ ! -x "$PYTHON_BIN" ]; then
    echo "错误: 未找到 Python: $PYTHON_BIN"
    exit 1
fi

"$PYTHON_BIN" - <<'PY'
import sys
import time

try:
    import paramiko
except ImportError:
    print("错误: 当前 Python 没有安装 paramiko。")
    print("请先执行: /Users/wanggeyuan/anaconda3/bin/python -m pip install paramiko")
    sys.exit(1)

PASSWORD = "password"
ROUTERS = [
    ("S1", "192.168.0.101", "./run_s1.sh"),
    ("S2", "192.168.0.102", "./run_s2.sh"),
    ("S3", "192.168.0.103", "./run_s3.sh"),
    ("S4", "192.168.0.104", "./run_s4.sh"),
    ("S5", "192.168.0.105", "./run_s5.sh"),
]


def run(client, command, timeout=10):
    stdin, stdout, stderr = client.exec_command(command, timeout=timeout)
    out = stdout.read().decode(errors="replace").strip()
    err = stderr.read().decode(errors="replace").strip()
    code = stdout.channel.recv_exit_status()
    return code, out, err


failed = []

for name, host, script in ROUTERS:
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

        command = f"""
cd /root || exit 1
if [ ! -f {script} ]; then
    echo "错误: 未找到脚本 {script}"
    exit 2
fi
ps | grep '[m]anage.py runserver 0.0.0.0:8001' | awk '{{print $1}}' | xargs -r kill 2>/dev/null || true
chmod +x {script}
{script} > {script}.log 2>&1 < /dev/null &
echo "脚本 {script} 已在后台启动，日志文件: {script}.log"
"""

        code, out, err = run(client, command)
        if out:
            print(out)
        if err:
            print(err)
        if code != 0:
            failed.append(f"{name} 启动命令失败，退出码 {code}")
            continue

        time.sleep(2)
        check_command = (
            "netstat -lntp 2>/dev/null | grep ':8001' "
            "|| ss -lntp 2>/dev/null | grep ':8001' "
            f"|| tail -30 /root/{script[2:]}.log"
        )
        _, check_out, check_err = run(client, check_command)

        if ":8001" in check_out:
            print(f"{name} 数据平面已启动: {check_out}")
        else:
            print(check_out)
            if check_err:
                print(check_err)
            failed.append(f"{name} 未检测到 8001 监听")

    except Exception as exc:
        failed.append(f"{name} 连接或启动失败: {type(exc).__name__}: {exc}")
    finally:
        client.close()

    print(f"{name} 操作完成")

print("=" * 38)
if failed:
    print("部分路由器启动失败:")
    for item in failed:
        print(f"- {item}")
    sys.exit(1)

print("所有路由器数据平面已启动")
PY

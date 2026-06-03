#!/bin/bash
set -eo pipefail

PROJECT_ROOT="/Volumes/wanggeyuan-T7/macbook/源地址验证"
CONTROLLER_DIR="$PROJECT_ROOT/项目代码/packetVerify"
DATA_PLANE_DIR="$PROJECT_ROOT/项目代码/dataPlane"
PYTHON_BIN="/Users/wanggeyuan/anaconda3/bin/python"
LOCAL_DATA_PLANE_PORT="8001"
LOCAL_DATA_PLANE_DEVICE="S0"
LOCAL_DATA_PLANE_LOG="$PROJECT_ROOT/启动脚本/run_local_s0.log"

export DATA_PLANE_HOSTS="http://192.168.0.101:8001,http://192.168.0.102:8001,http://192.168.0.103:8001,http://192.168.0.104:8001,http://192.168.0.105:8001"
# 控制器访问实验管理网时不要走本机代理，否则可能被 127.0.0.1:7897 代理拦截或超时。
export NO_PROXY="127.0.0.1,localhost,192.168.0.0/16,192.168.0.101,192.168.0.102,192.168.0.103,192.168.0.104,192.168.0.105"
export no_proxy="$NO_PROXY"

if [ ! -x "$PYTHON_BIN" ]; then
    echo "错误: 未找到 Python: $PYTHON_BIN"
    exit 1
fi

if [ ! -f "$CONTROLLER_DIR/manage.py" ]; then
    echo "错误: 未找到控制器 manage.py: $CONTROLLER_DIR/manage.py"
    exit 1
fi

if [ ! -f "$DATA_PLANE_DIR/manage.py" ]; then
    echo "错误: 未找到本地数据平面 manage.py: $DATA_PLANE_DIR/manage.py"
    exit 1
fi

LOCAL_S0_PID=""

cleanup() {
    if [ -n "$LOCAL_S0_PID" ] && kill -0 "$LOCAL_S0_PID" >/dev/null 2>&1; then
        echo
        echo "正在停止本地数据平面 $LOCAL_DATA_PLANE_DEVICE，PID=$LOCAL_S0_PID ..."
        kill "$LOCAL_S0_PID" >/dev/null 2>&1 || true
    fi
}

trap cleanup EXIT INT TERM

if lsof -nP -iTCP:"$LOCAL_DATA_PLANE_PORT" -sTCP:LISTEN >/dev/null 2>&1; then
    echo "本地 $LOCAL_DATA_PLANE_PORT 端口已有进程在监听，跳过启动 $LOCAL_DATA_PLANE_DEVICE。"
else
    echo "正在启动本地数据平面 $LOCAL_DATA_PLANE_DEVICE ..."
    (
        cd "$DATA_PLANE_DIR"
        exec "$PYTHON_BIN" manage.py runserver 0.0.0.0:"$LOCAL_DATA_PLANE_PORT" "$LOCAL_DATA_PLANE_DEVICE"
    ) > "$LOCAL_DATA_PLANE_LOG" 2>&1 &
    LOCAL_S0_PID="$!"
    sleep 2

    if ! kill -0 "$LOCAL_S0_PID" >/dev/null 2>&1; then
        echo "错误: 本地数据平面 $LOCAL_DATA_PLANE_DEVICE 启动失败，日志如下："
        tail -50 "$LOCAL_DATA_PLANE_LOG" || true
        exit 1
    fi

    echo "本地数据平面 $LOCAL_DATA_PLANE_DEVICE 已启动，PID=$LOCAL_S0_PID，日志: $LOCAL_DATA_PLANE_LOG"
fi

cd "$CONTROLLER_DIR"

echo "正在启动源地址验证控制器..."
echo "控制器目录: $CONTROLLER_DIR"
echo "本地数据平面: http://127.0.0.1:$LOCAL_DATA_PLANE_PORT ($LOCAL_DATA_PLANE_DEVICE)"
echo "数据平面地址: $DATA_PLANE_HOSTS"
echo "浏览器访问: http://127.0.0.1:8000/admin_index"
echo

"$PYTHON_BIN" manage.py runserver 0.0.0.0:8000

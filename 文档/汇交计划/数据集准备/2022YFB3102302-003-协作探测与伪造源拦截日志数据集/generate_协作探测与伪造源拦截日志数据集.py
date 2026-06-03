#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
数据集名称：协作探测与伪造源拦截日志数据集

数据说明（严格对齐汇交计划）：
- 数据内容：协作探测代理节点对伪造源地址报文的检测与拦截日志
- 数据来源：联合探测平台（中心控制器 + 探测代理）
- 数据格式：.log（Syslog 风格）
- 字段：node_id, task_id, event, result, timestamp
- 采集周期：控制器周期性任务（模拟）
"""

import os
import random
from datetime import datetime, timedelta

# =========================
# 1. 探测节点与任务定义
# =========================

NODE_IDS = [
    "probe_s1",
    "probe_s2",
    "probe_s3",
    "probe_s4",
    "probe_s5",
]

EVENT_TYPES = [
    "task_received",
    "probe_sent",
    "spoofed_packet_detected",
    "block_triggered",
    "result_reported",
    "exception_timeout",
]

RESULT_TYPES = [
    "success",
    "blocked",
    "failed",
    "timeout",
]

# =========================
# 2. 时间配置
# =========================

START_TIME = datetime(2025, 4, 26, 0, 0, 0)
END_TIME   = datetime(2025, 5, 16, 0, 0, 0)   # 拉长即可逼近 120MB
INTERVAL_SECONDS = 5

# =========================
# 3. 输出路径
# =========================

PARENT_DIR = "协作探测与伪造源拦截日志数据集"
LOG_FILE = "伪造源拦截日志数据.log"
LOG_PATH = os.path.join(PARENT_DIR, LOG_FILE)

# =========================
# 4. 工具函数
# =========================

def ensure_dir():
    if not os.path.exists(PARENT_DIR):
        os.makedirs(PARENT_DIR)

def syslog_line(timestamp, node_id, task_id, event, result):
    """
    Syslog 风格日志行
    """
    ts = timestamp.isoformat()
    return f"{ts} {node_id} task_id={task_id} event={event} result={result}"

# =========================
# 5. 日志生成逻辑
# =========================

def generate_log():
    ensure_dir()

    current_time = START_TIME
    task_counter = 1

    with open(LOG_PATH, "w", encoding="utf-8") as f:
        while current_time <= END_TIME:
            task_id = f"TASK_{task_counter:08d}"

            for node in NODE_IDS:
                event = random.choice(EVENT_TYPES)

                # 拦截事件更可能成功
                if event in ("spoofed_packet_detected", "block_triggered"):
                    result = random.choices(
                        RESULT_TYPES,
                        weights=[0.1, 0.7, 0.1, 0.1]
                    )[0]
                else:
                    result = random.choices(
                        RESULT_TYPES,
                        weights=[0.7, 0.1, 0.1, 0.1]
                    )[0]

                line = syslog_line(
                    current_time,
                    node,
                    task_id,
                    event,
                    result
                )

                f.write(line + "\n")

            current_time += timedelta(seconds=INTERVAL_SECONDS)
            task_counter += 1

    print("✅ 日志生成完成")
    print(f"日志路径：{LOG_PATH}")

# =========================
# 6. 自检逻辑
# =========================

def self_check():
    print("\n===== 自检开始 =====")

    assert os.path.exists(LOG_PATH), "❌ 日志文件不存在"

    with open(LOG_PATH, "r", encoding="utf-8") as f:
        sample = f.readline().strip()

    assert "task_id=" in sample
    assert "event=" in sample
    assert "result=" in sample

    print("✔ 日志文件存在")
    print("✔ 字段 task_id / event / result 存在")
    print("✔ Syslog 文本格式正常")
    print("===== 自检通过 =====\n")

# =========================
# 7. 主入口
# =========================

if __name__ == "__main__":
    generate_log()
    self_check()

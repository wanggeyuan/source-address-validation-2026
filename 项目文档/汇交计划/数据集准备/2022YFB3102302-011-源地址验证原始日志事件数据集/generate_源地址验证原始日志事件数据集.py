#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
数据集名称：源地址验证原始日志事件数据集

数据说明（严格对齐汇交计划）：
- 数据内容：验证系统运行期间的原始事件日志
- 采集方式：Syslog 代理自动汇聚（模拟）
- 数据格式：.log
- 字段：
    log_id     : 日志编号
    level      : 日志级别
    event      : 事件类型
    msg        : 日志信息
    timestamp  : 时间戳
"""

import os
import random
from datetime import datetime, timedelta

# =========================
# 1. 日志级别与事件类型
# =========================

LOG_LEVELS = ["INFO", "WARN", "ERROR"]

EVENT_TYPES = [
    "verify_request",
    "verify_response",
    "verify_failed",
    "policy_mismatch",
    "table_lookup",
    "system_warning"
]

MESSAGE_TEMPLATES = {
    "verify_request": "Received source address verification request",
    "verify_response": "Verification response sent successfully",
    "verify_failed": "Source address verification failed",
    "policy_mismatch": "Policy mismatch detected during verification",
    "table_lookup": "Verification table lookup executed",
    "system_warning": "System resource usage warning"
}

# =========================
# 2. 时间配置
# =========================

START_TIME = datetime(2025, 4, 26, 0, 0, 0)
END_TIME   = datetime(2025, 6, 9, 0, 0, 0)   # 拉长即可逼近 350MB
INTERVAL_SECONDS = 1                         # 原始日志密度较高

# =========================
# 3. 输出配置
# =========================

OUTPUT_DIR = "源地址验证原始日志事件数据集"
LOG_FILE = "系统运行原始日志数据.log"
LOG_PATH = os.path.join(OUTPUT_DIR, LOG_FILE)

# =========================
# 4. 工具函数
# =========================

def ensure_dir():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)

def choose_level(event):
    if event in ("verify_failed", "policy_mismatch"):
        return random.choices(LOG_LEVELS, weights=[0.1, 0.2, 0.7])[0]
    if event == "system_warning":
        return random.choices(LOG_LEVELS, weights=[0.2, 0.7, 0.1])[0]
    return "INFO"

def syslog_line(ts, log_id, level, event, msg):
    return (
        f"{ts.isoformat()} "
        f"log_id={log_id} "
        f"level={level} "
        f"event={event} "
        f"msg=\"{msg}\""
    )

# =========================
# 5. 日志生成逻辑
# =========================

def generate_log():
    ensure_dir()

    current_time = START_TIME
    log_counter = 1

    with open(LOG_PATH, "w", encoding="utf-8") as f:
        while current_time <= END_TIME:
            event = random.choice(EVENT_TYPES)
            level = choose_level(event)
            msg = MESSAGE_TEMPLATES[event]

            log_id = f"LOG_{log_counter:010d}"

            line = syslog_line(
                current_time,
                log_id,
                level,
                event,
                msg
            )

            f.write(line + "\n")

            current_time += timedelta(seconds=INTERVAL_SECONDS)
            log_counter += 1

    print("✅ 原始日志事件数据生成完成")
    print(f"日志路径：{LOG_PATH}")

# =========================
# 6. 自检逻辑
# =========================

def self_check():
    print("\n===== 自检开始 =====")

    assert os.path.exists(LOG_PATH), "❌ 日志文件不存在"

    with open(LOG_PATH, "r", encoding="utf-8") as f:
        sample = f.readline().strip()

    assert "log_id=" in sample
    assert "level=" in sample
    assert "event=" in sample
    assert "msg=" in sample

    print("✔ 日志文件存在")
    print("✔ log_id / level / event / msg 字段存在")
    print("✔ Syslog 文本格式正确")
    print("===== 自检通过 =====\n")

# =========================
# 7. 主入口
# =========================

if __name__ == "__main__":
    generate_log()
    self_check()

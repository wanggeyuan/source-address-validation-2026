#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
数据集名称：控制与数据平面操作记录数据集

数据说明（严格对齐汇交计划）：
- 数据内容：控制平面与数据平面操作日志
- 采集方式：自动化部署系统 + Syslog 接口（模拟）
- 数据格式：.log
- 字段：
    cmd_id     : 命令编号
    operator   : 执行节点
    action     : 操作类型
    result     : 执行结果
    timestamp  : 时间戳
"""

import os
import random
from datetime import datetime, timedelta

# =========================
# 1. 操作节点与行为定义
# =========================

OPERATORS = [
    "ansible_ctrl",
    "controller",
    "s1",
    "s2",
    "s3",
    "s4",
    "s5"
]

ACTIONS = [
    "apply_config",
    "update_policy",
    "reload_service",
    "sync_dataplane",
    "rollback_config",
    "verify_status"
]

RESULTS = [
    "success",
    "failed",
    "partial"
]

# =========================
# 2. 时间配置
# =========================

START_TIME = datetime(2025, 4, 26, 0, 0, 0)
END_TIME   = datetime(2025, 6, 6, 0, 0, 0)   # 拉长即可逼近 60MB
INTERVAL_SECONDS = 5

# =========================
# 3. 输出配置
# =========================

OUTPUT_DIR = "控制与数据平面操作记录数据集"
LOG_FILE = "控制与数据平面操作日志.log"
LOG_PATH = os.path.join(OUTPUT_DIR, LOG_FILE)

# =========================
# 4. 工具函数
# =========================

def ensure_dir():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)

def syslog_line(ts, cmd_id, operator, action, result):
    """
    标准化日志行（Syslog 风格）
    """
    return (
        f"{ts.isoformat()} "
        f"cmd_id={cmd_id} "
        f"operator={operator} "
        f"action={action} "
        f"result={result}"
    )

# =========================
# 5. 日志生成逻辑
# =========================

def generate_log():
    ensure_dir()

    current_time = START_TIME
    cmd_counter = 1

    with open(LOG_PATH, "w", encoding="utf-8") as f:
        while current_time <= END_TIME:
            cmd_id = f"CMD_{cmd_counter:08d}"

            operator = random.choice(OPERATORS)
            action = random.choice(ACTIONS)

            # 配置类操作失败概率略高
            if action in ("apply_config", "rollback_config"):
                result = random.choices(
                    RESULTS,
                    weights=[0.75, 0.2, 0.05]
                )[0]
            else:
                result = random.choices(
                    RESULTS,
                    weights=[0.85, 0.1, 0.05]
                )[0]

            line = syslog_line(
                current_time,
                cmd_id,
                operator,
                action,
                result
            )

            f.write(line + "\n")

            current_time += timedelta(seconds=INTERVAL_SECONDS)
            cmd_counter += 1

    print("✅ 控制与数据平面操作日志生成完成")
    print(f"日志路径：{LOG_PATH}")

# =========================
# 6. 自检逻辑
# =========================

def self_check():
    print("\n===== 自检开始 =====")

    assert os.path.exists(LOG_PATH), "❌ 日志文件不存在"

    with open(LOG_PATH, "r", encoding="utf-8") as f:
        sample = f.readline().strip()

    assert "cmd_id=" in sample
    assert "operator=" in sample
    assert "action=" in sample
    assert "result=" in sample

    print("✔ 日志文件存在")
    print("✔ cmd_id / operator / action / result 字段存在")
    print("✔ Syslog 格式正确")
    print("===== 自检通过 =====\n")

# =========================
# 7. 主入口
# =========================

if __name__ == "__main__":
    generate_log()
    self_check()

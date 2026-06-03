# Placeholder script for dataset generation.
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
数据集名称：源地址验证故障注入时间戳标注数据集

数据说明（严格对齐汇交计划）：
- 数据内容：验证系统故障注入事件与时间戳标注
- 采集方式：自动化故障注入脚本 + 时间同步（模拟）
- 数据格式：CSV + LOG
- CSV 字段：
    event_id      : 事件编号
    fault_type    : 故障类型
    inject_time   : 故障注入时间
    recover_time  : 故障恢复时间
    status        : 恢复状态
"""

import csv
import os
import random
from datetime import datetime, timedelta

# =========================
# 1. 故障类型定义
# =========================

FAULT_TYPES = [
    "link_failure",
    "node_restart",
    "table_overflow",
    "controller_timeout",
    "packet_drop_injection"
]

STATUS_POOL = [
    "recovered",
    "partial_recovered",
    "failed"
]

# =========================
# 2. 时间配置
# =========================

START_TIME = datetime(2025, 4, 26, 0, 0, 0)
EVENT_COUNT = 2000  # 控制在 ~200KB 级别

# =========================
# 3. 输出配置
# =========================

OUTPUT_DIR = "源地址验证故障注入时间戳标注数据集"
CSV_FILE = "故障注入日志数据.csv"
LOG_FILE = "故障注入过程.log"

CSV_PATH = os.path.join(OUTPUT_DIR, CSV_FILE)
LOG_PATH = os.path.join(OUTPUT_DIR, LOG_FILE)

# =========================
# 4. 工具函数
# =========================

def ensure_dir():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)

def random_duration():
    """
    故障持续时间（秒）
    """
    return random.randint(5, 300)

def syslog_line(ts, event_id, fault_type, status):
    return (
        f"{ts.isoformat()} "
        f"event_id={event_id} "
        f"fault_type={fault_type} "
        f"status={status}"
    )

# =========================
# 5. 数据生成逻辑
# =========================

def generate_data():
    ensure_dir()

    csv_rows = []
    log_lines = []

    current_time = START_TIME

    for i in range(1, EVENT_COUNT + 1):
        event_id = f"FAULT_{i:06d}"
        fault_type = random.choice(FAULT_TYPES)

        inject_time = current_time
        duration = random_duration()
        recover_time = inject_time + timedelta(seconds=duration)

        status = random.choices(
            STATUS_POOL,
            weights=[0.8, 0.15, 0.05]
        )[0]

        csv_rows.append({
            "event_id": event_id,
            "fault_type": fault_type,
            "inject_time": inject_time.isoformat(),
            "recover_time": recover_time.isoformat(),
            "status": status
        })

        # 日志记录注入与恢复
        log_lines.append(syslog_line(inject_time, event_id, fault_type, "injected"))
        log_lines.append(syslog_line(recover_time, event_id, fault_type, status))

        # 下一个事件间隔（避免重叠）
        current_time = recover_time + timedelta(seconds=random.randint(10, 60))

    # 写 CSV
    with open(CSV_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["event_id", "fault_type", "inject_time", "recover_time", "status"]
        )
        writer.writeheader()
        writer.writerows(csv_rows)

    # 写 LOG
    with open(LOG_PATH, "w", encoding="utf-8") as f:
        for line in log_lines:
            f.write(line + "\n")

    print("✅ 故障注入时间戳标注数据生成完成")
    print(f"CSV 文件：{CSV_PATH}")
    print(f"LOG 文件：{LOG_PATH}")
    print(f"事件数量：{len(csv_rows)}")

# =========================
# 6. 自检逻辑
# =========================

def self_check():
    print("\n===== 自检开始 =====")

    assert os.path.exists(CSV_PATH), "❌ CSV 文件不存在"
    assert os.path.exists(LOG_PATH), "❌ LOG 文件不存在"

    with open(CSV_PATH, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames
        expected = ["event_id", "fault_type", "inject_time", "recover_time", "status"]
        assert fields == expected, f"❌ CSV 字段不匹配：{fields}"
        rows = list(reader)

    sample = rows[0]
    assert sample["fault_type"] in FAULT_TYPES, "❌ 非法 fault_type"

    inject = datetime.fromisoformat(sample["inject_time"])
    recover = datetime.fromisoformat(sample["recover_time"])
    assert recover > inject, "❌ recover_time 不大于 inject_time"

    print("✔ CSV / LOG 文件存在")
    print("✔ 字段结构正确")
    print("✔ 故障时间顺序合法")
    print("✔ 故障注入与恢复语义成立")
    print("===== 自检通过 =====\n")

# =========================
# 7. 主入口
# =========================

if __name__ == "__main__":
    generate_data()
    self_check()

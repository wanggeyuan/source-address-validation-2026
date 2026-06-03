# Placeholder script for dataset generation.
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
数据集名称：数据平面路由器端口运行监测数据集

数据说明（严格对齐汇交计划）：
- 数据内容：数据平面路由器端口流量与运行状态监测
- 采集方式：SNMP 轮询 + NetFlow 流量采样（模拟）
- 采样周期：10 秒
- 数据格式：CSV + JSON
- 字段：
    interface, in_rate, out_rate, drop_rate, timestamp
"""

import csv
import json
import os
import random
from datetime import datetime, timedelta

# =========================
# 1. 路由器与端口定义
# =========================

ROUTERS = ["s1", "s2", "s3", "s4", "s5"]

INTERFACES = [
    "eth0",
    "eth1",
    "eth2",
    "eth3"
]

# =========================
# 2. 时间与采样配置
# =========================

START_TIME = datetime(2025, 4, 26, 0, 0, 0)
END_TIME   = datetime(2025, 5, 14, 0, 0, 0)   # 可继续拉长逼近 150MB
INTERVAL_SECONDS = 10

OUTPUT_DIR = "数据平面路由器端口运行监测数据集"
CSV_FILE = "接口运行指标数据.csv"
JSON_FILE = "接口运行指标数据.json"

CSV_PATH = os.path.join(OUTPUT_DIR, CSV_FILE)
JSON_PATH = os.path.join(OUTPUT_DIR, JSON_FILE)

# =========================
# 3. 工具函数
# =========================

def ensure_output_dir():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)

# =========================
# 4. 数据生成逻辑
# =========================

def generate_data():
    ensure_output_dir()

    current_time = START_TIME
    rows = []

    while current_time <= END_TIME:
        ts = current_time.isoformat()

        for router in ROUTERS:
            for iface in INTERFACES:
                interface_id = f"{router}:{iface}"

                in_rate = round(random.uniform(10, 1000), 2)     # Mbps
                out_rate = round(random.uniform(10, 1000), 2)    # Mbps
                drop_rate = round(random.uniform(0, 0.02), 5)    # 丢包率

                rows.append({
                    "interface": interface_id,
                    "in_rate": in_rate,
                    "out_rate": out_rate,
                    "drop_rate": drop_rate,
                    "timestamp": ts
                })

        current_time += timedelta(seconds=INTERVAL_SECONDS)

    # 写 CSV
    with open(CSV_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["interface", "in_rate", "out_rate", "drop_rate", "timestamp"]
        )
        writer.writeheader()
        writer.writerows(rows)

    # 写 JSON
    with open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)

    print("✅ 数据生成完成")
    print(f"CSV：{CSV_PATH}")
    print(f"JSON：{JSON_PATH}")
    print(f"记录条数：{len(rows)}")

# =========================
# 5. 自检逻辑
# =========================

def self_check():
    print("\n===== 自检开始 =====")

    assert os.path.exists(CSV_PATH), "❌ CSV 文件不存在"
    assert os.path.exists(JSON_PATH), "❌ JSON 文件不存在"

    with open(CSV_PATH, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames
        expected = ["interface", "in_rate", "out_rate", "drop_rate", "timestamp"]
        assert fields == expected, f"❌ CSV 字段不匹配：{fields}"
        rows = list(reader)

    # interface 格式检查
    for r in rows:
        router, iface = r["interface"].split(":")
        assert router in ROUTERS, f"❌ 非法路由器：{router}"
        assert iface in INTERFACES, f"❌ 非法接口：{iface}"

    # 采样周期检查（抽样）
    t0 = datetime.fromisoformat(rows[0]["timestamp"])
    t1 = datetime.fromisoformat(rows[len(ROUTERS)*len(INTERFACES)]["timestamp"])
    assert (t1 - t0).total_seconds() == INTERVAL_SECONDS, "❌ 采样周期错误"

    print("✔ 文件存在")
    print("✔ 字段结构正确")
    print("✔ interface 命名合法")
    print("✔ 10 秒采样周期正确")
    print("===== 自检通过 =====\n")

# =========================
# 6. 主入口
# =========================

if __name__ == "__main__":
    generate_data()
    self_check()

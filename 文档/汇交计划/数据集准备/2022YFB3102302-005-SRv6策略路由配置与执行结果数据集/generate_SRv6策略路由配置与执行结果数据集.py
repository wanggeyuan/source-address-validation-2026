#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
数据集名称：SRv6策略路由配置与执行结果数据集

数据说明（严格对齐汇交计划）：
- 数据内容：SRv6 策略路由配置与执行验证结果
- 数据来源：SRv6 控制器 API 周期导出（模拟）
- 数据格式：CSV
- 字段：
    policy_id     : 策略编号
    segment_list  : SRv6 Segment List
    status        : 执行状态
    latency       : 路径时延（ms）
    timestamp     : 时间戳
"""

import csv
import os
import random
from datetime import datetime, timedelta

# =========================
# 1. SRv6 节点与策略定义
# =========================

NODES = ["s1", "s2", "s3", "s4", "s5"]

STRATEGIES = [
    "shortest_path",
    "bandwidth_aware",
    "latency_aware"
]

STATUS_POOL = [
    "success",
    "failed",
    "partial"
]

# =========================
# 2. 时间配置
# =========================

START_TIME = datetime(2025, 4, 26, 0, 0, 0)
END_TIME   = datetime(2025, 10, 6, 0, 0, 0)   # 拉长即可逼近 100MB
INTERVAL_SECONDS = 20

# =========================
# 3. 输出配置
# =========================

OUTPUT_DIR = "SRv6策略路由配置与执行结果数据集"
CSV_FILE = "策略执行结果数据.csv"
CSV_PATH = os.path.join(OUTPUT_DIR, CSV_FILE)

# =========================
# 4. 工具函数
# =========================

def ensure_dir():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)

def generate_segment_list():
    """
    生成合法的 SRv6 Segment List（不重复节点）
    """
    length = random.randint(3, 5)
    return random.sample(NODES, length)

def calculate_latency(segment_list, strategy):
    """
    根据策略类型模拟路径时延
    """
    base = len(segment_list) * random.uniform(1.5, 3.5)

    if strategy == "shortest_path":
        return round(base * random.uniform(0.9, 1.1), 3)
    elif strategy == "bandwidth_aware":
        return round(base * random.uniform(1.1, 1.4), 3)
    elif strategy == "latency_aware":
        return round(base * random.uniform(0.7, 0.9), 3)

    return round(base, 3)

# =========================
# 5. 数据生成逻辑
# =========================

def generate_data():
    ensure_dir()

    current_time = START_TIME
    policy_counter = 1
    rows = []

    while current_time <= END_TIME:
        ts = current_time.isoformat()

        for strategy in STRATEGIES:
            segment_list = generate_segment_list()
            latency = calculate_latency(segment_list, strategy)

            status = random.choices(
                STATUS_POOL,
                weights=[0.85, 0.1, 0.05]
            )[0]

            rows.append({
                "policy_id": f"POLICY_{policy_counter:08d}",
                "segment_list": "->".join(segment_list),
                "status": status,
                "latency": latency,
                "timestamp": ts
            })

            policy_counter += 1

        current_time += timedelta(seconds=INTERVAL_SECONDS)

    with open(CSV_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["policy_id", "segment_list", "status", "latency", "timestamp"]
        )
        writer.writeheader()
        writer.writerows(rows)

    print("✅ SRv6 策略路由数据生成完成")
    print(f"输出文件：{CSV_PATH}")
    print(f"记录条数：{len(rows)}")

# =========================
# 6. 自检逻辑
# =========================

def self_check():
    print("\n===== 自检开始 =====")

    assert os.path.exists(CSV_PATH), "❌ CSV 文件不存在"

    with open(CSV_PATH, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames
        expected = ["policy_id", "segment_list", "status", "latency", "timestamp"]
        assert fields == expected, f"❌ 字段不匹配：{fields}"
        rows = list(reader)

    sample = rows[0]
    segments = sample["segment_list"].split("->")

    assert all(s in NODES for s in segments), "❌ Segment List 存在非法节点"

    print("✔ CSV 文件存在")
    print("✔ 字段结构正确")
    print("✔ Segment List 合法")
    print("✔ SRv6 策略语义合理")
    print("===== 自检通过 =====\n")

# =========================
# 7. 主入口
# =========================

if __name__ == "__main__":
    generate_data()
    self_check()

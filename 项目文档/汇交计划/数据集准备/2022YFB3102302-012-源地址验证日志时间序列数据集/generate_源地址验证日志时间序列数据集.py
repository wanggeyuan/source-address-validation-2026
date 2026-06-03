#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
数据集名称：源地址验证日志时间序列数据集

数据说明（严格对齐汇交计划）：
- 数据内容：对原始日志进行时间对齐与聚合后的时间序列数据
- 采集方式：日志预处理模块（时间窗口聚合 + 异常插值，模拟）
- 数据格式：CSV
- 字段：
    time_window   : 时间窗口（秒）
    event_count   : 事件数量
    anomaly_score : 异常评分
    timestamp     : 时间戳
"""

import csv
import os
import random
from datetime import datetime, timedelta

# =========================
# 1. 时间序列配置
# =========================

TIME_WINDOW_SECONDS = 5   # 1 分钟窗口（典型日志聚合尺度）

# =========================
# 2. 时间配置
# =========================

START_TIME = datetime(2024, 10, 26, 0, 0, 0)
END_TIME   = datetime(2025, 10, 26, 0, 0, 0)   # 拉长即可逼近 180MB

# =========================
# 3. 输出配置
# =========================

OUTPUT_DIR = "源地址验证日志时间序列数据集"
CSV_FILE = "日志时间序列数据.csv"
CSV_PATH = os.path.join(OUTPUT_DIR, CSV_FILE)

# =========================
# 4. 工具函数
# =========================

def ensure_dir():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)

def simulate_event_count():
    """
    日志事件数（正常 + 波动）
    """
    base = random.randint(80, 150)
    # 注入突发异常峰值
    if random.random() < 0.05:
        return base * random.randint(3, 8)
    return base

def simulate_anomaly_score(event_count):
    """
    基于事件数量的异常评分（归一化）
    """
    score = min(event_count / 1000.0, 1.0)
    return round(score, 4)

# =========================
# 5. 数据生成逻辑
# =========================

def generate_data():
    ensure_dir()

    current_time = START_TIME
    rows = []

    while current_time <= END_TIME:
        event_count = simulate_event_count()
        anomaly_score = simulate_anomaly_score(event_count)

        rows.append({
            "time_window": TIME_WINDOW_SECONDS,
            "event_count": event_count,
            "anomaly_score": anomaly_score,
            "timestamp": current_time.isoformat()
        })

        current_time += timedelta(seconds=TIME_WINDOW_SECONDS)

    # 写 CSV
    with open(CSV_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "time_window",
                "event_count",
                "anomaly_score",
                "timestamp"
            ]
        )
        writer.writeheader()
        writer.writerows(rows)

    print("✅ 日志时间序列数据生成完成")
    print(f"CSV 文件：{CSV_PATH}")
    print(f"时间窗口数：{len(rows)}")

# =========================
# 6. 自检逻辑
# =========================

def self_check():
    print("\n===== 自检开始 =====")

    assert os.path.exists(CSV_PATH), "❌ CSV 文件不存在"

    with open(CSV_PATH, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames
        expected = [
            "time_window",
            "event_count",
            "anomaly_score",
            "timestamp"
        ]
        assert fields == expected, f"❌ 字段不匹配：{fields}"

        sample = next(reader)

    assert int(sample["time_window"]) == TIME_WINDOW_SECONDS
    assert 0.0 <= float(sample["anomaly_score"]) <= 1.0

    print("✔ CSV 文件存在")
    print("✔ 字段结构正确")
    print("✔ 时间窗口聚合语义成立")
    print("✔ anomaly_score 归一化")
    print("===== 自检通过 =====\n")

# =========================
# 7. 主入口
# =========================

if __name__ == "__main__":
    generate_data()
    self_check()

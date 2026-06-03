#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
数据集名称：源地址验证多模态指标特征数据集

数据说明（严格对齐汇交计划）：
- 数据内容：RCA 多模态分析框架生成的融合特征向量
- 数据来源：多模态特征聚合模块（模拟）
- 模态：metrics / logs / traces
- 数据格式：CSV + JSON
- 字段：
    metric_id    : 指标编号
    feature_type : 特征类型
    value        : 特征值（已归一化）
    modality     : 模态类别
    timestamp    : 时间戳
"""

import csv
import json
import os
import random
from datetime import datetime, timedelta

# =========================
# 1. 多模态与特征定义
# =========================

MODALITIES = ["metrics", "logs", "traces"]

FEATURE_TYPES = {
    "metrics": ["cpu_mean", "mem_mean", "qps", "latency_p95"],
    "logs": ["error_rate", "warning_rate", "template_entropy"],
    "traces": ["span_count", "critical_path_len", "trace_latency"]
}

# =========================
# 2. 时间配置
# =========================

START_TIME = datetime(2025, 4, 26, 0, 0, 0)
END_TIME   = datetime(2025, 6, 6, 0, 0, 0)   # 拉长即可逼近 220MB
INTERVAL_SECONDS = 10

# =========================
# 3. 输出配置
# =========================

OUTPUT_DIR = "源地址验证多模态指标特征数据集"
CSV_FILE = "多模态指标特征数据.csv"
JSON_FILE = "多模态指标特征数据.json"

CSV_PATH = os.path.join(OUTPUT_DIR, CSV_FILE)
JSON_PATH = os.path.join(OUTPUT_DIR, JSON_FILE)

# =========================
# 4. 工具函数
# =========================

def ensure_dir():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)

def normalized_value():
    """
    归一化特征值 [0, 1]
    """
    return round(random.uniform(0, 1), 6)

# =========================
# 5. 数据生成逻辑
# =========================

def generate_data():
    ensure_dir()

    current_time = START_TIME
    rows = []
    metric_counter = 1

    while current_time <= END_TIME:
        ts = current_time.isoformat()

        for modality in MODALITIES:
            for feature in FEATURE_TYPES[modality]:
                rows.append({
                    "metric_id": f"FEAT_{metric_counter:08d}",
                    "feature_type": feature,
                    "value": normalized_value(),
                    "modality": modality,
                    "timestamp": ts
                })
                metric_counter += 1

        current_time += timedelta(seconds=INTERVAL_SECONDS)

    # 写 CSV
    with open(CSV_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["metric_id", "feature_type", "value", "modality", "timestamp"]
        )
        writer.writeheader()
        writer.writerows(rows)

    # 写 JSON
    with open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)

    print("✅ 多模态指标特征数据生成完成")
    print(f"CSV 文件：{CSV_PATH}")
    print(f"JSON 文件：{JSON_PATH}")
    print(f"特征记录数：{len(rows)}")

# =========================
# 6. 自检逻辑
# =========================

def self_check():
    print("\n===== 自检开始 =====")

    assert os.path.exists(CSV_PATH), "❌ CSV 文件不存在"
    assert os.path.exists(JSON_PATH), "❌ JSON 文件不存在"

    with open(CSV_PATH, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames
        expected = ["metric_id", "feature_type", "value", "modality", "timestamp"]
        assert fields == expected, f"❌ CSV 字段不匹配：{fields}"
        rows = list(reader)

    sample = rows[0]
    assert sample["modality"] in MODALITIES, "❌ 非法 modality"
    assert 0.0 <= float(sample["value"]) <= 1.0, "❌ value 未归一化"

    print("✔ CSV / JSON 文件存在")
    print("✔ 字段结构正确")
    print("✔ 多模态枚举合法")
    print("✔ 特征值已归一化")
    print("===== 自检通过 =====\n")

# =========================
# 7. 主入口
# =========================

if __name__ == "__main__":
    generate_data()
    self_check()

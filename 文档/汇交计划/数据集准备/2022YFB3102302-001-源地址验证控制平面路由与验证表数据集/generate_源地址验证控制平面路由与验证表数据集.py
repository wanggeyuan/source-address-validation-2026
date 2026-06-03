# Placeholder script for dataset generation.
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
数据集名称：源地址验证控制平面路由与验证表数据集

数据说明（对齐汇交计划）：
- 数据内容：控制平面路由协议运行期间的验证表生成与同步信息
- 数据来源：网络仿真环境 + 核心路由平台
- 导出方式：BGP 扩展协议 / 控制器 API（模拟）
- 采样周期：30 秒
- 数据格式：CSV
- 字段：prefix, label, status, timestamp, hash
- 哈希一致性：prefix + label + timestamp -> 稳定 hash
"""

import csv
import hashlib
import os
from datetime import datetime, timedelta
import random

# =========================
# 1. 拓扑与前缀白名单
# =========================

PREFIXES = [
    "fd00:5::/64",
    "fd00:6::/64",
    "fd00:7::/64",
    "fd00:8::/64",
    "fd00:A::/64",
    "fd00:C::/64",
    "fd00:D::/64",
    "fd00:F::/64",
    "fd00:10::/64",
    "fd00:12::/64",
]

STATUS_POOL = ["valid", "invalid", "pending"]

# =========================
# 2. 时间与规模配置
# =========================

START_TIME = datetime(2025, 4, 26, 0, 0, 0)
END_TIME   = datetime(2025, 5, 23, 0, 0, 0)   # 可继续拉长以接近 80MB
INTERVAL_SECONDS = 30

OUTPUT_DIR = "源地址验证控制平面路由与验证表数据集"
CSV_FILENAME = "控制平面路由与验证表数据.csv"
CSV_PATH = os.path.join(OUTPUT_DIR, CSV_FILENAME)

# =========================
# 3. 工具函数
# =========================

def stable_hash(prefix: str, label: str, timestamp: str) -> str:
    raw = f"{prefix}|{label}|{timestamp}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()

def ensure_output_dir():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)

# =========================
# 4. 数据生成逻辑
# =========================

def generate_csv():
    ensure_output_dir()

    # 为每个 prefix 固定一个验证标签，体现“验证表稳定性”
    prefix_label_map = {
        p: f"label_{i+1:02d}" for i, p in enumerate(PREFIXES)
    }

    current_time = START_TIME
    rows = []

    while current_time <= END_TIME:
        ts = current_time.isoformat()

        for prefix in PREFIXES:
            label = prefix_label_map[prefix]

            # 状态以 valid 为主，少量抖动
            status = random.choices(
                STATUS_POOL,
                weights=[0.85, 0.10, 0.05]
            )[0]

            hash_val = stable_hash(prefix, label, ts)

            rows.append({
                "prefix": prefix,
                "label": label,
                "status": status,
                "timestamp": ts,
                "hash": hash_val
            })

        current_time += timedelta(seconds=INTERVAL_SECONDS)

    # 写 CSV
    with open(CSV_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["prefix", "label", "status", "timestamp", "hash"]
        )
        writer.writeheader()
        writer.writerows(rows)

    print("✅ CSV 数据生成完成")
    print(f"文件路径：{CSV_PATH}")
    print(f"记录条数：{len(rows)}")

# =========================
# 5. 自检逻辑
# =========================

def self_check():
    print("\n===== 自检开始 =====")

    assert os.path.exists(CSV_PATH), "❌ CSV 文件不存在"

    with open(CSV_PATH, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames
        expected = ["prefix", "label", "status", "timestamp", "hash"]
        assert fields == expected, f"❌ 字段不一致：{fields}"
        rows = list(reader)

    # prefix 白名单检查
    for r in rows:
        assert r["prefix"] in PREFIXES, f"❌ 非法 prefix：{r['prefix']}"

    # 时间粒度抽检
    ts0 = datetime.fromisoformat(rows[0]["timestamp"])
    ts1 = datetime.fromisoformat(rows[len(PREFIXES)]["timestamp"])
    assert (ts1 - ts0).total_seconds() == INTERVAL_SECONDS, "❌ 采样周期错误"

    # hash 稳定性抽检
    sample = rows[0]
    recomputed = stable_hash(
        sample["prefix"],
        sample["label"],
        sample["timestamp"]
    )
    assert recomputed == sample["hash"], "❌ hash 不一致"

    print("✔ 文件存在")
    print("✔ 字段结构正确")
    print("✔ IPv6 前缀合法")
    print("✔ 30 秒采样周期正确")
    print("✔ hash 一致性通过")
    print("===== 自检通过 =====\n")

# =========================
# 6. 主入口
# =========================

if __name__ == "__main__":
    generate_csv()
    self_check()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys

sys.stdout.write(
    """[DEBUG] 当前终端: A, 目标终端: B
[DEBUG] 目标IP: fd00:6::2
[TRAFFIC] 开始发包: fd00:5::2 → fd00:6::2
[TRAFFIC] 速率: 100.0 Mbps, 包大小: 1024 bytes, 持续: 5.0s
[TRAFFIC] 目标PPS: 12207.03
[TRAFFIC] 发包完成
[TRAFFIC] 总包数: 34003
[TRAFFIC] 总字节: 34,819,072
[TRAFFIC] 平均速率: 55.71 Mbps (6800.53 PPS)
=== 发送统计 ===
  包数: 34,003
  字节: 34,819,072
  持续: 8.91s
  平均: 31.27 Mbps (3816.76 PPS)
  当前: 55.66 Mbps (6794.45 PPS)
"""
)

# 源地址验证实验代码

本仓库用于整理源地址验证方向的实验代码，当前包含两类内容：

1. 基于 Python 的覆盖/负载优化算法仿真代码；
2. 基于 P4/Mininet 的可编程网络实验样例。

这个目录原始状态更接近“课题过程代码快照”，而不是可直接公开的开源仓库。为便于后续发布到 GitHub，仓库已经补充了根 README、忽略规则和开源发布说明，方便按较干净的方式整理后公开。

## 仓库结构

```text
.
├── README.md
├── .gitignore
├── docs/
│   └── 开源发布说明.md
├── source code/
│   ├── BCLB/
│   └── cobit/
└── P4/
    ├── myp4/
    ├── PI/                 # 第三方依赖快照，不建议直接纳入公开仓库
    ├── behavioral-model/   # 第三方依赖快照，不建议直接纳入公开仓库
    ├── grpc/               # 第三方依赖快照，不建议直接纳入公开仓库
    ├── mininet/            # 第三方依赖快照，不建议直接纳入公开仓库
    ├── p4c/                # 第三方依赖快照，不建议直接纳入公开仓库
    └── protobuf/           # 第三方依赖快照，不建议直接纳入公开仓库
```

## 主要内容说明

### 1. 算法仿真代码

- [`source code/BCLB`](/Volumes/wanggeyuan-T7/macbook/源地址验证/开源源码/source%20code/BCLB)
  - 包含多生成树覆盖、带流量权重的负载优化、多入口场景等实验脚本。
- [`source code/cobit`](/Volumes/wanggeyuan-T7/macbook/源地址验证/开源源码/source%20code/cobit)
  - 包含另一套对比算法/基线实验代码。

从现有实现看，这一部分是仓库中最适合优先公开的核心研究代码。

### 2. P4 实验代码

- [`P4/myp4`](/Volumes/wanggeyuan-T7/macbook/源地址验证/开源源码/P4/myp4)
  - 以 P4 Tutorial 环境为基础，包含自定义的 P4 程序与控制面脚本。
- [`P4/myp4/program/basic/basic.p4`](/Volumes/wanggeyuan-T7/macbook/源地址验证/开源源码/P4/myp4/program/basic/basic.p4)
  - 当前实现了 IPv4 转发、二层转发，以及五元组过滤表。
- [`P4/myp4/program/basic/mycontroller.py`](/Volumes/wanggeyuan-T7/macbook/源地址验证/开源源码/P4/myp4/program/basic/mycontroller.py)
  - 使用 P4Runtime 下发表项。

这部分代码和第三方工具链耦合较深，建议只保留你们修改过的部分，第三方依赖改为在 README 中说明安装方式或上游链接。

## 环境依赖

### Python 仿真部分

建议使用 Python 3.9 及以上，并安装：

```bash
pip install -r requirements.txt
```

若需要生成图，还需要系统安装 Graphviz 可执行程序。

### P4 实验部分

需要完整的 P4/Mininet/BMv2/P4Runtime 环境，通常建议在 Ubuntu 虚拟机或实验机中运行。当前仓库中的 `P4/myp4/vm/` 保留了上游教程环境脚本，可作为参考。

## 快速开始

### 运行算法仿真脚本

示例：

```bash
cd "source code/BCLB"
python mutiTree.py
```

或：

```bash
cd "source code/BCLB"
python mutiTree_traffic.py
```

注意：

- 这些脚本更偏研究原型，输出与图形渲染依赖本地环境；
- 部分脚本依赖 Mininet 或 Graphviz；
- 建议在开源前补一轮参数说明、输入输出示例和实验复现说明。

### 运行 P4 样例

如果你已经准备好 P4 实验环境，可以从 [`P4/myp4/program/basic`](/Volumes/wanggeyuan-T7/macbook/源地址验证/开源源码/P4/myp4/program/basic) 开始阅读。

该目录下：

- `basic.p4` 定义数据平面逻辑；
- `mycontroller.py` 负责通过 P4Runtime 写入表项；
- `README.md` 保留了教程式运行说明。

## 开源前建议

当前最推荐的发布方式不是直接把整个目录原样上传，而是先做一次“轻量化整理”：

1. 保留你们自己的研究代码和自定义 P4 样例；
2. 不要把 `P4/PI`、`P4/p4c`、`P4/grpc` 等大型第三方快照直接提交到 GitHub；
3. 确认 `P4/myp4` 及其修改部分的版权和衍生关系，按上游许可证保留必要声明；
4. 在公开仓库根目录补充 `LICENSE`、实验说明、复现步骤和引用信息。

更细的发布建议见 [`docs/开源发布说明.md`](/Volumes/wanggeyuan-T7/macbook/源地址验证/开源源码/docs/开源发布说明.md)。

## 当前开源整理状态

已完成：

- 增加根 README；
- 增加 `.gitignore`；
- 增加开源发布说明文档；
- 去掉一处本机绝对路径硬编码。

仍建议你在正式发布前手动完成：

1. 选择最终公开范围；
2. 处理 `P4` 目录下的嵌套 `.git`；
3. 选择并补充最终 `LICENSE`；
4. 按说明创建一个干净的新 GitHub 仓库再上传。

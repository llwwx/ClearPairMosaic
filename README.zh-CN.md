<div align="center">

<img src="assets/banner.zh-CN.svg" alt="ClearPairMosaic · 两次采集共同有效的像元都在区域 1，区域 2 一个也没有" width="100%">

**逐区核对双时相卫星影像的共同有效像元，发现全图达标却局部完全缺失的区域。**

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/ClearPairMosaic/actions/workflows/ci.yml)

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

</div>

制作变化图需要**同一地面位置两次都可用**。一个清晰区域可以抬高全图覆盖率，另一区域却可能完全没有可比较的像元。

## 一分钟上手 · 整图合格，某个区域却完全不可用

影像对保留 6 个像元中的 2 个，达到全图最低比例 0.3。再设置 `"zones":"zones.csv"` 和 `"min_zone_fraction":0.5`，即可发现第二行没有任何双时相都有效的像元。

在仓库根目录使用 Python 3.11+，无需安装。

```bash
python clearpairmosaic.py examples/zone_coverage.json --json
```

[完整输入](examples/zone_coverage.json) · [完整报告](examples/zone_coverage.report.json) · 退出码 `1` · `details.zones[1]`

```json
{"zone": 2, "pixels": 3, "joint_valid": 0, "joint_fraction": 0.0, "pass": false}
```

提供与两张掩码对齐的[区域栅格](examples/zones.csv)，整数区域 ID 取 1 至 2147483647。0 只跳过分区检查，仍计入全图分母。相同正 ID 汇总后逐区检查，阈值含边界，默认沿用 `min_joint_fraction`。至少需要一个正 ID。工具检查 CSV 形状，地理配准由调用方保证。

<img src="assets/demo.zh-CN.svg" alt="zone_coverage.json 的终端结果及退出码 1" width="100%">

## 为什么用 ClearPairMosaic

- 单期晴空比例看似充足。
- 两期云区错位。
- 无数据像元使可比较区域变小。

<img src="assets/concept.zh-CN.svg" alt="两次采集共同有效的像元都在区域 1，区域 2 一个也没有" width="100%">

输入代码 `0` 表示可用，输出掩膜用 `1` 标记共同有效。下排为区域 2，没有一个像元在两个时相都有效。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python clearpairmosaic.py examples/clean.json
python -m pip install .
clearpairmosaic examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
clearpairmosaic examples/flagged.json
```

## 工作原理

逐格比较双时相掩膜。`transition_counts` 的行代表第一期类别，列代表第二期类别。`joint_valid_mask` 中两期都有效的像元标为 1。用这类像元数除以全部网格像元数，与 `min_joint_fraction` 比较。

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

```python
import json
from pathlib import Path
from clearpairmosaic import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["min_joint_fraction"] = 0.5
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

预期摘要

```json
{
  "pixels": 6,
  "joint_valid": 2,
  "joint_fraction": 0.3333333333333333,
  "first_only": 1,
  "second_only": 1
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
clearpairmosaic examples/clean.json --json > report.json
```

## 输入与输出

`first` 和 `second` 指向同形、非空、无表头的矩形 UTF-8 CSV 网格。路径必须为相对路径，解析后仍在输入 JSON 所在目录内。每个文件最多 10,000,000 字节。有效、云、无数据分别编码为 `0`、`1`、`2`，`min_joint_fraction` 取 [0, 1] 内的值。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `first` | `a.csv` | `a.csv` |
| `second` | `b.csv` | `c.csv` |
| `min_joint_fraction` | `0.3` | `0.3` |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `pixels` | `6` | `6` |
| `joint_valid` | `2` | `1` |
| `joint_fraction` | `0.3333333333333333` | `0.16666666666666666` |
| `first_only` | `1` | `2` |
| `second_only` | `1` | `2` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
clearpairmosaic [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

请先对输入进行配准。形状一致并不能证明位置对齐。工具不做地理定位或云检测，结果仅覆盖所给网格，不向未观测区域外推。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，零运行依赖，版本 0.1.0，Ruff 0.17.8，0BSD" height="22">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)

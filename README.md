<div align="center">

<img src="assets/banner.svg" alt="ClearPairMosaic · Two date masks leave two valid pixels in zone 1 and none in zone 2" width="100%">

**Find areas with no usable before-and-after pixels even when a satellite image pair passes globally.**

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/ClearPairMosaic/actions/workflows/ci.yml)

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

A change map needs **the same ground visible twice**. One clear region can raise the whole-scene score while another region has nothing left to compare.

## One minute · A usable image pair can miss an entire zone

The pair retains 2 of 6 pixels and clears a global minimum of 0.3. Set `"zones":"zones.csv"` and `"min_zone_fraction":0.5`. The second row has no jointly valid pixels.

Run from the checkout with Python 3.11+. No install needed.

```bash
python clearpairmosaic.py examples/zone_coverage.json --json
```

[Input](examples/zone_coverage.json) · [Full report](examples/zone_coverage.report.json) · Exit `1` · `details.zones[1]`

```json
{"zone": 2, "pixels": 3, "joint_valid": 0, "joint_fraction": 0.0, "pass": false}
```

Supply a co-registered [zone grid](examples/zones.csv) with integer IDs 1 to 2147483647. Zero skips the local test but stays in the global denominator. Each positive ID pools all its cells and must meet the inclusive threshold, which defaults to `min_joint_fraction`. A zone grid needs at least one positive ID. CSV dimensions are checked, geographic alignment remains the caller’s responsibility.

<img src="assets/demo.svg" alt="zone_coverage.json · ClearPairMosaic terminal output and exit 1" width="100%">

## Why ClearPairMosaic?

- Each date looks clear in isolation.
- Clouds move between dates.
- Nodata removes valid pairs.

<img src="assets/concept.svg" alt="Two date masks leave two valid pixels in zone 1 and none in zone 2" width="100%">

An input cell is usable when its code is `0`. The output mask uses `1` to mark joint validity. The bottom row is zone 2, where none of the cells pass both dates.

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python clearpairmosaic.py examples/clean.json
python -m pip install .
clearpairmosaic examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
clearpairmosaic examples/flagged.json
```

## How it works

Read the two masks cell by cell. In `transition_counts` rows refer to the first date and columns to the second. The map `joint_valid_mask` marks cells valid on both dates with 1. Divide this count by all grid cells to test `min_joint_fraction`.

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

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

Expected summary

```json
{
  "pixels": 6,
  "joint_valid": 2,
  "joint_fraction": 0.3333333333333333,
  "first_only": 1,
  "second_only": 1
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
clearpairmosaic examples/clean.json --json > report.json
```

## Input and output

Point `first` and `second` to nonempty rectangular UTF-8 CSV grids of equal shape, without headers. Each path must be relative and resolve within the input JSON directory. Each file is limited to 10,000,000 bytes. Encode valid, cloud and nodata as `0`, `1` and `2` respectively, and set `min_joint_fraction` in [0, 1].

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `first` | `a.csv` | `a.csv` |
| `second` | `b.csv` | `c.csv` |
| `min_joint_fraction` | `0.3` | `0.3` |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `pixels` | `6` | `6` |
| `joint_valid` | `2` | `1` |
| `joint_fraction` | `0.3333333333333333` | `0.16666666666666666` |
| `first_only` | `1` | `2` |
| `second_only` | `1` | `2` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
clearpairmosaic [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

Co-register the inputs before comparison. Equal shapes alone cannot establish spatial alignment. The tool neither locates pixels geographically nor detects clouds, and the result covers only the supplied grids.

## Development

<img src="assets/badges.svg" alt="Python 3.11+, no dependencies, v0.1.0, Ruff 0.17.8, 0BSD" height="22">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)

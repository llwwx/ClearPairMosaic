# ClearPairMosaic

**Quantify overlap of usable pixels and asymmetric mask losses.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

Compare two exported raster masks in ASCII grid form, separate per-date cloud/nodata losses, and calculate joint retention. Includes exact pixel category map.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
clearpairmosaic examples/clean.json
clearpairmosaic examples/flagged.json --json
```

Or run without installing: `python clearpairmosaic.py examples/clean.json`.

## Input contract

first,second relative CSV files with integer categories 0=valid,1=cloud,2=nodata, rectangular equal shape; min_joint_fraction 0..1. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from clearpairmosaic import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
pixels: 6
joint_valid: 2
joint_fraction: 0.3333333333333333
first_only: 1
second_only: 1
exit: 0
```
### Flagged fixture

```text
pixels: 6
joint_valid: 1
joint_fraction: 0.16666666666666666
first_only: 2
second_only: 2
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Already co-registered grids required; no geolocation or cloud detection. No extrapolation to unobserved areas.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.

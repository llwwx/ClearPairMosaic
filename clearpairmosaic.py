"""Quantify overlap of usable pixels and asymmetric mask losses."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "ClearPairMosaic"
TAGLINE = "Quantify overlap of usable pixels and asymmetric mask losses."


def _zone_summary(zones, joint, threshold):
    if len(zones) != len(joint) or len(zones[0]) != len(joint[0]):
        raise ValueError("zone grid shape")
    if not 0 <= threshold <= 1:
        raise ValueError("invalid min_zone_fraction")
    counts = {}
    for row, valid in zip(zones, joint, strict=True):
        for key, ok in zip(row, valid, strict=True):
            if not key:
                continue
            values = counts.setdefault(key, [0, 0])
            values[0] += 1
            values[1] += ok
    if not counts:
        raise ValueError("zone grid has no positive IDs")
    return [
        {
            "zone": k,
            "pixels": n,
            "joint_valid": both,
            "joint_fraction": both / n,
            "pass": both / n >= threshold,
        }
        for k, (n, both) in sorted(counts.items())
    ]


def analyze(data, base_dir):
    import csv

    def read(k):
        path = data[k]
        if not isinstance(path, str) or not path or Path(path).is_absolute():
            raise ValueError("expected a relative grid path")
        p = (base_dir / path).resolve()
        if not p.is_relative_to(base_dir.resolve()) or p.stat().st_size > 10_000_000:
            raise ValueError("path/size")
        try:
            with p.open(newline="", encoding="utf-8-sig") as f:
                a = [[int(v) for v in r] for r in csv.reader(f, strict=True)]
        except csv.Error as exc:
            raise ValueError(f"invalid CSV for {k}") from exc
        maximum = 2**31 - 1 if k == "zones" else 2
        if (
            not a
            or not a[0]
            or any(len(r) != len(a[0]) or any(not 0 <= v <= maximum for v in r) for r in a)
        ):
            raise ValueError(f"invalid grid for {k}")
        return a

    a, b = read("first"), read("second")
    cap = num(data["min_joint_fraction"])
    if len(a) != len(b) or len(a[0]) != len(b[0]) or not 0 <= cap <= 1:
        raise ValueError("mask shape or threshold")
    counts = [[0] * 3 for _ in range(3)]
    joint = []
    for ar, br in zip(a, b, strict=False):
        row = []
        for x, y in zip(ar, br, strict=False):
            counts[x][y] += 1
            row.append(int(x == y == 0))
        joint.append(row)
    total = len(a) * len(a[0])
    both = counts[0][0]
    first = sum(counts[0])
    second = sum(r[0] for r in counts)
    result = report(
        both / total >= cap,
        {
            "pixels": total,
            "joint_valid": both,
            "joint_fraction": both / total,
            "first_only": first - both,
            "second_only": second - both,
        },
        {"transition_counts": counts, "joint_valid_mask": joint},
    )

    if "zones" in data:
        zones = _zone_summary(read("zones"), joint, num(data.get("min_zone_fraction", cap)))
        failed = sum(not row["pass"] for row in zones)
        result["summary"]["failed_zones"] = failed
        result["details"]["zones"] = zones
        result["ok"] = result["ok"] and not failed
    elif "min_zone_fraction" in data:
        raise ValueError("min_zone_fraction requires zones")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, OverflowError, OSError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

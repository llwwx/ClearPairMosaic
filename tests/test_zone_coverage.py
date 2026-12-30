"""Regressions for zone coverage."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from clearpairmosaic import analyze

ROOT = Path(__file__).resolve().parents[1] / "examples"


def example(name="zone_coverage"):
    return json.loads((ROOT / (name + ".json")).read_text(encoding="utf-8"))


class ZoneCoverageTests(unittest.TestCase):
    def test_published_report_and_input_stability(self):
        data = example()
        self.assertEqual(analyze(data, ROOT), example("zone_coverage.report"))
        self.assertEqual(data, example())

    def test_global_pass_and_local_failure(self):
        report = analyze(example(), ROOT)
        self.assertEqual(report["summary"]["failed_zones"], 1)
        self.assertEqual([z["pass"] for z in report["details"]["zones"]], [True, False])
        self.assertTrue(analyze(example("clean"), ROOT)["ok"])

    def test_shared_zone_and_zero_id_keep_global_denominator(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "mask.csv").write_text("0,1,0,2", encoding="utf-8-sig")
            (root / "ids.csv").write_text("5,0,5,5", encoding="utf8")
            data = {
                "first": "mask.csv",
                "second": "mask.csv",
                "zones": "ids.csv",
                "min_joint_fraction": 0.5,
                "min_zone_fraction": 2 / 3,
            }
            got = analyze(data, root)
            self.assertTrue(got["ok"])
            self.assertEqual(got["summary"]["pixels"], 4)
            self.assertEqual(got["details"]["zones"][0]["pixels"], 3)

    def test_invalid_grid_and_malformed_csv(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "mask.csv").write_text("0,1", encoding="utf8")
            data = {
                "first": "mask.csv",
                "second": "mask.csv",
                "zones": "z.csv",
                "min_joint_fraction": 0.5,
            }
            for text in ["0,0", "-1,2", "1", "1,2147483648", '"unclosed']:
                (root / "z.csv").write_text(text, encoding="utf8")
                with self.assertRaises(ValueError):
                    analyze(data, root)

    def test_orphan_requirement_and_invalid_threshold(self):
        with self.assertRaises(ValueError):
            analyze(dict(example("clean"), min_zone_fraction=0), ROOT)
        with self.assertRaises(ValueError):
            analyze(dict(example(), min_zone_fraction=1.1), ROOT)

import json
import tempfile
import unittest
from pathlib import Path

from plant_check.cases import validate_cases
from plant_check.cli import GOLDEN
from plant_check.runner import FUNCTIONS, run_all
from plant_check.tests_gen import write_test_files


class GoldenKillTests(unittest.TestCase):
    def test_reference_passes_and_all_nine_planted_bugs_are_killed(self):
        raw = json.loads(GOLDEN.read_text(encoding="utf-8"))
        accepted = {}
        for name in FUNCTIONS:
            ok, rejected = validate_cases(name, raw[name])
            self.assertEqual(rejected, [])
            accepted[name] = ok
        with tempfile.TemporaryDirectory() as tmp:
            write_test_files(accepted, Path(tmp))
            report = run_all(Path(tmp))
        self.assertEqual(report["summary"]["reference_passed"], 3, report["summary"]["false_failures"])
        self.assertEqual(report["summary"]["valid_kills"], 9, report["summary"]["survivors"])

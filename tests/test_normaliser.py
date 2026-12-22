import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

import issue_to_case  # noqa: E402
from lab_normaliser import normaliser  # noqa: E402

PACKAGE = "src/lab_normaliser"
TESTS = json.loads((ROOT / PACKAGE / "lab_tests.json").read_text(encoding="utf-8"))["tests"]
IDS = {test["id"] for test in TESTS}
BODY = """### Name as printed

{name}

### Unit

mg/dL

### Specimen

_No response_

### Correct test

{expected}

### Why

{why}
"""


class Table(unittest.TestCase):
    def test_entries(self):
        self.assertEqual(len(IDS), len(TESTS))
        for test in TESTS:
            self.assertIn(test["quantity"], normaliser.UNITS, test["id"])
            self.assertIn(test["specimen"], {"blood", "urine"}, test["id"])
            self.assertEqual(len(test["names"]), len(set(test["names"])), test["id"])

    def test_every_listed_name_is_recognised_or_shared(self):
        """A listed name returns its test, or nothing if another test shares name, specimen and unit."""
        for test in TESTS:
            for name in test["names"]:
                for unit in normaliser.UNITS[test["quantity"]]:
                    answer = normaliser.normalise({"name": name, "unit": unit, "specimen": test["specimen"]})
                    self.assertEqual(answer, test["id"], (name, unit))


class Units(unittest.TestCase):
    def test_notations(self):
        for printed, key in {"x10^9/L": "10^9/l", "10⁹/L": "10^9/l", "G/L": "10^9/l", "g/L": "g/l", "K/uL": "10^3/µl",
                             "10^3/mmc": "10^3/µl", "mcg/dL": "µg/dl", "μg/dL": "µg/dl", "ug/L": "µg/l", "U/L": "u/l",
                             "UI/L": "iu/l", "U.I./L": "iu/l", "mUI/L": "miu/l", "µUI/mL": "µiu/ml", "uIU/mL": "µiu/ml",
                             "10*3/uL": "10^3/µl", "10e3/µL": "10^3/µl", "/mm3": "/µl", "": "", None: ""}.items():
            self.assertEqual(normaliser.unit_key(printed), key, printed)


class Reports(unittest.TestCase):
    def body(self, name="Calcio (ionizzato)", expected="abstain", why="Ionised calcium is another test."):
        return BODY.format(name=name, expected=expected, why=why)

    def test_reviewed_report_becomes_a_case(self):
        case = issue_to_case.to_case(7, self.body(), IDS)
        self.assertEqual(case, {"id": "report-7", "source": "report", "expected": None,
                                "row": {"name": "Calcio (ionizzato)", "unit": "mg/dL"},
                                "why": "Ionised calcium is another test."})

    def test_unsafe_or_unreviewed_reports_are_refused(self):
        for change in ({"expected": "calcium, I think"}, {"why": "_No response_"}, {"name": "_No response_"},
                       {"name": "Calcio 12/03/2026"}, {"why": "write to someone@example.org"}, {"name": "ID 12345678"},
                       {"name": "x" * 201}, {"name": "Calcio\u2028x"}, {"why": "it was 180 mg/dL"},
                       {"why": "<!-- hidden -->"}, {"why": "x\n\n### Correct test\n\nsodium"},
                       {"why": "call 333 123 4567"}):
            with self.assertRaises(ValueError, msg=change):
                issue_to_case.to_case(7, self.body(**change), IDS)


class Comparison(unittest.TestCase):
    """The gate in check.py, on a throwaway Git repository."""

    def setUp(self):
        self.folder = TemporaryDirectory()
        self.root = Path(self.folder.name)
        (self.root / PACKAGE).mkdir(parents=True)
        for name in (f"{PACKAGE}/normaliser.py", f"{PACKAGE}/lab_tests.json", "cases.jsonl", "check.py"):
            shutil.copy(ROOT / name, self.root / name)
        self.git("init", "-q")
        self.git("add", ".")
        self.git("-c", "user.name=t", "-c", "user.email=t@example.org", "commit", "-qm", "base")

    def tearDown(self):
        self.folder.cleanup()

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)

    def check(self):
        return subprocess.run([sys.executable, "check.py", "--against", "HEAD"], cwd=self.root, capture_output=True,
                              text=True, encoding="utf-8")

    def edit_table(self, change):
        path = self.root / PACKAGE / "lab_tests.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        change({test["id"]: test for test in data["tests"]})
        path.write_text(json.dumps(data), encoding="utf-8")

    def add_case(self, **case):
        with (self.root / "cases.jsonl").open("a", encoding="utf-8") as file:
            file.write(json.dumps({"id": "new", "source": "report", **case}) + "\n")

    def test_no_change_passes(self):
        self.assertEqual(self.check().returncode, 0)

    def test_improvement_is_shown_and_passes(self):
        self.add_case(row={"name": "Xylosodium", "unit": "mmol/L"}, expected="sodium")
        self.edit_table(lambda tests: tests["sodium"]["names"].append("xylosodium"))
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("Fixed: 1", result.stdout)

    def test_new_confusion_fails(self):
        self.edit_table(lambda tests: tests["calcium"]["names"].append("calcio ionizzato"))
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("Worse: 0", result.stdout)

    def test_missed_turning_wrong_fails(self):
        self.add_case(row={"name": "Xylosodium", "unit": "mmol/L"}, expected="sodium")
        self.edit_table(lambda tests: tests["potassium"]["names"].append("xylosodium"))
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertIn("New wrong tests: 1", result.stdout)

    def test_edited_answers_are_listed(self):
        path = self.root / "cases.jsonl"
        path.write_text(path.read_text(encoding="utf-8").split("\n", 1)[1], encoding="utf-8")
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertIn("for a maintainer to approve: seed-001", result.stdout)

    def test_a_crash_fails(self):
        path = self.root / PACKAGE / "normaliser.py"
        path.write_text(path.read_text(encoding="utf-8").replace("    unit, specimen =", "    1 / 0\n    unit, specimen ="),
                        encoding="utf-8")
        self.assertEqual(self.check().returncode, 1)


if __name__ == "__main__":
    unittest.main()

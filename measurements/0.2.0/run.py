"""Run releases 0.1.0 and 0.2.0 on the rows of this folder and write results.json."""

import collections
import json
import subprocess
import sys
import tempfile
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from check import PACKAGE, load_normaliser  # noqa: E402

VERSIONS = {"0.1.0": "v0.1.0", "0.2.0": "dd32d72"}


def upper_limit(errors, total):
    """One-sided 95% upper limit (Clopper-Pearson) by bisection."""
    low, high = errors / total, 1.0
    for _ in range(60):
        rate = (low + high) / 2
        if sum(comb(total, k) * rate**k * (1 - rate) ** (total - k) for k in range(errors + 1)) > 0.05:
            low = rate
        else:
            high = rate
    return round(high, 4)


def answers(revision, rows):
    with tempfile.TemporaryDirectory() as folder:
        for name in ("normaliser.py", "lab_tests.json"):
            shown = subprocess.run(["git", "show", f"{revision}:{PACKAGE}/{name}"], cwd=ROOT, capture_output=True, check=True)
            (Path(folder) / name).write_bytes(shown.stdout)
        module = load_normaliser(folder)
        return module.VERSION, [module.normalise(dict(row["row"])) or "abstain" for row in rows]


def kind(answer, expected):
    if answer == expected:
        return "abstained" if answer == "abstain" else "recognised"
    return "missed" if answer == "abstain" else "wrong"


rows = [json.loads(line) for line in (HERE / "rows.jsonl").read_text(encoding="utf-8").split("\n") if line]
used = [row for row in rows if row["expected"] != "excluded"]
result = {"excluded": [row["id"] for row in rows if row["expected"] == "excluded"], "versions": {}}
got = {}
for version, revision in VERSIONS.items():
    found, got[version] = answers(revision, used)
    assert found == version, (found, version)
    marks = [kind(answer, row["expected"]) for answer, row in zip(got[version], used)]
    groups = {"all": lambda row: True}
    for value in ("typical", "hard"):
        groups[value] = lambda row, value=value: row["group"] == value
    for value in ("it", "en"):
        groups[value] = lambda row, value=value: row["row"]["language"] == value
    table = {}
    for name, pick in groups.items():
        chosen = [(row, mark) for row, mark in zip(used, marks) if pick(row)]
        count = collections.Counter(mark for _, mark in chosen)
        known = sum(row["expected"] != "abstain" for row, _ in chosen)
        table[name] = {"rows": len(chosen), "wrong_test": count["wrong"], "in_table": known,
                       "recognised": count["recognised"], "missed": count["missed"],
                       "should_abstain": len(chosen) - known, "abstained": count["abstained"]}
    table["wrong_test_upper_95"] = upper_limit(table["all"]["wrong_test"], len(used))
    table["errors"] = [{"id": row["id"], "row": row["row"], "expected": row["expected"], "answer": answer, "kind": mark}
                       for row, answer, mark in zip(used, got[version], marks) if mark in ("wrong", "missed")]
    result["versions"][version] = table
result["different"] = [{"id": row["id"], "row": row["row"], "expected": row["expected"], "0.1.0": old, "0.2.0": new}
                       for row, old, new in zip(used, got["0.1.0"], got["0.2.0"]) if old != new]
(HERE / "results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
sys.stdout.reconfigure(encoding="utf-8")
print(json.dumps(result, ensure_ascii=False, indent=1))

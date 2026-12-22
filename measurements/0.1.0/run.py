"""Run the installed or checked-out normaliser on the rows of this folder and write results.json."""

import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "src"))

from lab_normaliser import __version__, normalise  # noqa: E402


def upper_limit(errors, total):
    """One-sided 95% upper limit (Clopper-Pearson) by bisection."""
    from math import comb
    low, high = errors / total, 1.0
    for _ in range(60):
        rate = (low + high) / 2
        if sum(comb(total, k) * rate**k * (1 - rate) ** (total - k) for k in range(errors + 1)) > 0.05:
            low = rate
        else:
            high = rate
    return high


def summary(items):
    count = collections.Counter(kind for _, kind, _ in items)
    known = sum(row["expected"] != "abstain" for row, _, _ in items)
    return {"rows": len(items), "wrong_test": count["wrong"], "in_table": known,
            "recognised": count["recognised"], "missed": count["missed"],
            "should_abstain": len(items) - known, "abstained": count["abstained"]}


rows = [json.loads(line) for line in (HERE / "rows.jsonl").read_text(encoding="utf-8").split("\n") if line]
items = []
for row in rows:
    if row["expected"] == "excluded":
        continue
    answer, expected = normalise(row["row"]) or "abstain", row["expected"]
    kind = ("abstained" if answer == "abstain" else "recognised") if answer == expected else (
        "missed" if answer == "abstain" else "wrong")
    items.append((row, kind, answer))
result = {"version": __version__, "excluded": [row["id"] for row in rows if row["expected"] == "excluded"],
          "all": summary(items)}
result["wrong_test_upper_95"] = round(upper_limit(result["all"]["wrong_test"], len(items)), 4)
for key, pick in (("language", lambda row: row["row"]["language"]), ("group", lambda row: row["group"])):
    for value in sorted({pick(row) for row, _, _ in items}):
        result[f"{key}={value}"] = summary([item for item in items if pick(item[0]) == value])
result["errors"] = [{"id": row["id"], "row": row["row"], "expected": row["expected"], "answer": answer, "kind": kind}
                    for row, kind, answer in items if kind in ("wrong", "missed")]
(HERE / "results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print(json.dumps({k: v for k, v in result.items() if k != "errors"}, indent=1))
for error in result["errors"]:
    print(error["kind"], error["id"], json.dumps(error["row"], ensure_ascii=False), "expected", error["expected"], "got", error["answer"])

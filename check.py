"""Score the normaliser on every case, or compare it with an earlier version.

    python check.py                      results of the working copy
    python check.py --against v0.1.0     what changed since a Git revision
"""

import argparse
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PACKAGE = "src/lab_normaliser"
SOURCES = {"seed", "report", "independent"}


def load_normaliser(folder):
    spec = importlib.util.spec_from_file_location(f"normaliser_{abs(hash(str(folder)))}", Path(folder) / "normaliser.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_cases(text):
    cases = [json.loads(line) for line in text.split("\n") if line.strip()]
    return {case["id"]: case for case in cases}, len(cases)


def problems(cases, count, ids):
    """Mistakes in the cases themselves."""
    found = [] if len(cases) == count else ["two cases have the same id"]
    rows = {}
    for case in cases.values():
        if set(case) - {"id", "source", "row", "expected", "why"} or not {"id", "source", "row", "expected"} <= set(case):
            found.append(f"{case['id']}: wrong fields")
            continue
        if set(case["row"]) - {"name", "unit", "specimen", "section", "language"} or not case["row"].get("name"):
            found.append(f"{case['id']}: wrong row fields")
        if not re.fullmatch(r"[a-z]{2}", case["row"].get("language", "en")):
            found.append(f"{case['id']}: language must be a two-letter code")
        if case["source"] not in SOURCES:
            found.append(f"{case['id']}: unknown source")
        if case["expected"] is not None and case["expected"] not in ids:
            found.append(f"{case['id']}: {case['expected']} is not in lab_tests.json")
        if case["expected"] is None and not case.get("why"):
            found.append(f"{case['id']}: say why the right answer is to abstain")
        twin = rows.setdefault(json.dumps(case["row"], sort_keys=True), case["id"])
        if twin != case["id"]:
            found.append(f"{case['id']}: same row as {twin}")
    return found


def outcome(expected, answer):
    if answer == expected:
        return "right"
    return "missed" if answer is None else "wrong"  # wrong: the row would join another test


def run(module, cases):
    results = {}
    for key, case in cases.items():
        try:
            answer = module.normalise(dict(case["row"]))
        except Exception as error:  # a crash is reported as such, never as an abstention
            results[key] = ("error", type(error).__name__)
            continue
        results[key] = (outcome(case["expected"], answer), answer)
    return results


def tally(cases, results):
    lines = ["| Language | Cases | Right | Missed | Wrong test | Errors |",
             "| --- | ---: | ---: | ---: | ---: | ---: |"]
    languages = sorted({case["row"].get("language") or "unknown" for case in cases.values()})
    for language in [*languages, "all"]:
        chosen = [results[key][0] for key, case in cases.items()
                  if language in ("all", case["row"].get("language") or "unknown")]
        lines.append(f"| {language} | {len(chosen)} | " + " | ".join(
            str(chosen.count(kind)) for kind in ("right", "missed", "wrong", "error")) + " |")
    return "\n".join(lines)


def show(cases, results, keys):
    for key in keys:
        case, (kind, answer) = cases[key], results[key]
        row = json.dumps(case["row"], ensure_ascii=False).replace("`", "'")  # inline code: no mentions or links
        print(f"- `{key}` `{row}`: "
              f"expected {case['expected'] or 'abstain'}, got {answer or 'abstain'} ({kind})")


def at_revision(revision, name):
    shown = subprocess.run(["git", "show", f"{revision}:./{name}"], cwd=ROOT, capture_output=True)
    if shown.returncode:
        sys.exit(f"Cannot read {name} at {revision}: {shown.stderr.decode(errors='replace').strip()}")
    return shown.stdout


def compare(cases, results, revision):
    with tempfile.TemporaryDirectory() as folder:
        for name in ("normaliser.py", "lab_tests.json"):
            (Path(folder) / name).write_bytes(at_revision(revision, f"{PACKAGE}/{name}"))
        before = run(load_normaliser(folder), cases)
    old_cases, _ = read_cases(at_revision(revision, "cases.jsonl").decode("utf-8"))
    edited = [key for key, case in old_cases.items() if cases.get(key) != case]
    fixed = [key for key in cases if before[key][0] != "right" and results[key][0] == "right"]
    worse = [key for key in cases if before[key][0] == "right" and results[key][0] != "right"]
    mixed = [key for key in cases if before[key][0] != "right" and results[key][0] == "wrong"
             and results[key] != before[key]]
    print(f"\n## Compared with {revision}\n\nNew cases: {len(cases.keys() - old_cases.keys())}")
    for title, keys in (("Fixed", fixed), ("Worse", worse), ("New wrong tests", mixed)):
        print(f"\n{title}: {len(keys)}")
        show(cases, results, keys)
    if edited:
        print(f"\nExisting cases edited or removed, for a maintainer to approve: {', '.join(edited)}")
    return bool(worse or mixed or edited)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--against", metavar="REVISION")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    cases, count = read_cases((ROOT / "cases.jsonl").read_text(encoding="utf-8"))
    ids = {test["id"] for test in json.loads((ROOT / PACKAGE / "lab_tests.json").read_text(encoding="utf-8"))["tests"]}
    mistakes = problems(cases, count, ids)
    if mistakes:
        print("\n".join(mistakes))
        return 1
    module = load_normaliser(ROOT / PACKAGE)
    results = run(module, cases)
    print(f"Normaliser {module.VERSION}\n\n{tally(cases, results)}")
    failing = [key for key in cases if results[key][0] != "right"]
    if failing:
        print("\nNot right yet:")
        show(cases, results, failing)
    crashed = any(kind == "error" for kind, _ in results.values())
    return int((args.against and compare(cases, results, args.against)) or crashed)


if __name__ == "__main__":
    sys.exit(main())

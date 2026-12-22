"""Turn a reviewed "Wrong or missing test" issue into a line of cases.jsonl.

    python issue_to_case.py --number 12 --body issue.md --write
"""

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ROW = {"Name as printed": "name", "Unit": "unit", "Specimen": "specimen", "Section title": "section",
       "Language": "language"}
OTHER_FIELDS = {"Recognised as", "Version", "Correct test", "Why", "Privacy"}
# A safety net only: a person's name cannot be recognised by a rule, so a maintainer reads every report.
PERSONAL = {
    "an email address": r"\S+@\S+\.\S+",
    "a date": r"\b\d{1,4}[/.-]\d{1,2}[/.-]\d{2,4}\b",
    "a long number": r"(?:\d[ .-]?){6,}",
    "a result": r"\d\s*(?:[µumnp]?g|[mµnp]?mol|[µm]?i?u|%)\s*(?:/|$)",
    "a link": r"https?://",
}


def fields(body):
    """The answers of a GitHub issue form, by label."""
    if "<!--" in body:
        raise ValueError("the issue contains a hidden comment")
    parts = re.split(r"^### +(.+?) *$", body.replace("\r\n", "\n"), flags=re.M)
    labels = parts[1::2]
    if len(set(labels)) != len(labels) or not set(labels) <= ROW.keys() | OTHER_FIELDS:
        raise ValueError("the issue has repeated or unexpected headings")
    answers = {label: text.strip() for label, text in zip(labels, parts[2::2])}
    return {label: "" if text == "_No response_" else text for label, text in answers.items()}


def to_case(number, body, ids):
    answers = fields(body)
    row = {key: answers[label] for label, key in ROW.items() if answers.get(label)}
    if not row.get("name"):
        raise ValueError("the printed name is missing")
    expected, why = answers.get("Correct test", ""), answers.get("Why", "")
    if expected != "abstain" and expected not in ids:
        raise ValueError('"Correct test" must be an ID of lab_tests.json or "abstain": edit the issue first')
    if expected == "abstain" and not why:
        raise ValueError('"Why" is needed when the right answer is to abstain')
    if not re.fullmatch(r"[a-z]{2}", row.get("language", "en")):
        raise ValueError('"Language" must be a two-letter code such as "it"')
    for label, text in answers.items():
        if label == "Privacy":
            continue
        if len(text) > 200 or len(text.splitlines()) > 1 or not text.isprintable():
            raise ValueError("every answer must be one line of at most 200 characters")
        for kind, pattern in PERSONAL.items():
            if label not in ("Unit", "Version") and re.search(pattern, text, re.I):
                raise ValueError(f"an answer looks like it contains {kind}")
    case = {"id": f"report-{number}", "source": "report", "row": row,
            "expected": None if expected == "abstain" else expected}
    return case | ({"why": why} if why else {})


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--number", type=int, required=True)
    parser.add_argument("--body", type=Path, required=True)
    parser.add_argument("--write", action="store_true", help="add the case to cases.jsonl")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    ids = {test["id"] for test in json.loads((ROOT / "src/lab_normaliser/lab_tests.json").read_text(encoding="utf-8"))["tests"]}
    path = ROOT / "cases.jsonl"
    existing = [json.loads(line) for line in path.read_text(encoding="utf-8").split("\n") if line.strip()]
    try:
        case = to_case(args.number, args.body.read_text(encoding="utf-8"), ids)
        for other in existing:
            if other["id"] == case["id"] or other["row"] == case["row"]:
                raise ValueError(f"already covered by {other['id']}")
    except ValueError as error:
        print(f"No case created: {error}.")
        return 1
    line = json.dumps(case, ensure_ascii=False)
    if args.write:
        with path.open("a", encoding="utf-8", newline="\n") as file:
            file.write(line + "\n")
    print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())

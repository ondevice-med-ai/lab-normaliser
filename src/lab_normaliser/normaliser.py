"""Recognise which lab test a printed row reports, or abstain. No model and no network."""

import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

VERSION = "0.2.0"

# Kinds of quantity and the units that express them, after unit_key().
UNITS = {
    "concentration": {"g/dl", "g/l", "g/100ml", "mg/dl", "mg/l", "mg/ml", "µg/dl", "µg/l", "µg/ml", "ng/dl", "ng/l",
                      "ng/ml", "pg/ml", "mol/l", "mmol/l", "µmol/l", "nmol/l", "pmol/l", "meq/l"},
    "phosphate": {"mg/dl", "mg/l", "mmol/l", "meq/l"},  # "P" in ng/mL or nmol/L is progesterone
    "enzyme activity": {"u/l", "iu/l", "mu/ml", "miu/ml", "µkat/l"},
    "hormone activity": {"miu/l", "µiu/ml", "miu/ml", "mu/l", "µu/ml"},
    "count": {"10^3/µl", "10^6/µl", "10^9/l", "10^12/l", "/µl"},
    "count per field": {"/hpf", "/campo"},
    "percentage": {"%"},
    "volume fraction": {"%", "l/l"},
    "hba1c": {"%", "mmol/mol"},
    "25-oh vitamin d": {"ng/ml", "µg/l", "nmol/l"},  # 1,25-OH vitamin D is printed in pg/mL or pmol/L
    "cell volume": {"fl"},
    "cell mass": {"pg"},
    "time": {"s", "sec", "sec.", "secondi", "seconds", "secondes", "seg"},
    "sedimentation": {"mm/h", "mm/1h", "mm/hr", "mm/ora", "mm/1ora", "mm"},
    "filtration": {"ml/min/1.73m2", "ml/min/1.73m^2"},  # mL/min alone is not adjusted for body size
    "ratio": {"", "ratio", "inr"},
    "no unit": {""},
}

URINE = re.compile(r"\b(urin\w*|orina\w*|sediment[oi]?|\w+uri[ae]|ecbu|bandelettes?|dipsticks?|tiras? reactivas?)\b")
BLOOD = re.compile(r"\b(blood|sangue|sang|sangre|serum|siero|serique|suero|plasma\w*|ha?ematolog\w*|ematologi\w*"
                   r"|emocromo\w*|hemogram\w*|cbc|coagul\w*)\b")
# Sections that are nearly always about blood, unless the row itself says otherwise.
USUALLY_BLOOD = re.compile(r"\b(chimica clinica|clinical chemistry|biochimica|biochemistry|biochimie|bioquimica)\b")
# Specimens, timed collections and load tests that the table does not cover.
OTHER = re.compile(r"\b(stool\w*|feci|fa?ecal\w*|selles|heces|liquor|csf|cerebrospinal|saliva\w*|semen|sperma"
                   r"|pleuric\w*|pleural|ascit\w*|sinovial\w*|synovial|capillar\w*|capilar\w*|arterial\w*|arterios\w*"
                   r"|arteriel\w*|24 ?(?:h|hr|hrs|ore|hours?|heures?|horas?)|carico|tolerance|ogtt|hgpo|sobrecarga"
                   r"|charge orale)\b")
STRIP = re.compile(r"\b(dipsticks?|bandelettes?|tiras? reactivas?|multistix|combur\w*|urine stick|test strip)\b")
PHYSICAL_CHEMICAL = re.compile(r"\bchimico fisico\b")  # may be a strip or a measurement
# "U-Creatinine", "Creatinine (U)": the letter is the specimen. A letter elsewhere, as in "Hb S", is not.
MARK = re.compile(r"^\s*([bspu])\s*-\s*(?=\w)|\(\s*([bspu])\s*\)", re.I)
# Words that name the specimen and can be dropped once the specimen is known.
SPECIMEN_WORDS = {"serum", "siero", "suero", "serique", "plasma", "blood", "sangue", "sang", "sangre", "urine",
                  "urina", "urinario", "urinaria", "urinary", "urines", "orina"}

# Standards that name the calibration, not another test: "HbA1c (IFCC)".
IGNORED_WORDS = SPECIMEN_WORDS | {"ifcc", "ngsp", "dcct"}
# Methods that make a different test, and the tests they concern.
METHODS = {
    "ldl": {"ldl-direct": re.compile(r"\bdir(?:ett|ect)\w*"),
            "ldl-calc": re.compile(r"\b(?:calc|calcolat\w*|calculat\w*|calculad\w*|calcule\w*|friedewald|sampson|martin)\b")},
    "egfr": {"egfr-ckd-epi": re.compile(r"\bckd ?epi\b"), "egfr-mdrd": re.compile(r"\bmdrd\b")},
}


def fold(text):
    decomposed = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in decomposed if not unicodedata.combining(c)).casefold()


def name_key(text):
    """A printed name without accents, case, punctuation or dots inside acronyms."""
    text = re.sub(r"[-_]", " ", fold(text)).replace("++", " ionised")  # "Ca++" is not total calcium
    text = re.sub(r"(?<=\w)([%#])", r" \1", text)  # "NEUT%"
    text = re.sub(r"\b(?:[^\W\d_]\.\s*)+[^\W\d_]\b\.?", lambda m: re.sub(r"[.\s]", "", m.group(0)), text)
    return " ".join("".join(c for c in text if c.isalnum() or c in "%/#" or c.isspace()).split())


def unit_key(text):
    """A printed unit with differences of notation removed. Case matters only for G/L and T/L."""
    text = (text or "").strip()
    giga = re.fullmatch(r"([GT])\s*/\s*[lL]", text)
    if giga:
        return "10^9/l" if giga.group(1) == "G" else "10^12/l"
    text = re.sub(r"10\s*([⁰¹²³⁴⁵⁶⁷⁸⁹]+)", lambda m: "10^" + unicodedata.normalize("NFKC", m.group(1)), text)
    text = re.sub(r"\s+", "", unicodedata.normalize("NFKC", text).casefold()).replace("μ", "µ").replace(",", ".")
    text = re.sub(r"10(?:\*\*|\*|e)(?=\d)", "10^", text)
    text = re.sub(r"^[x×*](?=10\^)", "", text)
    text = re.sub(r"(?<![a-z])mc(?=[gl](?![a-z]))", "µ", text)
    text = re.sub(r"(?<![a-z])u(?=(?:l|g|mol|iu|ui|u|kat)(?![a-z]))", "µ", text)
    text = re.sub(r"(?<![a-z])u\.i\.?(?![a-z])", "ui", text)
    text = re.sub(r"(?<![a-z])([mµ]?)ui(?![a-z])", r"\1iu", text)
    text = re.sub(r"(?<![a-z])(?:mm\^?3|mmc)(?![0-9a-z])", "µl", text)
    text = re.sub(r"^(?:cells?|cellules|cellule|celulas)(?=/)", "", text)
    if text in {"percent", "percento", "pourcent", "porcentaje"}:
        return "%"
    return {"k/µl": "10^3/µl", "m/µl": "10^6/µl"}.get(text, text)


def specimen_of(row):
    """"blood", "urine", "other" or None when nothing says it. Contradictions count as "other"."""
    texts = {field: fold(row.get(field)).replace("-", " ") for field in ("specimen", "section", "name")}
    kinds = {kind for text in texts.values()
             for kind, words in (("blood", BLOOD), ("urine", URINE), ("other", OTHER)) if words.search(text)}
    if texts["name"] and not BLOOD.search(texts["specimen"] + " " + texts["section"]) and any(
            test["specimen"] == "urine" for test in table().get(name_key(row["name"]), {}).values()):
        kinds.discard("blood")  # "Blood" and "Red blood cells" are also urine tests
    for mark in MARK.finditer(row.get("name") or ""):
        kinds.add("urine" if (mark.group(1) or mark.group(2)).lower() == "u" else "blood")
    if texts["specimen"].strip() and not any(words.search(texts["specimen"]) for words in (BLOOD, URINE)):
        return "other"
    if kinds:
        return kinds.pop() if len(kinds) == 1 else "other"
    return "blood" if USUALLY_BLOOD.search(texts["section"]) else None


@lru_cache(maxsize=None)
def table():
    tests = json.loads(Path(__file__).with_name("lab_tests.json").read_text(encoding="utf-8"))["tests"]
    names = {}
    for test in tests:
        for name in test["names"]:
            names.setdefault(name_key(name), {})[test["id"]] = test
    return names


def known(text):
    """The tests a piece of text can name."""
    words = name_key(text).split()
    forms = (words, [w for w in words if w not in IGNORED_WORDS])
    for form in forms:
        found = table().get(" ".join(form))
        if found:
            return found
    return {}


def named_tests(printed):
    """The tests a printed name can mean. Every part of the name must be understood."""
    printed = MARK.sub(" ", printed or "").strip()
    found = known(printed)
    if found:
        return found
    if "," in printed:  # "Cholesterol, HDL"
        head, tail = printed.split(",", 1)
        found = known(f"{tail} {head}")
        if found:
            return found
    # "AST (GOT)", "GOT/AST": several names of one test. A part that is not understood, as in
    # "Calcium (ionised)", may change the test, so nothing is guessed.
    parts = [part for part in re.split(r"[()\[\]/]", printed) if name_key(part)]
    parts = [part for part in parts if not set(name_key(part).split()) <= IGNORED_WORDS]
    if not parts:
        return {}
    sets = [known(part) for part in parts]
    shared = set(sets[0]).intersection(*sets[1:])
    return {key: sets[0][key] for key in shared}


def section_tests(row):
    """The tests meant when the section completes the name: "PSA" under "PSA libre". None when it does not."""
    name, section = name_key(row.get("name")).split(), name_key(row.get("section")).split()
    extra = [word for word in section if word not in name and word not in SPECIMEN_WORDS]
    return known(row["section"]) if name and extra and set(name) <= set(section) else None


def method_ignored(test_id, row):
    """True when the section prints a method that the recognised test does not have: "LDL" under "Metodo diretto"."""
    section = name_key(row.get("section"))
    return any(pattern.search(section) and test_id != key
               for family, methods in METHODS.items() if test_id == family or test_id in methods
               for key, pattern in methods.items())


def normalise(row):
    """The ID of the test in lab_tests.json, or None.

    ``row`` has ``name`` and, when printed, ``unit``, ``specimen``, ``section`` and ``language``.
    """
    unit, specimen = unit_key(row.get("unit")), specimen_of(row)
    tests = section_tests(row)
    if tests is None:
        tests = named_tests(row.get("name"))
    context = " ".join(fold(row.get(field)).replace("-", " ") for field in ("name", "specimen", "section"))
    strip = bool(STRIP.search(context))
    matches = []
    for test in tests.values():
        on_strip = test["id"].endswith("-strip")
        fits = unit in UNITS[test["quantity"]] or (on_strip and strip and unit in UNITS["concentration"])
        measured = test["specimen"] == "urine" and test["quantity"] == "concentration"
        if measured and (strip or PHYSICAL_CHEMICAL.search(context)):
            fits = False
        if fits and specimen in (None, test["specimen"]):
            matches.append(test)
    if len(matches) != 1:
        return None
    if specimen is None:
        # Blood is assumed, except for urine tests and for bare counts, which urine sediment uses too.
        shared = any(test["specimen"] == "urine" for test in tests.values())
        if matches[0]["specimen"] == "urine" or (shared and unit == "/µl"):
            return None
    return None if method_ignored(matches[0]["id"], row) else matches[0]["id"]

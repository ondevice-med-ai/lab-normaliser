# lab-normaliser

Laboratories print the same test under different names: "Glicemia", "Glucosio" and "Blood glucose". This package recognises them. The repository also holds the **cases** it must get right and a **check** that shows whether a change makes it better.

The [OnDevice Med AI](https://github.com/ondevice-med-ai) app installs this package directly. There is no second copy of the code. The package does not read reports: it receives rows that have already been read.

The worst mistake is confusing two different tests, because their values would end up in the same trend. When a row is not clear, the normaliser abstains.

It runs on any computer with Python 3.12 or later. It uses no model, network or other packages.

```python
from lab_normaliser import normalise

normalise({"name": "Glicemia", "unit": "mg/dL"})           # "glucose"
normalise({"name": "Calcio (ionizzato)", "unit": "mmol/L"})  # None: it abstains
```

`python check.py` shows the results on every case.

## What counts as the same test

Two rows are the same test when all of these match:

| | Same test | Different tests |
| --- | --- | --- |
| **Substance and form** | Glucosio, Glicemia | Free and total PSA |
| **Specimen and collection** | Serum and plasma | Blood and urine, spot and 24-hour urine |
| **Kind of quantity** | Glucose in mg/dL and mmol/L | Neutrophils as a percentage and as a count |
| **Method, when printed and relevant** | | Direct and calculated LDL |

## Report a problem

Open a **Wrong or missing test** issue. Write only the printed name, unit, specimen and section title. Never add results, dates, names or a picture of the report.

A maintainer checks the report and the right answer. The `accepted` label then prepares the new case, and the maintainer opens a pull request with it.

## Improve it

1. Add a line to `cases.jsonl` for the problem, with `"source": "report"` or `"independent"`. Add a similar row that must **not** match, too.
2. Change `src/lab_normaliser/lab_tests.json` (names) or `src/lab_normaliser/normaliser.py` (rules).
3. Run `python -m unittest discover tests` and `python check.py --against origin/main`.

The comparison lists what is fixed and what is worse. It fails if a case breaks, if two tests are newly confused, or if an existing case is edited or removed. If an old answer was wrong, explain why and a maintainer decides.

## From a change to the app

1. A pull request shows what it fixes. The automatic check must pass.
2. The maintainer reviews it, tries it and merges it. The app does **not** change yet.
3. The maintainer publishes a numbered release after measuring it on new, unseen rows.
4. The app names the exact release and its fingerprint (commit). Updating it is a separate, tested change in the app.

So a merge, or a change still under discussion, can never reach patients by itself. If a release has a problem, the app goes back to the previous one.

## What the numbers mean

On 90 invented rows it had never seen, version 0.2.0 confused no test, recognised 74% of those in its table and abstained on the rest. Version 0.1.0 did almost the same on those rows. See the [full results and limits](measurements/0.2.0/RESULTS.md). They do not estimate accuracy on real reports.

The cases in `cases.jsonl` are a safety net, not a measurement. The `seed` cases were written by people who knew the rules, and `report` cases exist because something went wrong.

For a fairer measure we need `independent` cases: rows written by someone who has not looked at `src/lab_normaliser/lab_tests.json`, sent before checking the result. These are especially welcome.

## How it decides

- The **name**, **unit**, **specimen** and **section** must agree. If they contradict each other, it abstains.
- A **method** printed only in the section title, as with "LDL" under "Direct method", is never dropped: it abstains.
- It does not correct **typing errors**. One letter can separate two real tests, such as homocysteine and homocystine.
- If nothing says the specimen, it assumes **blood**. It abstains when the same name and unit are also used for urine, as with glucose.
- It does not cover 24-hour collections, load tests, capillary or arterial blood, or other fluids, so it abstains.

## Install

```sh
pip install "lab-normaliser @ git+https://github.com/ondevice-med-ai/lab-normaliser@v0.2.0"
```

## Limits

- The table covers common blood and urine tests. Names are mostly English, Italian, French and Spanish; the seed cases cover only English and Italian.
- **No clinician has reviewed the table yet.** Open questions are glucose in serum, plasma and capillary blood, fasting glucose, hormones and tumour markers measured with different methods. Clinicians can answer in an issue, without writing code.
- Recognising a test does not make two values comparable. That also depends on the laboratory and the method.

## Contact

Questions or ideas: [matteo.lai.97@gmail.com](mailto:matteo.lai.97@gmail.com). For errors and proposals, please open an issue, so that others can see it. **Never send patient data**, by email or in an issue.

---

This is research, not a medical device. The shared [rules](https://github.com/ondevice-med-ai/methodology/blob/main/RULES.md) apply. Code is under [Apache-2.0](LICENSE), the table, cases and text under [CC BY 4.0](LICENSES/CC-BY-4.0.txt).

# Agent instructions

Read [README.md](README.md) first.

- Every change to `src/lab_normaliser/lab_tests.json` or `src/lab_normaliser/normaliser.py` needs new cases, including one that must not match.
- Run `python -m unittest discover tests` and `python check.py --against origin/main`, and report the full result.
- Never edit or remove an existing case, `check.py` or a workflow to make the check pass. If its answer looks wrong, open an issue.
- When in doubt, abstain. A missed test is better than a wrong one.
- Do not decide clinical questions. Leave them open for a clinician.
- Do not add codes or names copied from LOINC or other licensed vocabularies.
- Never add results, dates, names or text copied from a real report beyond the name, unit, specimen and section title of a test.

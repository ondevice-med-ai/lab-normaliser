# Version 0.1.0 on unseen rows

Measured once on 22 December 2026, following [PLAN.md](PLAN.md). Rows and answers were locked before the run.

| | Rows | Wrong test | Recognised, of those in the table | Correct abstentions |
| --- | ---: | ---: | ---: | ---: |
| **All** | 99 | **0** | 51 of 69 (74%) | 30 of 30 |
| Typical | 50 | 0 | 43 of 50 (86%) | none expected |
| Difficult | 49 | 0 | 8 of 19 (42%) | 30 of 30 |
| Italian | 50 | 0 | 23 of 32 (72%) | 18 of 18 |
| English | 49 | 0 | 28 of 37 (76%) | 12 of 12 |

**It confused no test, and missed about one in four.** With no wrong test in 99 rows, the true rate for rows like these could still be up to 3.0% (95% upper limit).

## What it missed

- **Typing errors (5):** "TRIGLICERDI", "FOSFATASI ALCLINA (ALP)", "Alkaline Phospatase", "Bilirubin, Dirct", "Hemoglobn A1c".
- **Names not in the table (6):** "Potassiemia", "PCV", "P", "TP" in g/dL, "LDL-C (Calculated)", "Alanine Transaminase (ALT)".
- **Two names or extra words (5):** "Azotemia (Urea)", "Tempo di Protrombina (INR)", "Emoglobina Glicata (HbA1c) IFCC", "Emoglobina Glicosilata (Hb1Ac)", "VES (1a ora)".
- **Unit not in the table (1):** "S-LDH" in mU/mL.
- **Clinical choice (1):** "Glucose, Fasting". The annotators matched it to glucose; the package has no rule for fasting yet.

Every row is in [results.json](results.json) and [rows.jsonl](rows.jsonl).

## Limits

- The rows were invented by an AI model and answered by two others. They agreed on 99 of 100, but may share the same mistakes. No clinician has checked the answers.
- `row-088`, "CA" in mg/dL without a specimen, was left out: one annotator chose calcium, the other abstained, and nobody with clinical knowledge could settle it.
- The author and one annotator were AI models that had reviewed the code in earlier, separate sessions.
- The numbers do not estimate results on real reports.

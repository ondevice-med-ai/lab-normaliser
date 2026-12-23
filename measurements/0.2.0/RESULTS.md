# Versions 0.1.0 and 0.2.0 on the same unseen rows

Measured once on 23 December 2026, following [PLAN.md](PLAN.md). Rows and answers were locked before the run.

| | Rows | Wrong test: 0.1.0 | Wrong test: 0.2.0 | Recognised: 0.1.0 | Recognised: 0.2.0 | Correct abstentions, both |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **All** | 90 | **0** | **0** | 36 of 50 (72%) | 37 of 50 (74%) | 40 of 40 |
| Typical | 41 | 0 | 0 | 31 of 40 | 32 of 40 | 1 of 1 |
| Difficult | 49 | 0 | 0 | 5 of 10 | 5 of 10 | 39 of 39 |
| Italian | 47 | 0 | 0 | 21 of 27 | 22 of 27 | 20 of 20 |
| English | 43 | 0 | 0 | 15 of 23 | 15 of 23 | 20 of 20 |

**Neither version confused a test, and 0.2.0 recognises hardly more than 0.1.0.** The versions differ on one row, "VES (1a ora)". The same name, with another unit, was among the rows of the first measurement, so even this gain is not evidence of a general improvement. With no wrong test in 90 rows, the true rate for rows like these could still be up to 3.3% (95% upper limit).

The reason to use 0.2.0 is a confusion found by reading the code, which no row here contains: 0.1.0 ignored a method printed only in the section title, so direct and calculated LDL could become the same test.

## What 0.2.0 missed

- **Extra words or two names (7):** "HGB - Emoglobina", "S-Creatinina (enzimatica)", "Tempo di Protrombina (PT) - INR", "PT / INR", "Neutrophils (Abs)", "Iron, Total", "ESR (Westergren)".
- **Abbreviations not in the table (2):** "PT" in g/dL, "T. Bili".
- **Typing errors (2):** "Creatnine", "Hemaglobin". It does not correct them on purpose.
- **Unit (1):** "/campo (400x)".
- **Clinical choice (1):** "Glucose, Fasting", still open.

**What this teaches:** adding missed names one by one helps little, because the next report words them differently. The next version should recognise harmless extra words as a group.

Every row is in [results.json](results.json) and [rows.jsonl](rows.jsonl).

## Limits

- Of 140 rows written, 39 were dropped because their name and unit were already known, and 9 were not needed. The typical groups have 23 and 19 rows instead of 25. The percentages cannot be compared directly with those of the first measurement.
- The rows were invented by an AI model and answered by two others. They agreed on 90 of 92, but may share the same mistakes. No clinician has checked the answers.
- The two disagreements were left out, because nobody with clinical knowledge could settle them: `row-052` ("25-OH-D3") and `row-083` ("Sodium (Na)" without a specimen).
- The author and one annotator were AI models that had reviewed this project in earlier, separate sessions.
- The numbers do not estimate results on real reports.

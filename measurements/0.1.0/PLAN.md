# Measurement of version 0.1.0 on unseen rows

Written on 22 December 2026, before any row existed.

**Question:** how often does version 0.1.0 confuse, miss or correctly refuse lab tests in rows that nobody used to build it?

1. **Freeze.** The code and table are fixed in the commit that adds this plan.
2. **Rows.** An AI model writes 100 invented rows, 50 Italian and 50 English. In each language 25 are typical of a report and 25 are difficult. It does not see this repository.
3. **Answers.** Two other AI models, from different makers, choose the right test or "abstain" for every row. They see only the list of tests and the rules in the README, not the names, the code, the writer's notes or each other's answers.
4. **Disagreements** are settled by a person before the normaliser is run. Rows that cannot be settled are left out and counted.
5. **Run once.** Every result is published, including errors.

**Main result:** rows given a wrong test, out of all rows, with the 95% upper limit. **Also:** tests missed among those in the table, correct abstentions, and the same numbers by language and difficulty. Agreement between the two annotators is reported too.

No pass mark is set. This first measurement describes version 0.1.0 and becomes the reference for the next one.

**Afterwards** the rows join `cases.jsonl` and no longer count as unseen. The next version is measured on new rows, together with 0.1.0 on the same rows.

**Limits:** the rows are invented by an AI model, not taken from real reports, and no clinician has written the answers. The size can show frequent errors, not rare ones.

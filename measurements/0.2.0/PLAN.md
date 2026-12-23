# Measurement of versions 0.1.0 and 0.2.0 on the same unseen rows

Written on 23 December 2026, before any row existed.

**Questions:** how often does version 0.2.0 confuse, miss or correctly refuse lab tests in rows that nobody used to build it? Is it better than 0.1.0 on the same rows?

1. **Freeze.** Version 0.2.0 is the code and table in commit `dd32d72`. Version 0.1.0 is its release.
2. **Rows.** An AI model writes 140 invented rows, 70 Italian and 70 English. In each language 35 are typical of a report and 35 are difficult. It sees neither this repository nor the earlier rows.
3. **Selection.** A row is dropped if a row with the same name and unit, ignoring capitals and spaces, is already in `cases.jsonl` or comes earlier in the list. The first 25 left in each of the four groups are kept, or all of them if fewer remain.
4. **Answers.** Two other AI models, from different makers, choose the right test or "abstain" for every row. They see only the list of tests and the rules in the README, not the names, the code, the writer's notes or each other's answers.
5. **Disagreements** are settled by a person before either version is run. Rows that cannot be settled are left out and counted.
6. **Run once.** Both versions run on every row. Every result is published, including errors.

**Main result:** rows given a wrong test by 0.2.0, out of all rows, with the 95% upper limit. **Also:** the same number for 0.1.0, tests recognised among those in the table, correct abstentions, and the rows on which the two versions differ.

**Release.** The maintainer decides after reading every wrong test. If the code or table changes because of these rows, the changed version cannot use this measurement as its own.

**Afterwards** the rows join `cases.jsonl` and no longer count as unseen.

**Limits:** the rows are invented by an AI model, not taken from real reports, and no clinician has written the answers. Dropping rows already known removes some of the plainest names, so the percentages cannot be compared directly with those of the first measurement. The size can show frequent errors, not rare ones.

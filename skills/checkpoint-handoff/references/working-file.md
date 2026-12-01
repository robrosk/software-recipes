# Working file example

Read this the first time you write a working file. The shape matches design-the-system's working file: a Decided section and an Open section. The only additions are the goal line and the Files list at the top, because a run that is not an interview needs to say what done is and where the work lives.

## Example

```
# Working: csv-export

Goal: `pytest tests/export` passes and `make check` is green on branch csv-export.
Resumed 2026-12-02: goal is the export tests and make check green; next is S5 (missing keys); ruled out whole-file buffering and DictWriter. Gap: S5 does not say whether an empty cell or a null marker; added to Open.

Files:
- src/export/csv.py: the writer being built
- tests/export/test_csv.py: the tests that define done
- docs/design/export.md: INV-4 (no row is written twice) and the Patterns table

## Decided
- [S1] Base is main at 3f2c1a0; `make check` passes on it.
- [S2] Writer streams rows; whole-file buffering ruled out: 2 GB fixture runs out of memory.
- [S3] Ruled out the csv module's DictWriter: it reorders columns when a row is missing a key.
- [S3] Done: header row and quoting; test_header, test_quoted_commas pass.
- [S4] User said: dates go out as ISO 8601, no time zone.

## Open
- [S5] Handle rows with missing keys; test_missing_key fails today.
- [S6] Run `make check` and fix lint.
- Question: should an empty export still write the header row? Asked the user, no answer yet.
- Question (resume gap): for a missing key, write an empty cell or a null marker? S5 waits on it.
- Deferred: Excel-safe mode. User said not in this change.
```

## What does not belong

- Pasted file contents, diffs or long command output. Name the file or the command; the reader can open or rerun it.
- The story of how a decision was reached. Keep the decision, its reason and its evidence.
- Guesses written as facts. A line you have not checked goes in Open as a question.
- A second copy of anything the design doc already holds. Point at the doc's line instead.

# Ascendance personality matrix

Open Ascendance_Current_Personality_Matrix.xlsx. Ten sheets cover actors, profiles, directed preferences, editor holdings, historical phases, registry links, sources and validation. Equivalent CSV exports are included.

Source: current checkout, baseline commit `b2a413f7e374ef1a0bd843fd0414458be0c6b9b2`. SOURCE_RECEIPT.json records input hashes and worktree status; Validation records the checks actually run. No archive verification is implied. Numeric settings are existing design choices, not historical measurements. This export does not change game files.

Holdings describe the editing fixture, not a certified historical bookmark. Historical phases remain research, era alternatives are selected at build time, and runtime switching, ruler influences and named-region ambitions remain unimplemented. Predecessor runtime evidence reports map compilation and faction selection, followed by a campaign-start crash. The current map successor requires a rebuilt cache and native retest; this export performs no game runtime test.

Reproduce from the repository root:
`python Ascendance_AI/matrix/create_matrix.py --source . --output /path/to/separate/output`

Requires Python 3.9+ and openpyxl. Edit personalities.json and rebuild to change game behavior; workbook edits are not imported.

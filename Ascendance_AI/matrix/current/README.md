# Ascendance personality matrix

Open Ascendance_Current_Personality_Matrix.xlsx. Ten sheets cover actors, profiles, directed preferences, editor holdings, historical phases, registry links, sources and validation. Equivalent CSV exports are included.

Source: current checkout, baseline commit `e47832befd58fa5f21b938829d6bb6ac248d935d`. SOURCE_RECEIPT.json records input hashes and worktree status; Validation records the checks actually run. No archive verification is implied. Numeric settings are existing design choices, not historical measurements. This export does not change game files.

Holdings describe the editing fixture, not a certified historical bookmark. Historical phases remain research, era alternatives are selected at build time, and runtime switching, ruler influences and named-region ambitions remain unimplemented. Current repository evidence reports map compilation and faction selection, but a blocked campaign start; this export performs no game runtime test.

Reproduce from the repository root:
`python Ascendance_AI/matrix/create_matrix.py --source . --output /path/to/separate/output`

Requires Python 3.9+ and openpyxl. Edit personalities.json and rebuild to change game behavior; workbook edits are not imported.

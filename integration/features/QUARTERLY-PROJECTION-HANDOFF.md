# Quarterly Features projection — source-only admission

The original local-callback DLV season fragment cannot produce the selected quarterly phase holds unchanged. This disabled offline projection reuses the pinned Campaigns calendar math to review initial context, transitions and duplicate observations. It rejects mismatched epochs/checkpoints and skipped/backward observations.

Admitted files: `tools/dlv_quarter_projection.py` and `tests/test_dlv_quarter_projection.py`. Original patch SHA256: `121af0b0a9403a499da66a164143422f32e1f02fbf14772ae2ec159258f1703c`. The exact owner bytes apply without changes to parent Main `df4dc14ae6ed8f5c5d776c469e0fb3e9d609ce40`.

Independent isolated replay passed 26 tests. A subsequent canonical working-tree replay of the same 26 tests passed with Python 3.12.14 isolated mode and bytecode disabled. All three calendar dependencies remained byte-exact; final Git blobs are checked against the tested hashes. This is scoped tooling validation, not a full-source or native test.

Native activation, season writes and effect execution remain false; returned write operations remain empty and applied-effect turn remains null. Epochs and checkpoints are caller assertions, not authenticated native receipts. No callback/loader, Squirrel code, calendar/season mutation, native save persistence or gameplay effect is installed. Existing 1180 summer/0.50 fixtures, every native map/asset and the staged map trials remain unchanged.

Remaining native work requires a selected-stage M2EX loader/API, a measured global-turn origin/cadence, seasonal level/economy/aging ordering, dependency/consumer closure, unchanged baseline control and save/reload evidence. M2TWEOP examples are comparison material, not installed M2EX support. The separately policy-rejected global consumer audit remains stopped.

## Verified byte execution correction

The loader now executes the exact calendar byte buffer whose hash was checked. This closes the source reread and cached-bytecode substitution defects without changing projection behavior or enabling native writes. Independent and canonical isolated Python replays each passed the same 29 tests (26 prior and 3 new, zero skips). [Admission evidence](VERIFIED-CALENDAR-BYTES-ADMISSION.json) records exact inputs and limits. Native persistence, loader/API and save/reload remain unqualified.

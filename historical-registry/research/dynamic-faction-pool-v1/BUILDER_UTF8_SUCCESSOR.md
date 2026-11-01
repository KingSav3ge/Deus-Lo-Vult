# Cold-builder UTF-8 correction

This successor is based on verifier correction
`cd2011ff67c46c40a830a18b8b2270590b65c8a0`. Its production-code change is one
explicit `encoding='utf-8'` argument at the builder's evidence-excerpt read.
The JSON/CSV serializers, historical strings, source snapshots and existing
generated artifacts are unchanged. Nothing is generated into this source tree
by the new regression tests.

The Windows owner reports a real cold failure at cd201: Python 3.12.14, default
cp1252, no UTF-8 override, only the inputs below in a fresh external directory.
The implicit excerpt read led to `AssertionError: FPR-C03`. Failure evidence:
`C:\Users\ian_c\Documents\Codex\2026-10-30\task-2\registry-pool-utf8-qa-cd201\COLD-BUILDER-DEFECT.json`,
reported SHA-256 `55f32c9e98f0348ed86e3de439dbd1730a3afaeb2d167516cad8e7a581b0390e`.
This cloud session has not retrieved or independently hashed that Windows file.
The separately qualified cd201 full verifier, 33/33 plus fourteen tests, remains
a true verifier result; it was not cold-pipeline qualification.

## Necessary cold inputs

Copy only these items to a new external directory:

- `build_pool.py`
- `source_inputs/`, including its receipts, four immutable source files and the uploaded workbook
- `evidence_excerpts/`
- `new_sources.json`

Do not copy any generated pool tables or output workbook. Run the copied builder
as a script, then call the corrected full `verify_pool.verify(external_directory)`.
The verifier remains in the reviewed source; it need not be copied as a builder
input. Do not disable source hashes, completeness or excerpt matching.

`test_pool_cold_build.py` performs that cold setup and executes the copied script
with `runpy`, rather than calling a builder against pre-generated data. It
simulates cp1252 for unspecified text encodings and CRLF for unspecified text
writes. The positive case then runs all 33 full-verifier checks. Fresh JSON values
(including exact non-ASCII strings), CSV bytes and every workbook cell match the
preserved artifacts. JSON physical line endings and XLSX timestamps/container
bytes are not claimed to reproduce identically across platforms.

Negative cases retain excerpt rejection, source-hash failure and missing-output
failure. The tests do not normalize historical text or bypass any verifier check.
All copied inputs and all previously committed artifacts remain byte-identical.

From this packet directory:

```sh
python -B -m unittest discover -s . -p 'test_pool*.py' -v
```

Executed: **17/17 tests pass**, including three new cold-generation tests. The
original cd201 builder also reproduces FPR-C03 failure under the same simulated
locale. These are corrected-source Linux tests with simulated Windows defaults;
actual Windows cold qualification of this successor remains pending.

The existing source CSV reader emits a ResourceWarning during some unittest
runs because it is not explicitly context-managed. The warning is retained in
the test log; that separate resource-lifetime cleanup is not folded into this
one-line decoder correction. No native AI, campaign, map, ownership, slot,
localization or runtime-overlay file changes. No mod ZIP or source refetch.

The numeric/style audit (`d0e168ae25cadc385c213a5578f062c117f628c6`) and Burgundy
research (`ea51362ceab224f0817c75e0dd50f7f9aec75adf`) remain on their separate
published successor branch. PR20 and all previously tested pins are preserved.

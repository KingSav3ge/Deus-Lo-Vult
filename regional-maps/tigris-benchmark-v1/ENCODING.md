This minimal successor to `ec34ad9b3fb642af942965d00ec6202481c9da5d` makes every owned study text read explicitly UTF-8 (`utf-8-sig` is retained for the BOM-capable native terrain text). It changes no provider/input/output/report bytes, polygon calculation, schema, count, hash gate or1e−5 comparison tolerance. Existing output writers already declare UTF-8. Matplotlib remains optional for `figures.py` only.

Actual Windows ec34 did **not** pass core or cold replay: Python3.12.14, cp1252 default, UTF8mode0 raised `UnicodeDecodeError` at byte0x81/position551 in the frozen lake GeoJSON. The original11 tests passed; six of the seven polygon tests passed and one errored; the independent75 checks passed. Windows preserved its actual traces in `tigris-review-ec34/replay/commands`. The same cause is reproduced locally in [ORIGINAL-CP1252-FAILURE.json](encoding-v1/ORIGINAL-CP1252-FAILURE.json). Neither that failed result nor the earlier original6c Matplotlib failure is rewritten as success.

Three focused new tests enforce explicit UTF-8 on owned text I/O, show that the actual unchanged GeoJSON cannot decode as cp1252, and replay the **whole supplied strict consumer** under a test-only cp1252 default. All observed reads must declare UTF-8 or UTF-8-with-BOM. This is fault injection in tests, not a production shim or a global UTF8mode change. The existing numerical dependency view still has no Matplotlib and installs nothing.

Actual local results: **21 regressions** (11original+7polygon+3encoding),13 supplied/core checks, fresh numerical build→unchanged strict gates and75 independent raw checks pass. All ten cold numeric files equal frozen6c byte-for-byte. Original masks, all54 inputs/24COGs and all supplied arrays/reports/PNGs/receipts retain their hashes. No new figure is rendered or copied into cold output. [Exact local receipt](encoding-v1/EXPLICIT-UTF8-VALIDATION.json). Corrected-source **Windows replay is pending**, not inferred from Linux/fault injection.

Use a new isolated checkout at the corrected pin recorded in Forge/final handoff, existing numerical dependencies and exact LFS hydration. Do not change Windows locale/environment or install a plotting package. Run:

```text
python -B regional-maps/tigris-benchmark-v1/verify_evidence.py --baseline . --evidence regional-maps/tigris-benchmark-v1/evidence/measured
python -B -m unittest discover -s regional-maps/tigris-benchmark-v1 -p test_*.py -v
python -B regional-maps/tigris-benchmark-v1/benchmark.py --baseline . --output C:/CodexScratch/tigris-utf8-new
python -B regional-maps/tigris-benchmark-v1/verify_evidence.py --baseline . --evidence C:/CodexScratch/tigris-utf8-new
python -B regional-maps/tigris-benchmark-v1/independent_review.py --baseline . --evidence C:/CodexScratch/tigris-utf8-new
```

The output path must be new. Expected21 tests/13core checks/75independent checks,12 supplied files and10 cold numerical files; all original numeric rows/masks must agree under the unchanged policy. Supplied PNG hashes are still required. The original `STUDY-FILES.json`, `LOCAL-VALIDATION.json` and ec34 portability receipt remain dated snapshots, not a claim that their old code hashes match this successor.

Main/native baseline remains `cd25dcbf4a99e652f0adf759a3afed986041047a`; all391 native files are unchanged. No Main push, game/editor launch, source-library transaction, cache, location/faction move or geography acceptance occurs here. The separate441-node local relief diagnosis is preserved and resumes only after this bounded correction is published.

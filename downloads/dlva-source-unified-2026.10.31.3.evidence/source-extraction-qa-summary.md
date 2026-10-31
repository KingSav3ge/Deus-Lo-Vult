# Unified source and packaged extraction QA

PASS at sealed source `6a2e646b73f9696343a4f5eb5a892b8f5d076b86`. ZIP SHA256 `8ba84e0e12841895fd4795f4d33b1f811554396c96c2e95326a5aea4ab90eb13`, 394,070,488 bytes, 1,781 members.

- Sealed source: **467/467** tests, once; no failures/errors/skips and unchanged payload.
- Source campaign: 9 bundles, 22 inert events, 18 packets, 36 exact inputs, two identical 10-file builds and four passing audits. Null starts/states and native blocks remain.
- Source union: five factions, 16 phases, 15 fingerprints; consistency PASS.
- Independent archive: 239 named checks; all 1,781 members bind to 1,681 raw Git blobs and 100 hydrated LFS objects. Baseline391 native files, histories, optional J04 and safe ZIP64 extraction pass.
- Actual clean extraction: **467/467** tests, once, then **24/24** current-source checks. All payload bytes unchanged.

Actual system Python3.13.5 and existing scientific dependencies were used with only pure-Python spreadsheet links. Exact requirements-audit environment reproduction is not claimed. The initial checker-only schema failure is preserved separately. No guard, native game, Windows/runtime, source edits or publication occurred. Root-owned reproduction/publication results remain separate.

`source-extraction-qa-summary.json` binds all original logs/reports by SHA256.

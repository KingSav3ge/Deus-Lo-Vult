# Batch 023 failed-evidence history

The original `5ceded06c9ce2c8edce7086301366baf85021262` receipt falsely claimed 189 passing tests at `f0537aa2236b14391ee4cacf2272c2cdebd2ca65`. Its original raw bytes are preserved here. The owner now records 188 passes/1 failure for that old full run. Our independent reproduction executes the exact failing test and exits 1; it does not rerun or certify the old full suite.

The corrected implementation is `33f3f87c18fc5e2c2813fdbf5ed68245da4fed89`, separately qualified at 189/189 in receipt `ba1d6adbcb642e618d97fb75c8b8929611143fee`. The test correction scopes `dated_notice` to the intended notice IDs while retaining no-effect/adapter checks for all 1415 events. Research, production builder and old evidence remain preserved. See PROVENANCE.json, the verbatim false receipt, original stderr/stdout and the owner's unchanged `campaigns/audit/batch-023-initial-result.json`. The false receipt is historical evidence of an error, not a current pass.

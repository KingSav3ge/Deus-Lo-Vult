# Scalar measurement portability correction

Integration QA of Alpine delivery `b06ad6f57eec191771abcc8f3d66616f1ddaeb4e` passed exact raster reproduction/reversal, physical checks and seven regressions, but returned 14/15 candidate checks because a reported RMS differed by approximately **7.1e-15 metres** across environments. The original receipt and all native bytes agreed. This is a floating-point reduction/report comparison issue.

The validator now compares only scalar measurement reports using:

`abs(observed - recorded) <= 1e-9 metres + 1e-12 * max(abs(observed), abs(recorded))`

This symmetric tolerance is far below float32 terrain precision and the approximately 37.30 m encoded land-height quantum. It applies to mean, RMS and maximum scalar measurements only. Report keys, integer sample counts, input hashes, full raster reproduction, signed HGT/TGA values, file hashes, unchanged layers and each reversal remain exact. Nonfinite values are rejected. The independent improvement gate still requires at least a 50% reduction using freshly computed measurements.

Two new regressions accept last-bit RMS variation and reject both a **1 m material discrepancy** and a **1e-6 m discrepancy**, changed/noninteger counts, NaN and infinity. All original binary/protection regressions remain. The sequence validator uses the same comparator so later increments do not repeat this portability failure.

Rerun results: Alpine **15/15**, Pyrenees sequence **13/13**, each embedded physical audit **16/16**, exact ordered native reversal and original **18 + 8** map/source-marker chains pass. Tests: **9/9** Alpine and **7/7** sequence. The unchanged combined source/archive check is recorded separately. These reports are source consistency checks, not editor/game observations.

The original Alpine and Pyrenees native packets, deltas, input receipts and first validation reports are retained byte for byte. Fresh successor QA is stored here. No terrain is regenerated, no manifest is relaxed, no native file is changed, and neither the published runtime control nor any installed/cache state changes.

The cumulative relationship remains: candidate 02 contains Alps + Pyrenees from original baseline `61422607177de62a4ea4b076778196146d21be43`; its incremental Pyrenees delta applies only to the exact Alpine parent. Do not stack the full-raster packets. The pending Balkans working candidate is not part of this numerical-fix delivery.

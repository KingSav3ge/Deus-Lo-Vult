# Optional Hanseatic guild selector replay

Review base `3b7dfc7a389f671500c71ac853bbedb73c6b0eb8` / tree `83731d67b518f59961fe2121f7539ac1b6adb66a`. The replay verifies the original seven source pins in [RECEIPT.json](RECEIPT.json), including the selected sources and crosswalk establishing `Konigsberg` as the active settlement for stable region 226. It runs the existing guild-credit recipe on the pinned authoring table, replays the admitted Aarhus insertion, and calls the original [stage.py](stage.py) on that exact Batch 2 postimage.

The only candidate change is `Bisleda` → `Konigsberg` in `Condition SettlementName` at zero-based offset 48372 in `0286_Hanseatic_Control_Bisleda`. The trigger identifier, event, `hanseatic_constructed = 0` guard, both guild awards and all 307 other trigger blocks are preserved. The retained original proposal envelope is 47,334 bytes, SHA-256 `cc41bd11f5beeb5a4b5ce652f8e2546dda53151fa7897559e6bc9d7c5df48ea1`. Its runtime transform and receipt are reproduced byte for byte here.

From this directory, using Python 3.9+ and the hydrated source checkout:

```sh
python -B replay.py /path/to/source
python -B replay.py /path/to/source --output-new /path/to/scratch/candidate.txt
python -B stage.py reverse --input /path/to/scratch/candidate.txt --output-new /path/to/scratch/restored.txt
DLVA_KONIGSBERG_SOURCE=/path/to/source python -B test_replay.py -v
```

The default replay prints the pins. Export is opt-in and requires a new file outside the source tree. The inverse requires the exact candidate and a new scratch output. This source handoff contains no guild table or other game payload.

| Output | Bytes | SHA-256 |
| --- | ---: | --- |
| Batch 2 input / inverse | 69,214 | `8f30876787edab90603b40b52ffc16c01147128442dc88c5e081835a9667a438` |
| Königsberg candidate | 69,217 | `9cac7d23982979ea5041b28e0345e426a381250ac62b3841fe0fb07676044463` |

Native guild scoring and current MSI readback remain unverified for this proposal.

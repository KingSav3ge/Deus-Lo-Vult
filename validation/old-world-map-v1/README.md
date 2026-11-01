# First coherent-map increment: Taif detached body

Baseline: `b3b84e4b88bbbea56fdfe12614a154b691132b3d`. This branch changes the actual source map; it does not install assets or update Main. The 1,902-cell unmarked inland Taif satellite joins existing adjacent district Inapha 921. Taif retains its town body. This is a coherent editing-district decision, not a surveyed medieval border or a claim about the historical identity of Inapha.

Only the native region TGA, its derived PNG and two crosswalk area tokens change. All 390 other native files, 1,874 definitions, 1,844 town pixels, 625 port pixels, 547 fixture assignments and all protected marker/feature/coast/barrier footprints remain exact. The sole removed region contact is Taif 430–Salma 919. The ledger records all 1,902 pixels / 5,706 RGB bytes and exact raw-TGA / CRLF-crosswalk reversal.

Replay from a hydrated checkout with NumPy, Pillow and SciPy:

```sh
python -B tools/verify_old_world_map.py --root .
python -B tools/rebuild_region_body_increment.py --baseline-snapshot validation/old-world-map-v1/baseline --output /path/to/NEW-cold-output
python -B -m unittest discover -s tests -p test_old_world_map.py -v
```

Actual Linux results: 23 consumer checks, 16 physical checks and 7 regressions pass, including a cold byte replay. The fixture uses independent copies of the consumer readset, with no symlinks or hardlinks. Actual unprivileged Windows qualification remains pending; Linux results do not close it. PNG comparison uses decoded pixels across encoder versions.

Full source25 / manifest / legacy-chain integration remains REQUIRED and is owned by the integration writer. The first two source25 attempts are preserved: both stop at optional delivery LFS pointers outside the fully hydrated active native data. No source25 pass or waiver is claimed. Source manifests and old qualified packets remain unchanged. No editor, game or navigation result is claimed.

The Bolu/Tios figure and proposal are a held successor design, not this increment's native delta. Ian accepted the unchanged-coordinate provisional Tios port association. No location or faction placement is finalized.

`resource-preservation/` records the reversible full-hash relocation of three redundant generated QA trees, freeing about 2.60 GB. Original paths remain resolving symlinks. Their `/tmp` destinations are session-local tmpfs: this is not durable off-host backup; all exact bytes and receipts remain preserved for restoration. No Git/LFS objects, history or unique evidence were pruned.

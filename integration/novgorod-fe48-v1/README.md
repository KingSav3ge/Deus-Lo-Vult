# Restore the Novgorod faction picker shield

The Spring 1180 Imperial picker had a blank but selectable Novgorod slot. This four-state overlay restores the existing DLVA campaign emblem without changing the faction ID, heading, eligibility, or scene. The black double-headed eagle is the emblem already assigned by the mod, not a claim about period heraldry.

The builder checks the exact post-Exeter receiver, the pinned mod-local loading emblem and banner twin, neighboring assets, and vacancy. Engine pack indexes are read only for collision verification; the recipe never imports or publishes packed image bodies. The grey state was tested offline only.

Use Python 3.13 and Pillow 13.0.0. Run from a review workspace and supply a pinned original receiver where the four paths have not been added. The output is a new scratch directory outside the game.

```text
python -B build_novgorod_fe48.py --game-root GAME_ROOT --output-new FRESH_SCRATCH_DIR
```

Set DLVA_NOVGOROD_EMBLEM to the local descriptor image, then run `python -B -m unittest -v test_novgorod_fe48`. Native B89/B90 results are in NATIVE-ACCEPTED.json. Reverse by removing only the four exact outputs, only when each still matches its recorded hash. No artwork binaries, logs or saves are included.

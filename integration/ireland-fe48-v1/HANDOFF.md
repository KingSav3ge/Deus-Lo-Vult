# Ireland faction picker shield

The Spring 1180 Imperial campaign picker previously had a blank but selectable Ireland slot. The accepted overlay restores the gold harp on its green roundel at slot 21, without changing Ireland's ID, heading, eligibility, or opening scene. The source uses the existing mod-local loading emblem. No stock artwork, rendered images, runtime logs, or saves are included.

## Reproduce

Use Python 3.10+ and Pillow 13.0.0, the exact existing Ireland emblem listed in RELEASE.json, and an independently pinned baseline receiver where all four FE48 names remain vacant. The recipe requires the exact faction declaration and its same-owner emblem, the same playable token and the active Imperial scene block. The output is a new directory outside the receiver; it does not install anything.

```text
python -B build_ireland_fe48.py --donor PINNED_EMBLEM --receiver READ_ONLY_BASELINE --descriptor-sha256 BASELINE_DESCRIPTOR_SHA --scene-sha256 BASELINE_SCENE_SHA --output-new ABSENT_SCRATCH_DIRECTORY
```

Set DLVA_IRELAND_EMBLEM to the exact emblem and run `python -B -m unittest -v test_ireland_fe48`. Eight tests passed in the MSI workspace against the pinned emblem, covering byte-stable outputs, unsafe destinations, wrong inputs and exact simulated rollback. See NATIVE-ACCEPTED.json for the separate game-menu A/B, rollback and permanent install result. No Ireland campaign was started. The grey appearance was checked offline only. Roll back only the four files named in RELEASE.json, and only if each still matches its exact recorded hash.

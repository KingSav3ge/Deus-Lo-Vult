# Restore Rum’s faction-picker shield

The enabled Rum slot was blank in the Imperial 1180 faction selector. The builder creates four exact picker textures using the gold crescent on green already assigned to the faction by DLVA. This does not claim historical heraldry or change the faction key, title, start position, or playable eligibility.

Run Python 3.13 with Pillow 13.0.0:

```text
python -B build_rum_fe48.py --mod-root MOD_ROOT --output-new FRESH_SCRATCH_DIRECTORY
```

Supply a DLVA source with the exact mod-local emblem pinned in `NATIVE-ACCEPTED.json`. The builder refuses to replace existing scratch files and writes nothing into the input mod. The live installation changes only the four previously absent output paths. To reverse, remove only those four outputs when each matches the exact recorded hash. Recipe and receipt only; no source or generated images, logs or saves.

B95 tested rest, hover and selected appearance and both neighboring shield/title controls. Grey was verified offline only; no Rum campaign was launched.

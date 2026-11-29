# Restore Georgia’s faction-picker emblem

The Imperial 1180 faction picker had a blank but enabled Georgia slot. This overlay derives four exact menu textures from the mod’s existing five-cross roundel. It does not change Georgia’s key, title, roster, or eligibility. The retained legacy asset basename is not a faction identity and does not change any other emblem.

With Python 3.13 and Pillow 13.0.0, point the builder at an exact post-Kendal receiver with the four new paths still absent. The builder writes into a fresh directory outside the installation. Stock-pack indexes are checked only for target collisions; no stock image bodies are used. Set DLVA_GEORGIA_EMBLEM to the mod-local art input to run the unit suite.

```text
python -B build_georgia_fe48.py --game-root GAME_ROOT --output-new FRESH_SCRATCH
python -B -m unittest -v test_georgia_fe48
```

The picker showed Georgia at rest, on hover, and selected, with France and the Holy Roman Empire unchanged. Four installed paths were verified; only those paths, and only when they match the exact hashes, are eligible for an inverse. Grey was tested offline only. No Georgia campaign was started. Original or generated art, logs, and saves are not included.

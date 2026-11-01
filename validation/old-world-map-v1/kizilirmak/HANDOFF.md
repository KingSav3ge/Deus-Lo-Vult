# Kızılırmak coverage experiment

This continues the single coherent map branch from Windows-qualified parent `84c87b9cbfe206e95dd3ffd777f56fb6fdd7b347`, selected on Main `b3b84e4b88bbbea56fdfe12614a154b691132b3d`. Parent source, region corrections, Tios association and European route evidence remain in Git. No canonical/installed map, Main, cache, source-library, executable or actor placement is changed by this branch.

The missing river is a **source-dataset coverage omission**. The archived generator selects all NE50 `River` records, without a name/rank filter. The recovered exact original NE50 bytes match its receipt (`f286e0ce…`): 359 selected records have no segment intersecting the regional 33–38°E / 38.5–42°N box. The question mark in the frozen NE10 name is preserved; it is not the cause. NE10 **array index 710 / rivernum 481** is Kızılırmak. Rivernum 710 is an unrelated river; the initial lookup collision is preserved and was never used for raster work.

The actual source feature now contains one simple **201-cell** cardinal river, one generic upstream white anchor `[3530,822]`, 180 blue cells and 20 cyan cells at **12 generic crossing opportunities**, terminating on existing sea-adjacent land `[3486,784]`. The crossing policy reuses the existing 16-graph-edge spacing and one/two-cell local-bank method. It does not select dated bridges or fit the rejected Konya–Heraclea pairing. All original feature sources, crossings, markers and physical layers stay fixed. Region pixels, areas, coordinates and the accepted Tios association are unchanged from 84c.

The full frozen geometry is one part / 356 vertices / 355 segments. An ordered discrete Fréchet constraint preserves its entire course; the initial unconstrained shortcut lost 4.8 tiles of reverse coverage and is rejected. The published algorithm uses positive integer microcosts and deterministic state ordering. A separate cold run proves that this preserves the accepted prototype's native bytes. Independent analytical segment distances give maximum native→reference **1.967255 tiles**, sampled reference→native **1.785065 tiles**, with conservative continuous-source bound **1.821065 tiles**, within the predeclared two-cell schematic corridor. These are generalized modern-source bounds, not surveyed medieval banks or a statement of geographic accuracy.

The original 1,251-point bounded trace reproduces 186 rounded cells. Coverage improves **0→158 direct, 0→184 within one cell, 0→186 within two cells**; region-water hits remain zero. The old 185 scalar applies its half-open box again after rounding and excludes `[3511,831]`. Both scopes are retained; no old evidence is rewritten. The two one-cell exceptions at `[3465,796]` and `[3465,797]` lie near Kargı and are explicitly recorded.

The independently dated Kırşehir sheet corroborates the southern contextual course: compiled 1950, AMS edition 1952, War Office reproduction 1956, before the modern impoundments. Its coverage is 33–34.5°E / 39–40°N, so it is **not** full-course or medieval proof. The frozen provider preview and original metadata are already in the parent candidate. Approximate corner registration and overlays are included; the map's datum is not declared. No exact primary-distance certification is claimed. No reservoir polygon or bay is traced. The exact 148,722,580-byte original TIFF is preserved separately at `/workspace/scratch/dlva-kirsehir-covering-reference-1956/KIRSEHIR-NJ36-3-1956-original.tif`, SHA-1 `871492362802792599377da4ca4ada9d1fd537a7`.

Physical limits remain explicit. Actual unchanged signed centre samples have a **447.589294 m** maximum positive step and **6863.035461 m** accumulated rise. Those coarse bank/grid samples do not establish gravitational flow; no terrain is flattened. Local 7×7 bank labels validate the generic fixtures only. Wide-corridor/global physical-bank reachability and actual engine rendering/navigation await independent review. The conservative blue-barrier/cyan-passable same-region screen leaves splits in Ankara 329, Karana 757 and Garsaura 859; these are observations, not proven physical pockets or a reason to add crossings until every province is connected. The affected Sinop town–port pair stays connected; other port regions do not intersect this delta.

New feature delta from 84c: **201 pixels / 223 channel bytes**. Whole coherent feature delta from b3: **207 pixels / 229 bytes**, including the six European cells. Actual feature SHA-256:

`a52b6f0d2e41c6ba885bac2690e580365270004eca6ce7b4ffb09cb2ca3ecd0e`

Reversal first restores exact parent `d07f1e80…`, then the original European reversal restores b3 `801a173e…`. Region TGA remains `6c490c73…`; crosswalk remains `3ecc54d6…`. All 389 other native files remain b3. Parent Windows qualification is not transferred to this experiment.

Replay with existing NumPy/Pillow/SciPy/pyproj, no Matplotlib or symlink privilege:

```sh
python -B tools/verify_coherent_map.py --root .
python -B tools/verify_feature_union.py --root . --output /path/to/NEW-union-report.json
python -B tools/build_coherent_map.py --root . --output /path/to/NEW-cold-output
python -B -m unittest discover -s tests -p test_old_world_map.py -v
python -B validation/old-world-map-v1/kizilirmak/render_review.py
```

The union verifier separately checks the actual Kızılırmak payload and the explicitly normalized European parent; it does not present a reconstructed view as the active native raster. Actual Linux results are recorded under `checks/`: 40 combined map checks, 39 Kızılırmak source/geometry checks, 34 reconstructed-parent reference checks, 16 physical checks and 16 regressions, including fresh cold bytes for both TGAs and the CRLF crosswalk. Native compilation, navigation, editor rendering and location finalization are false/unrun.

Full current-source acceptance remains required. This branch's source25 is still 18/25 until the existing integration owner admits the new exact feature hash and complete reversal into its manifests, matrix, marker contract and legacy chain. Map Development owns this native recipe/consumer/evidence; integration alone owns its adapters/current bindings. No source-gate waiver, new edition-only revision, Main push or gameplay claim is made. Greenland and other Americas work remain deferred until Old World source acceptance.

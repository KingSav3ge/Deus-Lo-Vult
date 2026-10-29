# DLVA world-map review — V3

V3 opens all physically habitable land in the existing **4080 × 2040** frame, including the eastern margins and named visible islands. The coastline, map scale and every retained V2 town/port coordinate stay fixed.

![Current world preview](world-preview.png)

- [Download V3 native editing copy](DLVA-world-redraw-review-v3.zip).
- [Download V3 method, audits and minimal baseline proof](DLVA-world-redraw-method-and-audit-v3.zip).
- [Lossless region PNG](map_regions.native.png), [full preview](world-preview-full.png), [northern Eurasia](northern-eurasia-preview.png), [Bering](bering-preview.png), [Arabia](arabia-preview.png), [all new cores](new-core-review/applied-v3-all39-native-carriers.png).
- [Guide and engine constraints](METHOD-README.md), [credits](GEOGRAPHIC-DATA-CREDITS.md), [provider attribution](docs/world-redraw/terrain-provider-attribution.md), [current crosswalk](CURRENT-REGION-CROSSWALK.json).

The source contains **1,874 definitions, 1,844 towns and 627 ports**. All 1,805 V2 towns, 612 V2 ports and 547 owner payloads are preserved. The 39 new regional centres and 15 harbours are unowned editing identities; their names do not assert founding dates, uniform religion or campaign ownership. All 1,835 V2 definitions remain ordered. The current geographic CSV has 551 rows, retaining inactive Attu.

**Physical access:** 118,108 tiles remain inaccessible under documented physical criteria. Sparse population, forest cover and absence of known archaeology do not establish uninhabitability. The former Amazon forest and edge-context exclusions retain their definitions but are inactive. Complete named archipelago bodies use explicit geographic affinity; no artificial land or glacier corridor is painted. Existing religion/guild data and the complete scenario remain intact.

**Checks passed:** 57 [independent region checks](validation/world-redraw-v3/independent-region-validation.json), 51 [physical checks](validation/world-redraw-v3/independent-physical-validation.json), 27 [geographic-quality checks](validation/world-redraw-v3/regional-geographic-quality.json), 21 [portable checks](validation/portable-download-validation.json), and [verification of every file in a fresh extraction](validation/archive-extracted-validation.json). The [physical-access mask](validation/world-redraw-v3/physical-barrier-mask.png) is checked directly against impassable native ground. The [603-file frozen input proof](validation/source-preservation-validation.json) remains intact.

This is an **offline-verified editing review**. No successful V3 editor/game load, movement/AI, end-turn or save/reload test is claimed. See the guide for grid resolution, terrain/climate uncertainty, chronology and runtime limits.

After extracting the native ZIP, install NumPy and Pillow and run `python verify_download.py --candidate /path/to/DLVA-world-redraw-review-v3`. Both ZIPs include SHA256 sidecars and full member-integrity receipts.

The V3 method ZIP contains implementation, current/pre-V3 masks, primary geographic data, provider receipts and **selected exact V2 native input bytes**. It does not contain full earlier frozen archives, bulk DEM tile caches, raw papers or proprietary CK3/base-game map assets. Some complete-workspace reproduction scripts require documented earlier checkpoints and public downloads; the portable native checker needs neither.

V2 remains a sealed local, unpublished checkpoint. The unchanged [published V1 native ZIP](DLVA-world-redraw-review.zip) and [V1 method/frozen-source ZIP](DLVA-world-redraw-method-and-audit.zip) remain available. [Published V1 snapshot](https://github.com/KingSav3ge/Deus-Lo-Vult/tree/a7e48349d313f32abeb1a1124b8bdffb91c19c2c/regional-maps/world-redraw-review).

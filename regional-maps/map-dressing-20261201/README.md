# Campaign map dressing (2026-12-01/02)

Climates and ground types (hills, mountains, dense and sparse forest, swamp, fertility, wilderness) for the whole 1180 campaign map. They were rebuilt from the full-map height pass and ESA WorldCover 2021 land cover, then pushed back toward 1180 woodland. The maps were dressed after the regions thread's centre-out redraw, and settlement and port markers were kept off rough ground.

Installed into the sole playable Steam install on Ian's approval. Binary TGAs are not committed. They live in the local workspace under `work\claude-map-dressing-20261201\`, where each install step has a backup and an `INSTALL-RECEIPT.md`.

## Installed sequence (map_ground_types.tga unless noted)

| Step | Result sha256 | Built on map_regions | Notes |
| --- | --- | --- | --- |
| Original | 338767c7… | - | climates 6d372cb4… |
| Whole-map dressing | 1586a048… | pre-redraw | climates 482d6abc… |
| East push 1 (Iberia to Persia) | 0f738b44… | 10999711 | 687 markers |
| East push 2 (Scandinavia, Maghreb, Sahara, Arabia, Siberia) | 3d60d8c2… | 83899a08 | 152 markers |
| West push (Americas < 58N, Pacific islands, Galapagos) | de05f443… | 73d7dbe5 | 540 markers |
| Final pass (north, Africa, Atlantic islands) | 58e15886… | 126dd70d | 198 markers |
| After the regions port/settlement crash fix | 65f8fa08… | 1d948d6a | 450 markers |

`map_regions` 1d948d6a is d90e7058 with four port pixels removed outside the regions thread, probably by a Studio save. The four were the Ebro delta (2398,943), Huelva (2303,878), the Dead Sea (2951,781) and the Nile near Shendi (2970,517). Whether to restore the two Spanish ones is open.

## Rules the tools enforce

- Water ground, sea climate, impassable land and beaches are never changed.
- No hills, mountains, forest or swamp within 2 nodes of a settlement or port marker. Those nodes become medium fertility.
- Same TGA header, row order, footer and size as the installed file.
- Ground-type colour key: `validation/greenland-surface-v1/policy-source/m2_physical_encoding.py` (low 101,124,0; medium 96,160,64; high 0,128,0; sparse forest 0,128,128; dense 0,64,0). M2EX Studio's `game/vocab.py` had low/high swapped and mislabelled 0,128,128 as fertility_low.

## Tools

Set `DLVA_MAP_BASE` to the mod's `data/world/maps/base` folder; the default is the Steam install. `dress.py` expects `../relief.npy` and `../landcover_nodes.npz` next to its folder.

1. `fetch_wc.py tiles.txt WCDIR` fetches WorldCover class fractions (1600 tiles, about 1/40°).
2. `build_landcover.py WCDIR ../landcover_nodes.npz` samples them on the node grid through `georef.py`.
3. Relief: the max minus min of land heights over 9x9 nodes (see the history of `dress.py`), saved as `../relief.npy`.
4. `dress.py OUT` writes candidate climates and ground types plus `REPORT.json`. `--balance` (clearing woods around towns to keep farmland) was tried and rejected.
5. `marker_fix.py OUT [--band x0 x1 y0 y1 ...]` re-applies the marker rule to the live files after any region edit.
6. `mkprev.py OUT`, `fert.py OUT` and `region_table.py OUT` produce previews, a farmland index and `region-farmland.csv`.

## Open

- Nobody has checked yet whether farm income depends on ground fertility. The regions thread staged a cautious farm-level rebalance (`--farm`).
- In-game check of the terrain, and a 1180 campaign load after the last regions crash fix.
- Rivers' appearance and strategic-map landmarks were not part of this pass.

Land cover: ESA WorldCover 10 m 2021 v200, CC BY 4.0.

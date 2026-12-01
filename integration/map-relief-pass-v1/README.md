# Map relief pass v1

Claude, 2026-12-01, baseline `1bce76fa19d85157ad148284a803ee1ee5e90bb1`. Add-only packet; tools only. The 107 MB tile cache and 84 MB outputs stay in `Documents/DLVA/work/claude-map-pass-20261201/`.

## Finding

The installed signed heights (`map_heights.hgt`, SHA-256 69c3427e…) already follow real elevation at broad scale: correlation 0.88 with Terrarium z6, and roughly 1:1 metres. The local relief, however, is mostly noise and artefacts: blobby hills, terraced steps on the Great Plains, and stripes in France and the Levant. Real ridges and valleys are missing.

## Method

- `georef.py`: the installed 3400×1540 frame as Robinson lon_0=−60 (pinned world-redraw-review projection), with the legacy archive → R12 resize → SW tile-centre convention from `work/iberia-registration-holdout-20261123/registration.py`. It matches that module to about one raw node at Cabo Touriñán. The installed land mask agrees with reference land on 98.2% of nodes (IoU 0.957).
- `fetch_tiles.sh` and `build_reference.py`: Terrarium z6 tiles (1,792) sampled bilinearly on all 6801×3081 raw nodes. See GEOGRAPHY-SOURCES.md for attribution.
- `map_pass.py`: on land, `new = blur6(installed) + (reference − blur6(reference))`. The installed broad shape is kept and real local detail is added. Passes run in the order Ian asked for. The map centre (column 3400, row 1540) is mid-Atlantic at 48.5°W 31°N.
  - East and West passes apply the transfer on each half, feathered across 48 nodes at the centre column.
  - North and South passes sweep 400-row bands outward from the centre row and enforce the protections.

Protections, each verified on the output:

| Check | Result |
| --- | --- |
| sea nodes changed | 0 |
| land turned to sea | 0 |
| 3-node shoreline collar changed | 0 (coasts and ports untouched) |
| settlement and port cores (6 nodes, feathered to 14) changed | 0 |
| river and feature tiles raised | 0 |
| ice sheets and gaps (broad shapes differ > 600 m) | kept installed |
| slope above max(steepest installed node within 3, 60 m/node) | 0 |

Steep ground is conserved rather than added. For example, land nodes steeper than 150 m/node go from 453,938 to 453,956. They move to where real ridges are, never more than 3 nodes from existing steep ground. 7.3 M of 8.69 M land nodes change, by 17 m on average.

## Output (staged, not installed)

`map_heights.hgt` 69c3427ef4538eb7623c54a5a62c723357e8351d102dc2e2539395d518e1c578 → 92d96fabfc64c9ea55e07d20ecfd8fa664ebc8a39d69b2630582633feb873ddb, same 8-byte header and layout. Original copy: `work/claude-map-pass-20261201/originals/`. Before/after hillshades: `work/claude-map-pass-20261201/previews/after_*.png`.

Installing means writing the new HGT and moving `map.rwm` aside so M2EX rebuilds the map cache. The legacy `map_heights.tga` is left unchanged; the signed HGT will be the newer provider.

## Not covered

- Only heights. Ground types, climates, vegetation dressing, region borders and ownership are unchanged.
- The game's actual impassability threshold is not known. The slope rule keeps steepness where it already was, but movement through passes is unobserved.
- No native map rebuild, campaign start or movement test has been run.

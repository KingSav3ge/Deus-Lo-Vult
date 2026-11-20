# Full R versus A terrain shortlist

Map owns this offline diagnostic under `validation/alpha11-cycle2-height-risk-v1/`. It is based on source-only Alpha 1.1 `4522aa5dcb246e6738b55109c4238a490b39de03`, tree `aadef2775273d36ee90d0e54d8688d2301b09685`. Integration owns source admission. The diagnostic reads the staged terrain bodies and prints JSON. It has no staging, map writer or launcher.

```powershell
python -I -B height_risk.py --a-hgt '<staged-A-HGT>' --r-hgt '<full-R-HGT>' --regions '<staged-A-regions-TGA>' --features '<staged-A-features-TGA>' --top 8
```

Use the pinned `map_heights.hgt` files and the common `map_regions.tga` and `map_features.tga`. Every input must match its exact SHA-256 before analysis. The separate single-node Normandy fallback is rejected as full R, as are synthetic data passed to the command. Output goes to stdout. The stdlib checker keeps approximately 220 MiB of raster and tag data in memory. The shortlist working storage is bounded by the requested count per bucket.

- The authored tile classes are mutually exclusive. At each changed high-grid node, the diagnostic checks all incident logical tiles and divides the changes into mixed coast, wholly land and wholly water. It treats native black and white marker tiles as authored land, using the same region palette as the earlier MSI audit.
- Town and port support use overlapping 5×5 high-node pads centred on their authored markers. Feature contact means a nonzero pixel in an incident feature tile. These flags can overlap the terrain classes and each other. The pads are QA windows. They do not represent engine model footprints.
- High gradient means an increase of at least 150 encoded height units per cardinal high-grid step from A to R on the same edge. The 150-unit threshold ranks review points and does not define a passability limit. Gradient entries sort by greatest edge increase, then absolute node delta, sign change and raw row-major order. Other entries sort by sign change, then absolute delta, edge increase and raw row-major order. Positive means land height for the sign comparison. Each bucket uses the requested cap, and the global largest increase and decrease are listed separately. A row can appear in multiple buckets.
- Each result has both grid origins, incident logical tiles, A and R values, signed delta and the neighboring node for the largest edge increase. Equal scores use the lowest bottom-origin row-major index. The CLI verifies known whole-map change counts and the Normandy witness before returning a real-input result.

## Prior measured witnesses

| Witness | Existing evidence | Treatment in this diagnostic |
| --- | --- | --- |
| Normandy inland edge | Raw `(4663,2182)`, top `(4663,898)`, bottom-origin tiles `(2331,1090)` and `(2331,1091)`. A `−12.244141578674316` → R `+37.29910659790039`. | The real-input command checks the exact float32 bytes at this coordinate even when it falls below the shortlist cut. The prior single-node dry-run hash is `7b7dd59c9a8d6fed74ac7d5a02e3b460eabc8abc349970f056d9ca3449808d1a`. It belongs to a separate fallback. |
| Salalah coast | The prior MSI report identified a sharp rise. | Preserve this QA location. The exact coordinate and value receipt remains pending. A global ranked sample can be named Salalah once the receipt is matched. |
| Huallaga Basin | The prior MSI report identified a sharp drop. | Preserve this QA location. The exact coordinate and value receipt remains pending. A global ranked sample can be named Huallaga once the receipt is matched. |

Source references are the [Cycle 1 intake](../../reports/dlva-cycle1/INTEGRATION-INTAKE.md) and its [sealed authored handoff](../../reports/dlva-cycle1/DLVA-Normandy-Overnight-Handoff.json). The Channel comparison sheet had SHA-256 `554a5972eead8e4973b88d57148a184c108ae3a9c3eece748531dcddfeb53846`. Native height A/R and region edits remain held. The 14 April 1180 Julian date stays a design preview.

```text
python -B -m unittest -v test_height_risk.py
```

Synthetic tests cover class conservation, support overlap, signed extrema, tie ordering, boundaries and refusal of wrong pins or malformed inputs. Synthetic rankings are fixture results. Benni can replay the CLI on the exact offline MSI copies for the real shortlist. Native behavior is unobserved by this diagnostic.

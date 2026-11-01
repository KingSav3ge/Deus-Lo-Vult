# Rhône height-edge diagnosis — no terrain correction

The inherited centre sample `[2975,693] → [2974,693]` rises from783.28125 to1566.5625 source metres. It is **not a corrupt TGA/HGT encoding**. The higher point samples a real hillside away from the frozen river curve; reducing it to force a monotonic river-centre metric would contradict the elevation evidence. No native raster or terrain candidate is written here.

Selected control: `.6` `c8881a316448547b57436c8ca2e889a7af652ec4`. Diagnosis branch: `dlva/map/rhone-height-edge-diagnosis`. Frozen current Main `.7` `4cac49448cf89e734ff06c945ae0b9a94c608cd2` has identical391 native entries and three geography contracts, as recorded in `evidence/CURRENT-MAIN-PARITY.json`. This map-byte parity does not transfer full source qualification between editions. The reproduction below deliberately retains the `.6` control metadata.

## Findings

- The actual8161×4081 type2/24-bit TGA, bottom-left storage, agrees exactly with all33,305,041 little-endian signed float32 HGT nodes. There are zero decode, nonfinite or sign failures. Declared land quantum is37.299105882 source metres; sea remains signed. `descr_terrain.txt` declares a0.5 fractal multiplier, whose native river application is unverified.
- The declared registration maps regional image centre `(x,y)` to physical node `(2x+1,2y+1)`. The Robin projection already includes the521-column crop. Raw XYZ Terrarium pixels use their documented centre offset; direct raw-tile sampling independently reproduces the frozen DEM node cache within0.001m.
- At the lower/higher native centres, frozen zoom5 samples are774.49/1547.97m, explaining the quantized native values. Finer raw zoom8 gives472.74/1782.78m. The separately retrieved official Swiss point-height service returns476.1/1811.2m.
- The nearest frozen Swiss river point to the high centre is3.80327 **projected** km away. There, native-grid bilinear interpolation is1065.24m, raw zoom8 is466.70m and the official service is460.0m. The bank transect shows coarse-grid valley blurring. Projected distances are not asserted to be local ground distances.
- A virtual two-pixel Rhône shortcut removes blue `[2974,693]`, adds `[2975,694]` and improves the centre-height metric, but worsens8 of1284 complete Swiss reverse samples and22 of533 Natural Earth samples. It is **rejected**. No shortcut TGA was saved.
- The independently qualified F03 route-only commit `d266ffc363c27898f2f65e463200e5105886a267` is immutable read-only context. Its four changes are reconstructed in memory and checked against its exact candidate hash; this inherited edge remains. Nothing is applied or stacked.

![Bank transect](evidence/BANK-TRANSECT.png)

![Rejected shortcut](evidence/REJECTED-SHORTCUT.png)

## Offline reproduction in an isolated checkout

Use Python3.11+ with `numpy`, `Pillow`, `pyproj`, `scipy`; `matplotlib` is needed only for figures. Preserve existing checkouts, loaded maps and unsaved editor work. Use a **new** clone/worktree at the pinned diagnosis commit, rather than updating the canonical working map. No editor or game launch is part of these commands.

```powershell
git fetch origin dlva/map/rhone-height-edge-diagnosis
# Replace <diagnosis-commit> with the exact published pin in the handoff.
git worktree add --detach C:/CodexScratch/dlva-rhone-diagnosis <diagnosis-commit>
Set-Location C:/CodexScratch/dlva-rhone-diagnosis
git lfs pull --include="data/**" --exclude="downloads/**,**/*.zip"
python -B regional-maps/rhone-height-diagnosis-v1/verify_capture_inventory.py
python -B regional-maps/rhone-height-diagnosis-v1/diagnose.py --source . --output C:/CodexScratch/rhone-diagnosis-new
python -B -m unittest discover -s regional-maps/rhone-height-diagnosis-v1 -p test_diagnosis.py -v
```

The output directory must not exist. `--source` and `--output` are required explicit arguments. The source is read only. Its391 native files, `.6` metadata, projection, frozen DEM and river references must match `inputs/baseline.json`; pointer text or a different edition is rejected. Existing committed reference archives are read without modification; no new archive is made. The optional public capture scripts are **not** run during offline verification.

Expected stdout and `DIAGNOSIS.json` contain status `DIAGNOSED_SOURCE_ENCODING_AND_BANK_ALIAS_NATIVE_RULE_UNRESOLVED`; `whole_grid_nodes_checked=33305041`, `decode_mismatches=0`, and `terrain_patch_written=false` appear in stdout. The full JSON contains `encoding`, `registration`, raw-tile receipts, three representative samples, two transects, nine hypothetical offsets, immutable F03 context, the official raw response snapshot and the rejected geometry experiment. Expect8 Swiss/22 Natural Earth regressions and `geometry_coverage_gate_passed=false`. All5 diagnostic regressions pass. These are source checks, not native qualification.

`evidence/FINAL-DIAGNOSIS.json` is the final recorded run. `evidence/DIAGNOSIS.json` is the preserved earlier run, before the explicit F03 context was added. Do not substitute the older report for the final one. `CAPTURE-INVENTORY.json` binds all input/evidence bytes, including the separately acquired Rhine pages.

## Sources and limits

The frozen DEM source/attribution and raw tile hashes are in the existing physical-map inputs and Rhône independent review archive. Terrarium zoom5/7/8 share one provider hierarchy; agreement is not independent surveyed accuracy. The official Swiss [point-height API](https://docs.geo.admin.ch/access-data/get-point-height.html) is a separate retrieval; survey ancestry and cross-datum sub-metre alignment are not certified. Captured public URLs, raw bodies, SHA256 and timestamps are in `inputs/official-height-samples.json` (©swisstopo).

Frozen Swiss river geometry is swissTLMRegio (©swisstopo); the independent comparator is Natural Earth10m rivers. Modern generalized geometry does not establish a medieval channel. Native engine river-mesh interpolation/carving, vertical/fractal transforms, rendering and navigation remain unknown. Centre-height and bilinear profiles do not establish physical flow, habitability, compilation or gameplay. Resolving the engine interpretation requires preserved, separately authorized native evidence; it is not grounds to flatten this bank.

## Separate next experiment: Alpine Rhine

`evidence/ALPINE-RHINE-GAP.json` is a **screen only**, not a qualified delivery. It identifies the separate35-node component anchored `[2997,683]` and virtual corner removal `[3005,674]` / addition `[3006,673]`. Its provisional reverse screen has0 losses across229 Swiss and551 Natural Earth samples. Full symmetric fidelity, protected masks, actual HGT, scope/reversal and cold independent-consumer gates still precede a candidate.

The17 raw Swiss pages and receipts are preserved in `inputs/alpine-rhine-swiss-reference/`. Acquisition used bbox `[8.6,46.5,9.8,47.55]`,200-result pages, offsets0..3200, and reached the first short page. There are3182 unique returned features. The initial exact selector requested `Rhein`/`Vorderrhein` and correctly found13/0; `SELECTED.json` preserves that result. The explicit subsequent provider-name selection `Rhein`/`Rein Anteriur` finds19 natural LineStrings/145 segments. It does not overwrite the original selection or invent connectors. Natural Earth's exact `Rhein`, rivernum105, River selector uses line indices1 and2 (50 segments); its separate lower/lake-outlet line0 is identified and excluded. Both selections are bounded modern reference evidence, not complete worldwide hydrography.

Any Rhine candidate must start separately from frozen Main `.7`, preserve F03/R01/J04 inactivity and pass its own current-source gates. Geography/topography/layer consistency remains before town/port placement, then faction territories. No location or ownership change is authorized by this diagnosis.

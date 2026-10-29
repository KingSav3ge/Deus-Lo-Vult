# DLVA V8 regional core and morphology review

Source-ready **review overlay**, based on the exact V8 archive at repository commit `37f4e4a5f7a3a7ea3cee656eaaddd5ead69d63c4`. Two new unassigned Ife and Benin core districts are separated inside the existing `DLVA8_EA_Gold_Coast_Bight_07_Region`. The existing district, town ID and position remain. This is a geographic editing proposal; it is not a certified set of dated political borders or a playable campaign release.

[Download the complete ZIP](DLVA-V8-ducal-morphology-review.zip?raw=true) · [Native PNG](map_regions.native.png?raw=true) · [24-bit uncompressed TGA](overlay/data/world/maps/base/map_regions.tga?raw=true) · [Independent checks](independent-verification.json)

![West African before/after](west-africa-split-preview.png)

## What changed

| Measure | Pinned V8 | Review candidate |
| --- | ---: | ---: |
| Canvas | 2762 × 1520 | 2762 × 1520 |
| Definitions | 1801 | 1803 |
| Active province RGB colours | 1783 | 1785 |
| Physical city markers | 1779 | 1781 |
| Physical port markers | 608 | 608 |
| Assigned regions | 547 | 547 |
| Geographic district catalogue | 480 | 482 |

Exactly **1,358 pixels** change inside a 3,010-tile parent footprint. All **4,195,230 external pixels** are exact. The retained parent has 1,652 tiles, Ife 1,036 and Benin 322 (areas include their town marker). Their maximum cardinal distances from their editing centres are 56, 45 and 21 tiles. Every original black town and white port pixel, affiliation, owner and town payload is preserved. Every source physical map and all four wasteland masks remain unchanged. The installed local map has independent edits and a different canvas; it was not overwritten.

The PNG is lossless RGB, with no labels, colour reduction, interpolation or palette remapping. It decodes to exactly the same pixels as the uncompressed 24-bit, bottom-origin TGA. Annotated previews and masks are separate files. `stable-id-crosswalk.csv` records all affected IDs, RGBs, centres and areas; the full baseline RGB catalogue and absent definitions are in `reports/`.

## Scale and historical evidence

The normal region unit is a duchy or comparable regional state, with selected important counties and city states represented separately. A change of dynasty, title or composite crown can reuse geographic regions. Concurrent independent cores must remain separately controllable. The HRE already contains many small districts: the nine examined core candidates have a median coloured area of 241 pixels. No blanket German subdivision or CK3 barony import is made.

[The Met's Ife history](https://www.metmuseum.org/essays/ife-from-ca-6th-century) supports a separate royal and urban centre. [The Met's Benin study](https://www.metmuseum.org/perspectives/benin-court-art-legacy) and [National Museums Scotland's Benin history](https://www.nms.ac.uk/discover-catalogue/the-court-arts-and-history-of-the-kingdom-of-benin) support a distinct Benin City court. [UNESCO's Abomey record](https://whc.unesco.org/en/list/323/) supports the later Dahomey royal centre. These establish reasons to preserve reusable cores across the mod's timeframe; they do not define the proposed internal frontier or authorize automatic historical ownership.

Public-domain Natural Earth 1:50m land provides the primary coastline reference. Its CRS84 vector, pinned commit, SHA256, fitted parameters, residuals and ten sensitivity variants are included. The main Ghana holdout RMS is 6.23 native tiles; a local Gulf fit gives 3.05. Model variation moves some core estimates about ten tiles. Across all ten tested fits, Ife stays in its new core, Abomey in the retained parent, Old Oyo in existing district12, and Benin in its new core (8 models) or unchanged district08 (2). No tested Benin position is assigned to Ife. These are sensitivity tests, not statistical confidence bounds. Kumasi, Kano, Katsina and further regional mappings remain explicitly unresolved.

The 351-entry registry coverage inventory distinguishes core reviews, aggregate/composite records, off-canvas centres and work still requiring spatial audit. **No registry entry is certified as spatially complete.** This package does not claim complete historical coverage of the whole map. See `analysis/regional-audit/README.md` for the exact reviewed subset and remaining priorities.

## Terrain morphology

CK3's geographic heightmap is 18432 × 9216, 16-bit grayscale; its packed atlas and indirection table have different roles. Their configuration contains no usable DLVA geotransform or metre calibration. The CK3 audit contains metadata and hashes, with no CK3 source images or game scripts. No numeric CK3 height transfer is made.

The V8-only morphology previews show ridges, valleys, existing encoded drainage and region edges. A strong source height discontinuity occurs at Africa image row954: mean jump 23.77 stored intensity units across continuous land, versus 2.85 for the next strongest nearby row. Blue/cyan drainage stops at row953. That artificial join is not interpreted as a watershed or political frontier. The new split lies farther south, uses V8's local relief, and leaves every physical layer intact.

![Africa morphology audit](analysis/ck3-analysis/v8-africa-morphology-preview.png)

## Method and validation

Within the original parent mask, a four-neighbour graph assigns each tile to its lowest-cost centre. Edge cost is `1 + 0.2 × absolute native grayscale-height jump`; exact ties prefer parent, Ife, then Benin. The old town and its full neighbour ring stay exact. Both new towns have eight same-region neighbours and source-positive height, grassland and no river feature. Gradients alter 39 assignments relative to unit travel costs. This is a deterministic terrain-informed design line, not an extracted historical boundary.

The builder passes 28 checks. A separate NumPy/Pillow verifier passes **65 independent checks**, including comparison of all 472 frozen files against the downloaded source archive, exact integer-cost reproduction, all 40 constrained core positions, connectivity, city reach, ownership protection, unique colours/IDs, localization/lookup keys and PNG/TGA agreement. Existing mixed-neighbourhood towns are retained and checked using the older published editor's voting rule; mixed colours alone are not treated as missing cities. Both reports are included.

To rebuild the candidate with Python3.12 and `method/requirements.txt`, supply a clean extracted copy of the pinned V8 archive:

```powershell
python method/build_west_africa.py --source "C:/path/to/ascendance-geography-factions-v8" --out "C:/path/to/new-review-output" --plan method/west-africa-refinement-plan.json
```

To create a separate complete editing copy, using the included overlay:

```powershell
python method/materialize_review.py --bundle "." --source "C:/path/to/ascendance-geography-factions-v8" --out "C:/path/to/new-review-copy"
```

The materializer verifies all 377 baseline active data hashes and every overlay input before writing, and requires a new output directory. It never modifies the source or installed game. The original release manifests remain baseline evidence and intentionally do not certify a modified review copy; `REGION-REVIEW-OVERLAY.json` records its actual data hashes. Release manifests, inventory and hard-coded release counts need regeneration when this review is integrated as a new release.

The baseline archive SHA256 is `a8edeed54bb3e4f7064a041373efe0ee09482d68c50f1beb0f98fa51b37ae14f`. This overlay cannot be applied safely by resizing it onto an edited map.

## Engine constraints

The [M2EX developers](https://pannoniae.github.io/rex/gettingstarted/faqs/) describe removal of major region/faction limits, but no numeric capacity guarantee for this canvas/count is established. The installed executable's inherited version resource does not pin its M2EX release. The map remains an editing fixture: new towns are unassigned and carry no new economic scenario payload. Map compilation, campaign loading, movement, AI/end turns and save/reload still require runtime validation with the exact engine build.

[M2EX wasteland documentation](https://pannoniae.github.io/rex/modders/wasteland_regions/) separates townless region semantics from terrain impassability. Existing broad Arctic, ice and desert areas stay exact. No new wasteland boundary or empty-land assumption is inferred from climate alone. See `analysis/engine-review/README.md` for formats, reader evidence and version limits.

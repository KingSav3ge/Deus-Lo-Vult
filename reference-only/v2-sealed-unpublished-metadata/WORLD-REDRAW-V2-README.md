# DLVA world-map review V2

V2 applies the requested vertical crop, adds a small eastern margin for Arabia's coastline and coastal sea, and opens the previously contextual lower part of South America. The frame is **4080 × 2040** region tiles on the same Robinson projection and the same projected pixel size as V1. Physical nodes are **8161 × 4081**; roughness is **8160 × 4080**. The crop is an exact slice of original columns **[521, 4601)**, with no geographic rescaling or raster interpolation.

## What is playable

All **119,726** previously contextual land tiles in the visible South American strip south of the old cut are opened. Thirty regional cores and eight coastal gameplay harbours cover the Andean coast/valleys, Titicaca, Bolivian and Brazilian interiors and the eastern coast. Existing regions and new districts meet through a64tile terrain-cost transition rather than retaining the inherited straight cut. Known habitation landscapes and major river corridors remain open.

The forest restriction is deliberately selective. **164 native tiles** in researched western/central Amazon interfluves are marked inaccessible, under the new townless `DLVA9_Amazon_Remote_Forest_Wasteland_Region`. They are grounded in sampled low-impact locations, a potential-forest envelope and conservative exclusions for known habitation. These patches lie north of the newly opened strip. Forest cover or low present-day population alone does not establish absence of past major habitation; uncertain southern forest interiors remain playable. This is a difficult-terrain gameplay interpretation, not a declaration of historically empty land.

The restriction preserves broad Upper Xingu, Upper Tapajós, Acre, Moxos, Upano, central/lower Amazon, Omagua and other documented habitation landscapes,961known earthwork buffers, major natural rivers/floodplains, current populated-place buffers and retained game centres/access routes. The exact mask, distances, study-locality coordinates and exclusions are audited in the method archive.

## Crop and continuity

The hand-drawn red lines supplied the crop guides. The eastern edge was then extended56native columns at your request. Oman’s eastern coast has about51projected tiles of sea before the frame edge. **Sur remains inside; Chabahar is retained on Iran’s Makran coast.** Bampur and Lashkar Gah also remain at their original registered locations. No shore or town was shifted to fit the crop.

The unassigned Attu centre lies outside the western crop, so its definition is retained inactive. All604V1ports and all547assigned towns remain. Surviving V1marker coordinates are exactly their former coordinates minus521in x. All region pixels outside the explicit South America review area are an exact V1crop. All old definitions remain byte-exact prefixes; the full scenario and religion/guild auxiliaries are preserved.

The review contains **1,835 definitions**, **1,805 towns**, **612 ports**, **547 owned towns**, **24 inactive definitions**, and **six townless wastelands**. All1,803original V8region identifiers remain. Of the24inactive definitions,18were already inactive in the supplied source,5are unsupported clipped-Pacific identities documented in V1, and1is Attu after the requested crop. New South American centres are unowned editing identities; they do not assign nations or assert that later colonial towns existed in1180.

The reconciliation integration remains **12religions and19guilds/310accepted triggers**. New religion vectors inherit suitable source templates or carry an explicitly uncertain editing default; no uniform historic conversion is asserted. Original resources/value/farming templates are retained for new districts rather than inventing industrial revenue.

## Files and checking

The complete ZIP is a separate editing copy. `data/world/maps/base/map_regions.tga` is the engine raster; `map_regions.native.png` is lossless and RGB-identical. The shaded previews use display colours and must not replace either region source. Physical maps, a new matching HGT, radar pictures and the sea-colour picture are included. The approved Panama/Nicaragua/Suez waterways and supported inland river harbours remain.

After extraction, install NumPy and Pillow and run:

```text
python verify_download.py --candidate /path/to/DLVA-world-redraw-review-v2
```

The portable checker verifies payload hashes, dynamic counts/dimensions, exact region RGB, every marker's local affiliation, V1survivor positions and ownership, signed heights and HGT/TGA agreement. Independent region and physical validators provide additional topology, crop and mask checks. Archive CRC/SHA256 and a fresh extracted-copy check are separate publication gates.

In Campaign Editor, select this copy’s `data` folder and `Ascendance_Editing`. Do not mix V1physical layers with the V2region map, restore the base game's old HGT, reuse a stale `map.rwm`, interpolate categorical RGB, or save JPEG. This workflow writes only review folders. The verified603-file frozen input snapshot remains available; the former installed V8directory became unavailable during V1work and was not restored or overwritten.

## Engine and historical limits

One exact RGB identifies each province; black/white markers require same-region coloured land neighbours. Tile centres lie at physical-node indices `(2x+1,2y+1)`. HGT stores an8byte little-endian dimension header and little-endian float32 rows from south to north. The paired TGA uses positive grayscale land and negative encoded sea; it decodes exactly to the supplied HGT. Town platforms flatten existing land nodes, leaving adjacent water unchanged.

The remote forest uses **impassable land `(64,64,64)`**, not the passable dense-forest colour. A separate `difficult-forest.npy` mask preserves its forest identity for preview and provenance. Original context/wasteland remains blocked; cold forest elsewhere is not automatically a wasteland. Waterways and wet green army crossings remain sea-ground with negative height. Current radar2 is1000×500RGB; its companion radar1 is500×250RGBA. Engine latitude metadata approximates geographic bounds under Robinson's nonlinear y relation.

The inherited vertical encoding quantizes land at about37.30m and sea at12.24m; low coasts and very deep bathymetry require declared clamps. A5km-scale DEM and representative regional centres do not certify surveyed medieval coastlines, exact town footprints or every historical frontier. Some Indigenous cores are broad locators; later colonial labels are date-qualified in the regional plan.

This is an **offline-verified editing review**. Actual editor loading, intended M2EX capacity, campaign movement/AI, siege/port access, save/reload and religion/guild behaviour remain runtime checks. The V1editor load attempt was incomplete due desktop input conflicts; no successful V2editor/game load is claimed. The published V1archives remain unchanged for comparison and recovery.

## Method and sources

The method archive includes exact frozen V8inputs, V1/V2count/crop contracts,31appended definitions,30core/8harbour proposals, current crosswalk and512-row geographic catalogue, RGB/component audits, source receipts, forest masks/exclusions, implementation and independent validators. Large public DEM caches and raw proprietary CK3/base-game assets are omitted. Reconstruct builder caches from the pinned source/stage receipts; `verify_download.py` needs no builder cache.

Physical geography uses Natural Earth, decoded Mapzen/AWS Terrarium metres and the correctly oriented Beck et al.1991–2020Köppen figure. Forest screening uses [RESOLVE Ecoregions2017](https://doi.org/10.1093/biosci/bix014), served by UNEP-WCMC; it does not use modern habitat-loss categories as historical population evidence. Sampled interfluves come from [McMichael et al.(2012)](https://doi.org/10.1126/science.1219982). Positive exclusions include [Peripato et al.(2023)](https://doi.org/10.1126/science.ade2541), [Casarabe/Moxos research](https://doi.org/10.1038/s41586-022-04780-4), [Acre managed-forest evidence](https://doi.org/10.1073/pnas.1614359114) and the cited regional/state-heritage sources. Survey limits and later counter-evidence prevent treating unsampled forests as empty.

See `GEOGRAPHIC-DATA-CREDITS.md` and the complete provider-attribution document for source terms. Large HGT/RGBAassets are delivered inside the lossless ZIP. Publication updates the existing review branch with a new commit and versioned V2archives; main, canonical repository data and published V1archives stay intact.

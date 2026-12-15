> Historical V3 method/audit document. Current native map corrections and counts are in CURRENT-BUILD.json and docs/RUNTIME_VALIDATION.md; this original method description is retained as provenance.

# DLVA unified world-map review V3

V3 applies the latest access rule to **the whole visible map**. Habitable land in eastern Eurasia, the northern margins, Africa, South America and offshore islands is assigned to normal regions. Forest, taiga, tundra, low modern population and missing archaeological observations do not independently make land inaccessible. The earlier 164-tile Amazon forest restriction is completely removed.

This is a separate source-ready **editing review**. New regional centres are unowned editing identities; this package does not populate a complete playable campaign or claim a successful engine load.

## Frame and continuity

The frame remains **4080 × 2040** region tiles, with **8161 × 4081** physical nodes and **8160 × 4080** roughness. It uses the common Robinson projection centred at 60° W. The requested crop is the exact original column slice **[521, 4601)**, including the later eastern margin for Arabia. No V3 coast, frame, geographic resolution or old marker position changes.

Oman's eastern coastline retains about 51 native tiles of coastal sea before the edge. Sur, Chabahar, Bampur and Lashkar Gah remain at their registered positions. The earlier western crop leaves the unowned Attu centre outside the frame; its identifier remains inactive. The approved wide Panama/Nicaragua and Suez passages, supported inland river harbours and wet green army crossings remain.

All **1,805 V2 towns**, **612 V2 ports**, the complete scenario and **547 ownership assignments** are preserved. V3 adds **39 regional cores and 15 coastal ports**. Including the earlier 30 South American cores and eight ports, the current review has **1,874 definitions, 1,848 visible region IDs, 1,844 town markers and 627 port markers**. There are 26 inactive definitions, including the now-empty context and former Amazon forest identities; four townless physical-barrier identities remain visible. All 1,803 original V8 identifiers and all 1,835 V2 definition records remain in their original order and as exact metadata prefixes.

## Accessible land and physical barriers

Of 3,234,974 visible land tiles, **3,116,866 are accessible** and **118,108 are physical barriers**. V3 opens 275,739 former context tiles and 240,271 former wasteland tiles, while adding 5,193 independently screened physical-barrier tiles on previously open land. Every inaccessible land tile must match the audited physical mask exactly; no residual context or forest-only blockage is permitted.

The mask contains:

- **91,561 permanent-ice core tiles:** agreement between Natural Earth glaciation and the modern Köppen EF class, narrowed inland and away from uncertain edges.
- **26,545 dune-core tiles:** eight named physical sand-sea/desert envelopes, eroded at least 50 projected kilometres inward and corroborated by arid climate, with positive access reservations removed.
- **Two extreme ridge tiles:** at least 5,500 m elevation, 1,000 m local relief and 300 m above the local mean. High plateaus and mountain valleys remain accessible.

These are conservative game-terrain interpretations, not claims that nobody crossed or inhabited a named desert. All existing towns and ports have 50 km positive access buffers; populated places, documented oasis landscapes, broad interpreted connectors, natural rivers and lakes receive additional protection. Connector geometry reserves access and does not reconstruct exact caravan roads. Ice-free coasts, uncertain terrain and all former forest restrictions remain open. The separate sea-navigation barrier is unchanged.

The barrier source is `terrain-audit/v3-habitability-audit/physical-barrier-mask.npy` in the method archive, SHA-256 `2400fa0b21467a9c4ea38861b3c683e27268d86e376ea8c3032cfa009aadc437`. Its reason mask, thresholds, positive protections, primary sources and independent consequences are included. Counts are native tiles, not equal-area measurements.

## Regional treatment

The new eastern cores distinguish oasis and river centres such as Samarkand, Kesh, Termez, Balkh, Ghor/Jam and the Syr Darya towns, together with inhabited Siberian and Chukotkan landscapes. Existing suitable identities extend into the southern African and Madagascar fringes. The 13 island cores cover Jamaica, Puerto Rico, the Bahamas, selected Lesser Antilles, Cape Verde, Tahiti, the Marquesas, Spitsbergen and the Line Islands.

Every one of 145 newly opened unseeded physical bodies has an explicit complete-body regional affiliation. Their 8,555 accessible tiles use bounded country/island geography or positive same-body V2 region continuity. The ledger records each actual cardinal land body, its pixel bounds, recipient, geographic evidence and pinned mask hashes. It never paints across ocean to manufacture a land connection. Some small islands are logical dependencies of a regional core; those affiliations do not assert a historical political frontier or a physical connection to that core.

Borders transition through a 64-tile terrain-cost review zone around changed access areas. Province city bodies and all 627 city-to-port paths are independently checked on same-region habitable land or approved wet green crossings. Exact RGB, local marker carriers and complete offshore affiliations are audited separately from the display previews.

The design aims at ducal-scale regional counterparts with selected important counties. It does not certify every historical frontier. Later colonial or Russian fort names describe dated phases within older landscapes, and modern locators do not establish medieval town foundations. Old Kandahar is an explicitly qualified near-edge proxy. Template resources, farming values and religious shares are editing defaults with stated uncertainties, rather than invented revenue or dated population censuses.

Religion/guild integration remains pinned to reconciliation commit `a8edf36e4d43105b7ed0c7ecd5c18440bd3407c8`: **12 religions, 19 guilds and 310 accepted triggers**. The full source scenario and integration auxiliaries are byte-preserved. The geographic catalogue now contains 551 entries.

## Native files and verification

`data/world/maps/base/map_regions.tga` is the exact engine RGB raster. `map_regions.native.png` is lossless and RGB-identical. Shaded PNG previews are display-only. The complete ZIP includes matching terrain rasters, signed HGT, radar pictures and sea-colour picture; all physical layers must travel together.

After extracting the native ZIP, install NumPy and Pillow, then run:

```text
python verify_download.py --candidate /path/to/DLVA-world-redraw-review-v3
```

The portable checker verifies payload hashes, dimensions, exact region colours, marker counts and affiliation, retained positions/owners, signed height/HGT agreement and the compact audited physical-access mask. Additional independent region, terrain and geographic reports are supplied. ZIP CRC/SHA-256 checks and verification of a fresh extraction are separate packaging gates. The method archive contains implementation, source receipts, baseline comparison inputs, masks and audit reports; large public DEM caches and proprietary CK3/base-game map assets are omitted. DEM caches can be rebuilt from their pinned acquisition receipts. Some full workspace reproduction scripts require the documented earlier checkpoints and public source downloads; the portable native checker needs neither.

In RTW-M2TW Campaign Editor, select this extracted copy's `data` folder and `Ascendance_Editing`. Use a new map cache when testing. Do not mix older physical layers with the current regions, interpolate categorical RGB, replace the supplied HGT with an old one or save categorical rasters as JPEG. No patch script or Git LFS checkout is needed to recover the native bytes from the ZIP.

## Engine constraints and remaining runtime work

One unique exact RGB identifies each province. Black town and white port pixels require registered same-region coloured land neighbours. Region centres correspond to physical nodes `(2x+1, 2y+1)`. The HGT has an eight-byte little-endian dimension header and float32 rows running south to north; its paired TGA decodes exactly to those signed heights. Town platforms modify existing land nodes without flattening neighbouring sea.

Inaccessible land uses ground RGB **(64,64,64)**. Dense forest is otherwise passable. Waterways and wet green crossings retain sea ground and negative heights. Radar2 is 1000 × 500 RGB; radar1 is 500 × 250 RGBA. Engine latitude metadata approximates bounds because Robinson y is nonlinear. Inherited encoding quantizes land at about 37.30 m and sea at 12.24 m, with declared low-coast and deep-sea clamps. The roughly 5 km projected grid cannot resolve every narrow valley, small island, surveyed town footprint or campaign-date shoreline.

This remains an **offline-verified editing review**. Editor loading, intended M2EX capacity, campaign movement/AI, port/siege access, end turns, save/reload and religion/guild behaviour require testing in the target runtime. The earlier editor attempt did not successfully load a candidate. No successful V3 editor or game test is claimed.

The 603-file frozen V8 input snapshot remains hash-verified. The former installed V8 path became unavailable during V1 work; this workflow did not restore or overwrite it. Only review folders and the authorized GitHub review branch are written. Published V1 archives and sealed local V2 archives remain unchanged. See `GEOGRAPHIC-DATA-CREDITS.md`, provider attribution and the method source receipts for provenance and terms.

# DLVA world-map redraw review

This review rebuilds the supplied nested V8 world map on one Robinson projection centred at 60°W. The region grid is **4800 × 2040**; height, ground, climate, fog and HGT nodes use **9601 × 4081**; roughness uses **9600 × 4080**. The current playable footprint is retained. Real land beyond inherited crop cuts appears as blocked context rather than an invented coastline.

All original 1,803 region definitions and settlement identifiers remain. The 547 assigned settlement ownership records and the complete current `descr_strat.txt` are preserved. Five unowned, unlocalized settlements on an unsupported clipped Pacific fragment, and their four ports, are retained as inactive source identities in a quarantine ledger. The output therefore contains 1,776 active towns and 604 ports. The four original townless wastelands remain; one additional townless context definition brings the total to 1,804 definitions. The three separate small Pacific island identities fitted conditionally to Galápagos are explicitly flagged rather than asserted to be proven.

## What changed

- Coastlines, lakes, terrain, climate and region anchors share one geographic registration. Greenland, Iceland, the Americas and Old World no longer keep different donor pixel scales.
- Normal province boundaries are rebuilt by four-neighbour terrain-cost growth from retained towns and ports. Elevation, slopes, rivers, protected marker carriers and necessary town–harbour connections shape this draft. Existing source borders are used for footprint, wasteland and offshore-affinity evidence, not stretched into the normal output boundaries.
- User-approved wide Panama, Nicaragua and Suez-area gameplay waterways connect the ocean basins. They are gameplay works, with a four-tile water footprint, rather than historical canal claims. Narrow natural straits receive only the raster repairs needed to preserve their connections. Supported legacy inland harbours keep terminal-connected navigable river segments; the Caspian remains a separate inland basin.
- Elevation uses one decoded-metre DEM transfer, and roughness uses one local-relief rule. Climate uses the correctly oriented Köppen source. Natural lakes and river references exclude modern reservoir polygons. CK3's packed height atlas is not copied into this map.
- Religion and guild definitions come from `integration/reconciliation-v2` at commit `a8edf36e4d43105b7ed0c7ecd5c18440bd3407c8`. The merge adds the branch's compatible 12-religion and 19-guild configuration, with 42 explicitly recorded arithmetic normalization repairs. The current scenario selection lists and settlement ownership are retained.

## Files to use

`world-candidate/` is the standalone editing copy. Its `data/world/maps/base/map_regions.tga` is the engine source; `map_regions.native.png` is a lossless RGB-equivalent convenience copy. The relief and boundary previews use a display palette and must not replace the exact RGB region raster.

Extract the complete review package into a separate mod folder. In Campaign Editor, select that copy's **data** folder and campaign **Ascendance_Editing**. The installed source is unchanged. Do not combine the new region raster with V8 physical maps, resize layers independently, substitute the base game's old HGT, or restore a cached `map.rwm`. Rebuild the cache only for this review copy with the intended engine.

## Engine constraints and verification scope

Each active region uses its original unique RGB, one black city marker, and its retained white port marker where present. Definitions, lookups and localization must move together with the raster. Region pixels require exact integers: no anti-aliasing, JPEG, colour management, interpolation or palette quantization. Image coordinates originate at the top-left; game coordinates are `(x, 2039-image_y)`.

Physical tile-centre nodes are `(2x+1, 2y+1)`. The HGT header stores width and height as little-endian unsigned integers, followed by little-endian float32 rows from south to north. The supplied HGT and TGA decode to matching signed heights; water, including artificial passages and wet green army crossings, remains below the sea plane. Town platforms flatten existing land nodes only. Green crossings permit army movement while their underlying water remains navigable water.

The editor's published canvas support and file-level checks do not prove campaign loading at this size. M2EX build limits, campaign pathfinding, AI behaviour, siege access, naval movement, save/reload and the new religion/guild behaviour require in-engine testing. The validation receipts distinguish completed checks from untested runtime behaviour. Use the intended M2EX setup; ordinary Medieval II assumptions are insufficient for this region count.

This is a coherent geographic editing draft, **not a certification of every dated historical frontier**. Existing identity density remains uneven, and generic source districts still require researched naming and political review. Long marker moves, conditional island registration and sparse-source alignment uncertainties are exposed in the audits instead of being silently treated as exact history.

## Method and evidence

The method bundle includes the grid/projection contract, source SHA256 receipt, regional RGB/component/area inventory, geographic registration and marker crosswalks, terrain and navigation source receipts, religion/guild compatibility audit, implementation scripts and independent output checks. Primary geographic sources are Natural Earth, decoded Mapzen/AWS Terrarium elevation and the cited Köppen–Geiger dataset. Modern place coordinates identify retained settlement anchors; they do not establish medieval administrative frontiers. See each source receipt for its exact URL, version/hash and interpretation limits.

To check an extracted download without any builder cache, install NumPy and Pillow, then run `python verify_download.py --candidate /path/to/DLVA-world-redraw-review`. This verifies the complete payload inventory, exact RGB source, marker affiliations, dimensions and signed HGT/TGA agreement. It does not launch or certify a campaign.

Reproduction uses Python with NumPy, SciPy, Pillow and pyproj. Run the staged source-registration and preprocessing tools before placement, then `build_world_regions.py --stage place`, `build_world_regions.py --stage partition`, final physical generation and the independent validators. Cache contracts include hashes: changing a geographic mask or marker placement requires rebuilding dependent physical outputs. The method archive omits large public DEM caches and generated NumPy preprocessing fields; acquire/regenerate them from the source and stage receipts before running builder-dependent validators. It includes the exact frozen V8 inputs as a separate nested ZIP. Generated native rasters, the portable download verifier and archived inputs support exact review of the delivered result.

GitHub publication uses a separate review branch and directly downloadable compressed packages. Large raw physical rasters exceed GitHub's ordinary per-file limit and belong inside the lossless archive, not ordinary individual Git blobs. The main branch and canonical source tree are preserved.

# One development map checkpoint

This directory records the single `85pct-r3-density14-geo5` trial. It contains
its current identity crosswalk and an exact RGB export of the generated region
raster. Native TGA/HGT outputs are not duplicated here. The working `data/` map
in Main remains unchanged; this is not a playable release or automatic overlay.

The trial preserves geographic coverage at 85% width and height: 3468 x 1734
cells, 6937 x 3469 physical nodes and 6936 x 3468 roughness cells. That removes
27.75% of grid cells, independently of province consolidation.

The fourteen original-grid retirements are applied before rescaling:

| Retired IDs | Carrier | Geographic district |
|---|---|---|
|23,21|19|Wessex and Upper Thames|
|27,22|25|Lower Thames and Sussex|
|961|26|Norfolk and the Fens|
|4|5|Eastern Scotland|
|6|8|Argyll and Clyde|
|13|14|Yorkshire|
|56,65|55|Normandy|
|67,68|66|Brittany|
|70|69|Anjou and Maine|
|2|709|Orkney|

These district labels describe geographic testing units, not legal duchies at
all nine dates. All 1874 definitions and stable native keys remain. The result
has 1834 visible regions, 1830 towns and 615 ports; Britain's mainland changes
from 30 to 22 regions. Fourteen retirements are only 0.76% globally and do not
finish the requested intermediate density. Further supported consolidations
remain under review; significant polity and strategic exceptions stay distinct.

All fourteen retired settlements are recoverable in three scenario variants
(42 complete payloads). Ten retired harbors and six port rebindings retain
provenance. The 5600 placeholder population per variant was archived, not summed
into retained towns. Actor and unit bytes are preserved. Orkney's western area
uses an explicit provisional Norwegian 1180 fixture assignment; this does not
assign later bookmarks or change actor nationality.

After scaling, four town markers are relocated to Dumbarton, Winchester,
Kirkwall and Lancaster, and Uppland's harbor moves to its coast. All five have
featureless static land-path proxies to their current harbor or town. Kirkwall
now shares its harbor's island; its former northern island remains physical
land and loses only its misplaced marker. Native navigation remains untested.

All 24,064,453 physical nodes decode exactly. The 1830 land-only town platforms
retain their declared source or qualified geographic-site levels, including
Lancaster's 37.299 m level rather than old Galacum's 298.393 m level. Every
14,739,766 water node is unchanged. The new sites preserve legitimate water
stencil nodes; no channel, bridge or mountain flattening was invented.

Bounded checks pass: 12 geographic, 11 physical, 11 final assembly/localization
and 19 launcher/profile/placeholder checks. Integrity preflight verifies all
391 real files, 89 decoded TGAs and zero LFS pointers. The preview is a file
export, not evidence of actual editor rendering.

All 179 prior directional-budget exceptions remain documented: 178 retained
cities and one retired case. The budget is an experimental comparison, not an
established engine movement limit. Priority visual/topographic reviews remain;
no failed comparison was relabeled a pass or repaired by arbitrary lowering.

The global consumer-inventory action was rejected by automatic approval review
with `blocked by policy`; it remains stopped. Actual editor opening and native
cache, navigation, campaign, turn, save and battle checks are separate unrun
gates. This trial is unadmitted and is not described as a finished whole map.

Quarterly authoring policy is separate from native activation. Existing native
fixtures remain 1180 summer / 0.50. Intended starts are 1066, 1096, 1185, 1220,
1280, 1337, 1378, 1415 and 1444; all 54 official unknown starting fields remain
null. The local test folder uses technical name `Deus_Lo_Vult_Ascendance` and
display name Deus Lo Vult Ascendance. The established working build is preserved.

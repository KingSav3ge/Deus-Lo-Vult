# One development map checkpoint

This directory records the **single** `85pct-r2-geo1` development candidate.
It is an isolated planning/validation checkpoint, not a second active map or an
installable runtime. The working native map under `data/` is unchanged.

The candidate keeps the original geographic coverage and uses a 3468 x 1734
tile grid, 6937 x 3469 physical nodes and 6936 x 3468 roughness cells. Each linear
dimension is 85% of the baseline; this reduces grid cells by 27.75%, not province
count. Native raster outputs are deliberately not duplicated here.

The implemented original-grid consolidation is the first three-pair batch:

| Retired native province | Retained province | Principal/port disposition |
|---|---|---|
|23 Berkshire|19 Gloucestershire|Gloucester and its port retained|
|27 Essex|25 London|London retained; existing Essex port reassociated without moving|
|961 Durovigutum|26 Norfolk|Norwich and its port retained|

The global visible count changes 1848 -> 1845, town count1844 -> 1841, while all
1874 definitions and625 ports remain. Britain's mainland30 -> 27 is a first
batch only. It does **not** fulfill the requested intermediate density: more
detail than vanilla, meaningfully less fragmented than the prior DLVA layout.
Further connected duchy-scale districts and justified smaller exceptions remain
under review. Reading, Colchester and Durovigutum retain full secondary-site
provenance;1200 placeholder population was archived rather than silently summed.

The generated candidate preserves520 river components and218 crossing sites.
Source-covered coast corrections restore the118 inhabited landmass partitions,
separate the affected islands, reconnect mainland fragments and restore the
affected water bodies. The record distinguishes minor quantization losses from
named/protected and port/river dependencies.

Post-scale geographic corrections move Lancaster's marker within region960 to
its referenced Castle site and move Uppland's port within region35 to its coast.
Four additive localization mappings display Northallerton and Lancaster while
preserving legacy internal keys. In particular, the key `Lancaster` in13 is
still an internal alias; its display is `Northallerton`. Height files are not
edited by these geographic corrections. City960 has an explicit new-site level
exception; old scale-stage source-level checks are not misrepresented as checks
of its relocated site.

`STATUS.json` binds the exact candidate, current crosswalk and preview. The
crosswalk is a development map input, **not** certified ownership for nine
historical starts. Existing owners and unresolved blanks remain provisional.
The preview is exported from the actual 3468 x 1734 region raster; it is not the
separate pre-scale4080 x2040 review illustration.

Completed scale-stage checks include19 topology,13 physical and9 independent
manifest/height-recipe checks; all391 native files and89 decoded TGAs pass the
local integrity preflight. Fresh-process hash-only reconstruction reproduces the
height pair, climate, fog and roughness on the same Windows executor.

This remains **unadmitted**. The179 directional slope reviews, further regional
consolidation, Orkney and unmarked region-fragment questions remain explicit.
The global consumer-inventory action was rejected by automatic approval review
with `blocked by policy`; it was not retried through another route. Current
post-scale output review and editor/native cache, navigation, campaign, save,
turn-cycle and battle checks are separate gates. No100% or gameplay claim is made.

The requested four-turn year is a calendar target, not an activated setting.
Campaign/event/calendar owners must reconcile one producer and persistence before
changing it. Intended1066/1096/1185/1220/1280/1337/1378/1415/1444 starts must not be
confused with the1180 development fixture or old1428 research.

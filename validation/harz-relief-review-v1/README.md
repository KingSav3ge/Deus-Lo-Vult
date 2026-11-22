# DLVA Harz offline review tools

Python 3.10 or later, standard library only. Run from this directory.

```sh
python -B -m unittest -q
```

## Preview

```sh
python -B harz_relief_preview.py --mod-root READONLY_ROOT --runtime-crosswalk CROSSWALK --imperial-sha256 IMPERIAL_SHA --editing-sha256 EDITING_SHA --format svg
```

Provide both exact Summer 1180 scenario hashes and the pinned map and
crosswalk inputs. The SVG goes to stdout and shows the modeled relief and
unresolved route coverage. Use `--format json` for the coordinate and mask
receipt. Preview nodes remain unadmitted.

## Preflight and optional delta check

```sh
python -B harz_preflight.py --mod-root READONLY_ROOT --runtime-crosswalk CROSSWALK --review REVIEW.json --review-sha256 REVIEW_SHA
```

Supply the reviewed `dlva-harz-route-review/1` receipt bound to the map, both
scenes, and registered same-build route and approach evidence across all 459
tiles. See `review_exclusions` for the schema and the synthetic preflight
test for its layout. Uncovered, contradictory, or ambiguous tiles hold.
Fixture data represent tests only.

Add `--height-delta DELTA.json --height-delta-sha256 DELTA_SHA` to check
a `dlva-harz-height-delta/1` sparse proposal. It names the raw bottom-left
high-node coordinates, exact old and new complete words, and full preimage
and expected postimage hashes for each supplied height layer. The guard
hashes the virtual result without writing a raster and checks all incident
tiles against the approved footprint. Shared edge and corner nodes count for
every incident tile. Exit 2 is a hold. `CLEAR_OF_REVIEWED_FOOTPRINTS`
means only the supplied sparse delta cleared that footprint check.

`STAGING_BASELINE` in the guard pins **evidence ancestry** to
`8854a202a38c710904e1ddd79a5a530b8ef3c671`. Preserve it if these files
are added to a later validation commit. It does not identify the commit that
contains this guard. The packet is for source review and includes no native
rasters, route captures, or save data. Same-build route and approach evidence
is still required for real clearance. Post-edit slope safety, native movement,
and deployment approval are outside the checks.

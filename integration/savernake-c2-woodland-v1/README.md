# Savernake woodland, 1180 campaign

Adds Sparse Forest along the existing Savernake woodland near Gloucester. The patch changes 43 original campaign ground bytes around 14 logical tile centres. It preserves signed heights, climate, rivers, routes, settlement markers, and region ownership. It needs no new or donor assets.

The source is the exact approved Cranborne + Vendée C2 ground baseline. This optional component does not replace the canonical authoring raster and must not be applied to any other ground baseline. Preview the forward or inverse result without writing:

    python -B replay.py path/to/map_ground_types.tga
    python -B replay.py path/to/map_ground_types.tga --inverse
    python -B -m unittest -v

The ledger keeps its initial offline-only disposition for provenance. The later native result is in `NATIVE-RETURN-PAIR.json`. Matched fresh Spring 1180 England runs A53 and B54 confirmed visible woodland at comparable camera angles. Gloucester's 202 Town Militia completed the same eight verified orders in each run, including the last return edge, all in turn one. This checks reachability, not equal movement cost, battles, end turns, or save/reload. The trial left the five existing saves, height providers, and runtime files exact. Both compiled caches matched the previously independently checked cache pair; neither cache is distributed.

The source transaction is intentionally separate from QA and installation. No full map body, game files, logs or screenshots are distributed.


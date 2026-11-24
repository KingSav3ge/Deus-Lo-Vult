# World height inventory and annotation triage

Run from the canonical source tree with independently recorded file digests.
The command writes deterministic JSON to stdout. Exit 0 reports successful
inventory and annotation parsing. Exit 2 refuses inconsistent or malformed
inputs. Every expected ordinary region remains pending separate review.

```sh
python -B tools/review_world_height.py --current DECLARATION_SHA=current.json \
  --census CENSUS_SHA=census.json --annotation ANNOTATION_SHA=region-note.json
python -B -m unittest discover -s tests -p test_world_height_review.py -v
```

The expected ordinary, protected Wasteland and inactive ID sets come from the
tracked `RUNTIME-REGION-CROSSWALK.json` at Main `6e2670bb3aa206db25cd339f2a3cbe9771090e17`.
The command pins that exact file independently of the declaration and the
census. Wasteland takes precedence over the active flag. Duplicate, missing,
unexpected, or differently classified IDs are refused. A later legitimately
changed registry requires an independently reviewed authority update.

- **Declaration** uses `dlva-world-height-current/1`. Supply `source_pins`
  with the reported installed digests for `regions`, `crosswalk` and `hgt`.
  For comparisons of annotations, supply `native_pins` with `height_tga`,
  `features`, `ground`, `engine`, `imperial_scene` and `map_cache`, and
  an optional `run_id`. Use `null` for an unavailable native pin map.
- **Census** uses normalized `dlva-world-height-census/1`, `epoch: current`,
  the same installed `source_pins`, grid `[3400,1540]` and frame
  `southwest-bottom-origin; x-fast`. The `rows` contain
  `[region_ID, active|inactive|wasteland, ordinary_logical_tiles]`.
  The `nonregion_pixels` keys are `sea`, `town`, `port`,
  `unregistered_nonreserved` and `unregistered_color_count`.
  The `marker_join` objects for `town` and `port` each contain `extra` and
  `missing` counts. Counts must partition the declared grid. Per-region tile
  counts, coverage extents and marker joins remain reported values. The command
  does not reopen the raster or authenticate the install.
- **Seams** stay `inventory_pending` with a null required count. A declaration
  can carry optional `seam_ids` as unique, unreviewed hints. Missing, empty and
  partial hints leave the denominator unknown. There is no controlled complete
  seam plan in this source baseline. The existing `audit_height_seams.py`
  command remains available for numerical diagnostics.
- **Annotations** are optional pinned JSON objects using the previously proposed
  `dlva-world-height-region-observation/2` schema and a known `region_id`.
  Repeat `--annotation` for multiple objects. Declared source, census, native
  and run label mismatches are flagged. The known empty-byte hash is flagged.
  All annotations and references remain unreviewed. The command neither opens
  nor interprets referenced artifacts. Claimed scopes, statuses, movement
  labels, approvals and matching digests earn no review priority or acceptance.

This tool has no region, seam or global completion output. An independent
reviewer must adjudicate real evidence and establish seam-plan completeness
separately.

# Research queue for unassigned settlement seats

Use [QUEUE.csv](QUEUE.csv) to assign research batches for the 1,152 seats whose Alpha 1.15 census records show an explicit Imperial `slave` carrier, an unset crosswalk owner and an absent Editing settlement. Each row uses one stable ID. These are structural conditions in a playable scenario and an editor scene. They establish no historical transfer, custody or territory.

| Starting evidence | Seats | First work to assign |
| --- | ---: | --- |
| Exact world-redraw region and seat join, with an existing catalogue group | 481 | Check the named district for a dated locality. Record whether the authored centre represents a historical place or an editor district. |
| Exact affinity ledger ID and region join, without a catalogue group | 5 | Check the ledger’s named land context and establish the dated locality. |
| Current source keys and game marker only | 666 | Find a source with a locality and enough geographical context to distinguish it from namesakes. Leave real-world coordinates unresolved while that work is open. |

The 18 seats with both catalogue and affinity entries retain both references and are counted once in the catalogue group. Group codes come from the existing map catalogue. Affinity labels can describe provisional physical or editor relationships. Neither supplies a historical frontier. The queue copies game markers in the declared 3,400 × 1,540 frame. It does not back-project them, guess a missing coordinate, use modern borders, or attach modern polities to seats.

## Work a batch

1. Filter by `location_partition` and `next_research_step`. Give the 27 rows marked `DISAMBIGUATE_PLACE_BEFORE_DATED_RESEARCH` a place-identity check before researching custody. `shared_seat_name_ids` names the other active records with the same normalized seat key or caption. Join on stable ID and region key, never on display name alone. The 27 rows share 12 labels. Matches use Unicode NFC, case folding, underscores as word separators and collapsed whitespace. They preserve accents and punctuation. A key/caption variant and a distinct map catalogue label are lookup aids. The checked-in Anatolian annex is a limited alias screen. Its explicit mapped IDs 347 and 756 are outside this queue.
2. For the runtime dependency check, match stable ID, region/seat keys, coordinate frame, and the selected region, scenario and caption providers pinned in [SUMMARY.json](SUMMARY.json). For the 324 rows with port markers, identify the port host independently of the town or an apparent namesake. Where future work requires raster validation, record the exact source, cell or port witness and provider. The queue records these dependencies but executes no resolver, raster replay or native game test.
3. For historical evidence, record source, locator, original toponym, date or defensible range, and a reason the evidence refers to this seat. For the 14 April 1180 Julian design opening, distinguish direct seat custody, superior title, occupation, urban privileges and control of the surrounding territory. Keep uncertainty explicit where a source establishes only a broader district or different date. Leave ownership proposals for a separate review.
4. Use `historical_worklist` to find existing work. Fifteen queue IDs intersect the separate 107-ID worklist. That status changes neither the location partition nor the required research. The queue adds zero historical reviews. “Outside” refers only to those seven pinned historical inputs.

## Reproduce

Run with Python 3 and a local Git object store containing the Alpha 1.15 commit and tree recorded in `SUMMARY.json`. All inputs come from that commit, including the two caption providers. The generator needs no network or game files beyond the pinned source records it reads.

```sh
python3 -I -S -B research_queue.py --repo /path/to/authoring --check
DLVA_QUEUE_TEST_REPO=/path/to/authoring python3 -I -S -B -m unittest discover -s . -p test_research_queue.py -v
```

Use `--write-new /path/to/absent-output-directory` to generate a fresh CSV and JSON pair. A repeated output path is refused. The comparison is byte-for-byte and the CSV is ordered by stable ID.

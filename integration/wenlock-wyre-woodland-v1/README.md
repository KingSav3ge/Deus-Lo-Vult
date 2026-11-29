# Wenlock–Wyre woodland

Thirty ground words change by one byte each across six fine-grid centres and
18 incident logical tiles. Both height providers stay byte-exact. The 61
Brescia, 46 Comminges and 70 Pays d’Ouche ground words are disjoint and
protected. The change follows the Atlas terrain ledger for this dry shoulder.

The read-only replay requires the post-Pays d’Ouche ground
`3bca96cc1ccdadc8f120ac6281135e95175788d6e737bd178cce704615db9dbd`,
the published post-Norwich Imperial scene and the exact remaining providers in
the ledger, including the accepted height-file timestamps. The virtual result
is `338767c7abc0f5cc352c6cfd96acf880472edba98f8b4b0261c3450fc3e84772`.
The inverse restores the post-Pays d’Ouche ground hash exactly.

Use the guard when the existing idle receiver is at the pinned predecessor:

```sh
python -B replay.py "/path/to/existing/mod"
python -B -m unittest -v test_replay
```

The optional archive test uses an existing retained `1180-observed` payload
when `DLVA_WENLOCK_ARCHIVE_ROOT` names that directory. This distinct archive
checks virtual forward/inverse and crop pins. See `SOURCE-REVIEW.json` for
the archival proof and the published Norwich scene-pin change.

The coordinator’s native A87/B88 checks matched England’s ordinary one-tile
Shrewsbury move from (2288, 1147) to (2287, 1147). B88 compiled exactly 30
ground class changes, with new groves visible at the target and the nearby
quiet control unchanged. Both height files and five existing saves stayed
byte-exact. The test was restored before permanent MSI installation. The
tested route is outside the edited footprint. Battle and end turn remain
untested. Exact native evidence pins appear in `NATIVE-ACCEPTED.json`.

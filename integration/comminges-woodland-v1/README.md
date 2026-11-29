# Comminges woodland

Adds sparse woodland on the dry Comminges shoulder southwest of Toulouse. This is ground dressing, not a height, ownership, settlement, port, or route change. The [Haute-Garonne landscape atlas](https://paysages.haute-garonne.fr/unites-paysageres/les-collines-du-comminges/) supports the regional character; this patch does not assert exact 1180 field boundaries.

Apply the forward entries from the exact Brescia receiver in `COMMINGES-LEDGER.json`, or inverse entries from its exact candidate. Only `data/world/maps/base/map_ground_types.tga` changes: 46 BGR words, 70 changed bytes, 11 logical centres and 20 incident tiles. Offset: `18 + 3*(6801*y+x)`, with direct stored rows. The 61 Brescia words are retained. `python -B replay.py <mod-root>` is a **read-only pre-apply check** for the exact baseline: it validates the pinned map and opening inputs and computes before, after, and inverse hashes without copying the raster. The ledger predates native testing; see NATIVE-ACCEPTED.json for the installed disposition.

M2EX rebuilt the cache and exposed exactly 46 changed ground classes, with the rest of its terrain-class body recoverable by virtual inverse. At matched ordinary camera framing the edited centre showed new groves; the quiet reference centre remained open. In both fresh unsaved France sessions, a developer console switch to Toulouse let Alain walk normally from (2394, 991) to (2395, 991). This is a matched off-footprint route diagnostic, not direct Toulouse picker qualification or evidence of identical numeric movement costs. The faction switch presented different incidental opening events between sessions. It proves neither an on-footprint movement comparison nor a battle, end-turn, or save/reload test.

The candidate exited normally and was restored before being applied permanently to the single installed build. All five existing saves were verified unchanged, both height providers retained their original bytes and priority, and no generated map cache was kept. This patch does not increment the release version.

## Exact single-file transaction

Run from this directory against an explicit, existing ground file:

```sh
python -B apply_ground.py verify /path/to/data/world/maps/base/map_ground_types.tga
python -B apply_ground.py apply /path/to/data/world/maps/base/map_ground_types.tga
python -B apply_ground.py inverse /path/to/data/world/maps/base/map_ground_types.tga
```

`verify` is read-only and recognizes either exact endpoint. `apply` requires the
post-Brescia SHA-256 `9adc3ed88bb48624b86472234293db2458944c58690ae153c4b6a49342e96fa3`.
`inverse` requires the accepted Comminges SHA-256
`1807a41000d342375153477eeb4752cb400453e3cfe4450bec5640daf80b09af`.
Both directions check the complete file and projected destination digest before
writing. They check the unchanged 61 Brescia words, write the accepted BGR
words in place, flush the file, and verify the exact destination. The command
requires the committed Comminges ledger, native receipt and sibling Brescia
ledger. The older observed-profile raster uses a different whole-file
preimage and fails this command. The existing `replay.py` remains the wider
provider and terrain preflight for the exact pinned receiver.

Keep the receiver idle throughout writes, including the game and any other
file editor. The writer takes an exclusive file lock. This is an in-place
operation, so a process or machine interruption can leave a mixture of the
two images. On an ordinary write error the command attempts to restore and
verify the exact pre-operation bytes. For an interrupted partial image, run
`python -B apply_ground.py recover /path/to/map_ground_types.tga`. Recovery
requires every byte within the accepted words to match one of its two known
values and both whole-file projections to match the pinned endpoints. It
restores the post-Brescia image. An exact Comminges image uses `inverse`
instead. Keep normal map-cache handling separate from this transaction.

The command uses Python 3 and requires a regular, singly linked target on a
filesystem with file locking and memory-mapped reads. It emits its receipt to
stdout. It does not create a journal, raster copy, runnable build, or cache.

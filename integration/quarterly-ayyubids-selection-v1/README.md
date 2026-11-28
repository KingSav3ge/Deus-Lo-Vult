# Quarterly and Ayyubid 1180 selection

For the playable selection with the London, York and Rouen garrisons, use the
[single-command quarterly and garrison target](../england-garrison-parity-v1/SELECTION.md).
The command below recreates the earlier A13 selection for historical replay
and inverse checks.

`quarterly-ayyubids-1180-v1` recreates the nine-path selection from private
Main `cbf424a517e55d36e036449373b76a2062060477`. It invokes the existing
quarterly provider plan with all four options and admits the four shields
through a temporary, plain canonical source export. The Ayyubid verifier
sees only its own attachment. Its inverse restores the entire 1,237-file
plain export before the two verified sparse outputs are combined.

From the component directory, pass a hydrated source checkout and fresh
scratch destinations outside the checkout and game. The temporary plain
export is source-only and can be built in a cloud scratch filesystem with
space. The result contains nine mod-relative runtime bodies under
`runtime-delta/` and one root-level `RELEASE-PROJECTION.json`.

```sh
python3 -B compose.py --root /path/to/dlva --output-new /scratch/quarterly-ayyubids-1180-v1
python3 -B compose.py --root /path/to/dlva --output-new /scratch/inverse \
  --reverse-package /scratch/quarterly-ayyubids-1180-v1
python3 -B -m unittest -v test_compose
```

A later Main descendant can recreate the same selection when the producer
files and their exact source input contracts still match. The manifest records
the actual Git head. The inverse requires the same head and receipt inputs.
The default exporter, historical policy, and producer checkout stay untouched.

## Checksum profiles and rollback

The canonical profile lists all nine exact source preimages and outputs.
For the five quarterly files, the inverse writes their original bytes
under `restore/`. For the four FE48 additions, `INVERSE.json` specifies
an exact postimage condition for removal and requires absence afterward.
The inverse verifies the whole forward package and never deletes its
contents.

The coordinator supplied an independent readback of all nine installed
postimages before launching the A13 cold production check, under its
executable, preferences and saves guard. The A13 observation records the
Imperial before and after pins and the native log SHA-256
`47820da5f63b6d2e0cc012028fb2a88a4b9fb059c625453ca860117846abf4a8`.
The installed Imperial scene and two picker mirrors differ from the
canonical outputs. The earlier trial receipts remain separate and retain
their own preimage evidence. The A13 observation does not supply an
independent before/after deployment receipt for every path.

To include a complete independent MSI readback, pass both
`--installed-receipt` and its independently retained
`--installed-receipt-sha256`. Use a JSON object with schema
`dlva-quarterly-ayyubids-installed-readback/1`, the pinned `source_commit`,
and `files` keyed by all nine mod-relative paths. Each row contains a
`before` and `after` object with `bytes` and `sha256`. Use `"absent"`
for the four FE48 before values. Supply the same receipt for inverse
generation. This records and compares the independent profile. It
cannot change canonical output bytes or authorize applying them to MSI.

The official install remains a separate, explicit operator action. Before
any authorized restore, compare all nine stopped target paths with the
exact installed postimages and apply the independently retained MSI
preimages. Remove only the four proven additions if their hashes match
and their original absence was recorded. Refuse unknown drift, mixed
states and competing providers. The supplied canonical restoration bodies
apply to the canonical profile. No runtime launch, MSI write, version
change, or default activation is part of this projection.

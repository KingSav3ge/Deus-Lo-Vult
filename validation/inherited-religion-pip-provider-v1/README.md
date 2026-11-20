# Inherited religion pip provider metadata receiver

Reviewed authoring base is `4522aa5dcb246e6738b55109c4238a490b39de03` (tree `aadef2775273d36ee90d0e54d8688d2301b09685`) on `codex/alpha11-source-sync-20261120`. The receiver uses the exact 3,067-byte `reports/dlva-cycle1/DLVA-FIVE-INHERITED-RELIGION-PIPS-EVIDENCE.json` from that base. SHA-256 `70c40e129a3fdc5c5296cbd5c736569a402e0cf9167888746dd59961baa79433`.

The five `data/ui/pips/pip_<religion>.tga` paths have historical 1,068-byte loose-body pins. Integration's Cycle 1 intake reports absent loose copies at both current roots. The historical capture pins containers under `packs/` without per-member records for these paths. Actual packed membership, current effective lookup, case and override precedence, and rendering are unresolved. An empty candidate array means no packed member record was supplied. Even a matching supplied body pin remains a metadata comparison.

## Supply a receipt

Use schema `dlva.assets.inherited-pip-provider-receipt/1`, exact `review_base` commit/tree, and `kind` of `supplied_metadata` or `synthetic`. Supply `context.receiver_sha256` and `context.config_sha256` from the receiving epoch. Include one `rows` entry for each of `catholic`, `orthodox`, `islam`, `pagan`, and `heretic` with the exact `lookup_path`. Set `game_loose` and `mod_loose` to a `state` of `present`, `absent`, or `unobserved`, plus a `body` pin only for `present` (otherwise use JSON null). Supply `packed_candidates` as an array.

For one actual packed-member join, Integration needs a receipt from an authorized read of a selected receiver: `layer` (`game` or `mod`), exact root-relative `pack_path`, `pack_pin`, `index_record_pin`, exact `member_path`, and `member_pin` of the uncompressed file. Every pin has positive `bytes` and lowercase `sha256`. Use the exact per-member index record supporting the member path and its link to that container. A pin for a whole archive, a filesystem name, or a known loose hash alone cannot establish membership. Provide the original independent receipt hash separately. The receiver checks input hashes, structural consistency and historical equality. Source provenance and the accuracy of externally supplied pins must be established by the receipt producer. A native lookup observation would be separate evidence.

From the repository root, run:

```sh
python3 -I -S -B validation/inherited-religion-pip-provider-v1/receive.py \
  --reference reports/dlva-cycle1/DLVA-FIVE-INHERITED-RELIGION-PIPS-EVIDENCE.json \
  --receipt /path/to/provider-receipt.json --receipt-sha256 RECEIPT_SHA256
python3 -I -S -B -m unittest discover -s validation/inherited-religion-pip-provider-v1 -p test_receive.py -v
```

For a detached replay, set `DLVA_PIP_REFERENCE` to a path holding the exact pinned reference. The receiver reads only the two supplied JSON inputs and prints the disposition. It does not open packs or art. All synthetic results leave the preview held. The candidate consists of three new validation files, which reverse with `git apply -R add-only.patch` in the isolated receiving tree.

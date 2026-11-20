# Receiving preflight for source sync and playable payloads

This proposal is based on private branch `codex/alpha11-source-sync-20261120`,
commit `4522aa5dcb246e6738b55109c4238a490b39de03`, tree
`aadef2775273d36ee90d0e54d8688d2301b09685`. That checkout has 1,364
selected inputs / 179,281,389 bytes, 414 native files and 40 provider routes.
The selected-input binding is
`13e0268c5968d66ecc073293833b958d7d790588276eccea512baa77daae41b5`.
`reports/source36-sync/AUTHORING-INPUTS.json` hashes to
`3cec7fbead15d6a295019f26f32d3f766e391491e2879408dcc8f28fd647b423`.
`reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json` hashes to
`7e4933e052833719f7b592e96914d3ced32e4acdfdd3f553f4abc81932baacc7`.

The playable baseline is the previously tested Alpha 1.0 MSI payload. The
coordinator's original M2EX 1.5.3.0 run observed main menu, fresh England
Summer 1180, a manual save, playable Winter 1180 and reload of the identified
save to Summer 1180. This proposal neither repeats that run nor claims later
turn persistence. The April 14 Julian design preview, native height A/R and
region-ownership work remain held.

## Operator and evidence flow

1. On the authorized Systems Linux receiver, validate the exact candidate
   parent, trees, forward patch and inverse, and use the normal
   `python -B tools/verify_current.py --root .` and
   `python -B tools/run_current_source_tests.py --root .`. Record an independent
   pass bound to the candidate and its receipt. For source parity, read the
   exact private GitHub ref and remeasure selected inputs and ordinary clean
   status on both the existing cloud and MSI authoring checkouts. Preserve the
   prior ref and combine all lane receipts before publication.
2. Bind the actual playable receiver separately. Use the existing MSI
   operator's approved read-only process query, file/hash and attribute checks
   to identify the closed game, exact resolved mod root, game root, supported
   cfg launch path and hashes of the executable, declared DLLs and cfg.
   `Get-Item -LiteralPath`, `Get-FileHash -Algorithm SHA256 -LiteralPath` and
   `Get-Process` can contribute to the receipt without executing M2EX. Preserve
   exact spelling and check root/target reparse status and receiver identity
   with the existing local operator tools. The official cfg launch route
   resolves `@mods/<folder>/<file>.cfg` from the Medieval II root. It identifies
   the intended launch inputs and supplies no write isolation.
   [M2EX running mods](https://pannoniae.github.io/rex/gettingstarted/running-mods/)
3. Use a fresh default-stream inventory in the same exact playable payload
   scope as its accepted receipt. Measure every payload row and account for
   extras under the scope rather than silently filtering new files. Include
   checked exclusions and separately account for save/cache/log/settings
   routes. In `tools/capture_runtime_identity.py`, the read-only
   `file_identity`, `hash_tree` and `inventory_digest` primitives describe
   the existing hashing approach. Its **full CLI** binds older root
   manifests and a legacy executable admission and is not an Alpha 1.1
   receipt. Its file capture does not qualify Windows file ID/ACL/named
   streams, all reparse handling, loaded DLLs or actual writes. The 19,070- and
   19,074-file manifests in the Alpha 1.0 assembly proof are **projections**;
   the 19,992-file A inventory is a different isolated scope. Neither is a
   substitute for the installed receipt. The relocated shared Runtime was
   observed as a Python resource folder, with no verified independent game
   receiver.
4. Compare complete pinned before/after inventories. A byte-identical result
   can retain the already tested build after source parity. For a nonempty
   delta, require exact staged postimages and recoverable preimages, plus
   separate method, protection, storage/journal capacity and action-release
   evidence. Before execution, the sole MSI operator must independently
   qualify the method, close the game, prove the write boundary, preserve other
   streams and paths, and recheck action-time identities. The previously
   accepted Alpha 1.0 updater's real modes remain locked. This tool grants no
   permission, does not apply payloads and does not launch. No new copy is
   required for the preflight itself.
5. After any separately authorized change, get a fresh capture after write
   handles close. Check the full destination inventory and protected state.
   `STOP_MIXED` or `STOP_DRIFT` holds both blanket forward and blanket
   inverse. Preserve evidence and escalate any touched-file recovery. A
   whole inverse requires the exact after-state, exact staged preimages, a
   recoverable backup of the starting state, and separately approved rollback
   evidence. Recheck the full original map afterward. Source rollback is
   separately coordinated by exact inverse or reviewed forward revert; this
   tool never rewinds Git. For this add-only proposal, omit or reverse its
   exact three-path patch.

## Receipt contract and execution

The Python CLI reads two JSON files from a trusted review directory and checks
their raw SHA-256 values against independent arguments. Both use schema
`dlva-receiving-preflight/1`. The plan and observation carriers are supplied by
Integration from authenticated, independently reviewed receipts. A hash verifies
exact bytes; it does not attest the truth, age or origin of a receipt. Mint a
fresh, 64-lowercase-hex operation ID for an action, bind observations to it and
the direction, and verify freshness, custody and scope outside the tool. Use
`null` for an unobserved destination, source gate or runtime. The tool has no
credentials, Git subprocesses, Windows operations or runtime-path input API.

- Plan keys are `schema, operation_id, source, runtime`.
- `source` holds `repository, ref, base, candidate`. Each authoring identity
  has `commit, tree, inputs, manifest_sha256, native_files, provider_routes,
  provider_sha256`. `inputs` is the normalized logical binding from the
  source verifier. An inventory binding is `files, bytes, binding_sha256`.
  It hashes UTF-8 JSON of sorted relative-path keys to `{bytes, sha256}`
  rows, using compact separators and the ordinary JSON ASCII escaping.
- `runtime` holds `receiver_binding, before, after, changes`. The receiver
  binding is the SHA-256 of the approved receiver-identity record, including
  roots, engine/dependencies and cfg in that record. Before/after use the
  inventory binding form over the complete approved playable payload.
  `changes` maps exact existing targets to `{before, after}` file pins, or is
  empty. This version covers replacements only. Executables, settings, saves,
  caches and the held height/region/ownership inputs are outside delta scope.
- The observation keys are `schema, operation_id, direction, source,
  source_gate, runtime`. Under `source`, `github` has `repository, ref,
  visibility, identity` where identity is `{commit, tree}`. Each of
  `cloud_authoring` and `msi_authoring` has `clean, identity` with the full
  authoring identity. `source_gate` has `identity` (commit/tree), `result`
  (`PASS`) and `receipt_sha256`.
- Runtime observations hold `operation_id, receiver_binding, inventory,
  staged, backup, proofs`. `inventory` is a complete default-stream file map.
  `staged` and `backup` describe just the exact affected files in their
  destination and starting states, respectively. Use `null` if unknown.
  `proofs` contains `method, protection, capacity, release` SHA-256s of
  separately authenticated, direction-specific operator evidence, or is
  `null`. Use a fresh readback after each authorized transition.

```sh
python3 -I -S -B integration/cycle2-receiving-preflight-v1/preflight.py \
  --direction forward --plan PLAN.json --plan-sha256 PLAN_SHA256 \
  --observations OBS.json --observations-sha256 OBS_SHA256

python3 -I -S -B -m unittest discover \
  -s integration/cycle2-receiving-preflight-v1 -p test_preflight.py -v
```

Exit 0 means exact evidence for `RETAIN_VERIFIED_PLAYABLE_BYTES`,
`AT_DESTINATION_READBACK_ONLY` or `EXACT_DELTA_READY_FOR_OPERATOR_REVIEW`, with
three-way source parity. Exit 2 means held, stopped, incomplete parity or
refused. In all cases execution authorization is false. Actual Windows
evidence and a fresh complete installed inventory were unavailable to this
proposal. No runtime disposition for the live installation was emitted.

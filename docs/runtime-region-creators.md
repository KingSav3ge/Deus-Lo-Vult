# Runtime region creator candidates

`tools/build_runtime_region_creators.py` repairs technical default creators in a
new offline candidate. Scenario ownership is a separate field and is never
changed by this tool.

Provide four explicit inputs and a new output directory whose parent exists:

```text
python -B tools/build_runtime_region_creators.py --current current/descr_regions.txt --reference prior/descr_regions.txt --factions descr_sm_factions.txt --crosswalk region-crosswalk.json --output-dir new-candidate
```

The output contains `descr_regions.txt`, `creator-token-inverse.json` and a
validation receipt. Inputs remain read-only. There is no in-place mode,
automatic game discovery, executable launch or runtime installation.

Each replacement must come from the exact same region in the prior input and
name a declared non-slave faction. Already valid current creators remain exact.
Missing mappings, duplicate identities and unsupported grammar stop generation.
Native event, shadowing and revolt declaration clauses are recognized explicitly;
they do not determine slave status. The explicit slave marker does that.

Every byte outside the changed creator tokens is preserved. The inverse ledger
records offsets, old/new tokens, stable region IDs and both whole-file hashes.
Verify the postimage hash before using the module's `restore` function, then
verify the restored preimage hash. Never overwrite a live input with that result.
A late I/O failure can leave an incomplete new directory; the success receipt is
written last. Inspect an existing output rather than retrying into it.

The accepted Windows check ran 38 synthetic regressions. The real R13 replay
changed exactly 489 creator fields and reproduced the tested runtime descriptor
byte-for-byte (`aabd166ff943668975ea5555fa823da5bae3498f91edfcb676b1b5b8385a04bc`).
It invented no fallback creator and restored the input byte-exact through its
inverse. These mappings are technical defaults, not historical ownership claims.

```text
python -B -m unittest discover -s tests -p test_runtime_region_creators.py
```

[The separate native checkpoint](../reports/coordinator/runtime-native-r13-20261102/README.md)
records the experimental runtime's campaign observations and remaining gates.
Creator repair alone did not resolve the original crash; subsequent town-host
repairs were also needed. Main's active `data/` tree is unchanged by this tool.

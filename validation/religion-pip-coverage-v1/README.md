# Religion pip provider coverage

This detached review covers the 12 paths declared by the Alpha 1.3 descriptor
at `15c717beca42acafc4f2a7b1f1126d73d89587dd` (tree
`7b040f183e1e13959ffb4ef2cbceb5252ef4d768`). The exact descriptor also matches
Projection71 B and the historical composed-mod capture.

- **Catholic, Orthodox, Islam, Pagan and Heretic.** The Cycle 3 MSI producer
  reported these members in game `packs/data_2.pack` with matching historical
  lengths and hashes. The MSI staged A readback reported all five loose paths
  absent at both layers. The separate Projection71 B and historical composed-mod
  inventories also show no mod-loose override for these five paths.
- **Judaism, Shia, Oriental, Tengriism, Spirit, Sun and Protestant.** The art
  receipt, selected Git LFS pointers, Projection71 B and historical composed-mod
  rows agree on the seven mod-loose body pins. Git LFS pointers record bodies by
  digest. This replay reads the pointers and metadata only. Archived membership
  for these seven paths and their resolved current loose files were unobserved.

`COVERAGE.json` records these evidence scopes per path. The exact selected MSI
receiver and configuration pins are still missing. The matrix cannot establish
live overrides, pack precedence, actual engine lookup or rendering. Activation
stays held.

## Repeat the offline check

Use the Alpha 1.3 Git object and the two retained metadata-only files at the
exact sizes and SHA-256s in `COVERAGE.json`. The required members are
`projection-B/EXPECTED-MOD-FILE-MAP71.json` from Projection71 and
`capture/PROVIDERS.json` from the prior provider capture. No game inputs,
pack bodies, asset bodies or LFS hydration are required. Use the exact pinned
inputs, including the unmodified Alpha 1.1 historical evidence and the Cycle 3
metadata receipt.

```sh
script=validation/religion-pip-coverage-v1
python3 -I -S -B "$script/coverage.py" --repo . \
  --projection "$DLVA_PIP_PROJECTION" --capture "$DLVA_PIP_CAPTURE" > /tmp/pip-coverage-replay.json
cmp "$script/COVERAGE.json" /tmp/pip-coverage-replay.json
export DLVA_PIP_PROJECTION DLVA_PIP_CAPTURE
python3 -I -S -B -m unittest discover -s "$script" -p test_coverage.py -v
```

The handoff patch adds only this review directory. The inverse is
`git apply -R add-only.patch` in the isolated receiver.

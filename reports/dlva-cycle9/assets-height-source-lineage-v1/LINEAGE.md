# Height source lineage and cross-build pairing

Alpha 1.8 commit `9651c1003e9d68b7ddf24361561f745c9106657c`, tree
`96d63cc5129ad796df9a1180714988b405de31a5`. The names below refer to the
logical pair `data/world/maps/base/map_heights.hgt` and
`data/world/maps/base/map_heights.tga`. Each row has the same recorded sizes,
83,815,532 bytes for HGT and 62,861,661 bytes for TGA. Identity uses both
full SHA-256s and the provenance of the pair.

| Evidence scope | HGT SHA-256 | Height TGA SHA-256 |
| --- | --- | --- |
| Corrected V4 historical sidecar | `e7496142e740f45420297df5fd1e42a9e26b74898021c79b73250133b487afba` | `c1b7c300565896a5b084b9325fe859f7d4852c2026a5e42af38e5f34537be526` |
| Runtime47 profile, 22-node pair proof | `749e1e5c07144496375fc641a9e737d1cfb4be2bff2159ae344f757261a5add2` | `3b041e02e4bd7d23dab5918b163421811620192430d847839575357c4c7f8b35` |
| Ometepe–Etna–Eryri output / Americas ledger preimage | `12188a13d13ac90d225268625dca24cb1e71b437d2e423a0de7a619b2bd4c86f` | `92c0721307338fcbb02b1c7595eb2d8623aa5235ebcbd87df02ff687648ae71a` |
| Americas ledger postimage / Projection71 B / historical composed mod | `769364f6ef23e1ac4e30eea1b19488dbfd834b1af5401e55677a49ce162c5ee4` | `a0a71525760d2eab405bf921c1faf7ea519ffd46fd33f04b49058b46bbceb1a2` |
| Exact Stuttgart A + common T0, MSI-reported staged readback | `511ad7797945ef16fe4f440e44d09af7a9d93cea9d2373e0fb9a23542f3962f8` | `7ccb989aee87553242568b56745fc33a1bec495c4398357d8cdcbc350128bde4` |

## Provenance links

- `profiles/1180-observed/BUILD-INPUTS.json` binds Runtime47 to the
  two repository payload pointers. The pointers and `FINAL-PAIR-PROOF.json`
  agree by full digest and size. The final proof records the bounded
  coupled 22-node replay and inverse. Its preserved historical sidecar
  is explicitly marked as outside the current pair proof.
- `profiles/1180-observed/components/ometepe-full-build-v2.json` binds
  that Runtime47 input pair to compositions 11 and 15 (zero-based).
  Both output pair hashes match the input rows of the Americas ledger.
  The ledger `profiles/1180-observed/components/americas-aggregate-v1.json`
  pins both output hashes. I joined its 228 distinct edited coordinates
  and both per-coordinate byte offsets, and rechecked all 456 pre/post
  encoded height words against the BGR values using its source family's
  decoder in `tools/build_current_1180_terrain_component.py`. This proves
  the recorded edits pair at those nodes. Whole payload bodies were outside
  this replay.
- Both Americas output pins match `projection-B/EXPECTED-MOD-FILE-MAP71.json`,
  the Novgorod woodland, resource pilot and town-rings upstream manifests,
  and the historical **composed-mod** rows of `capture/PROVIDERS.json`. That
  capture's Steam-root height rows have different sizes and hashes. The
  composed mod also carries the 1,513-byte Corrected V4 sidecar (SHA-256
  `f68b90f6fe2bb892912a23915f467adeb6d59bdb49032817efaf4479230a528d`).
  Its own pair hashes differ from the files in that capture. Seeing the
  historical sidecar alongside the rasters does not validate those rasters
  under its pair claim.
- The [Stuttgart window](../../../validation/alpha14-cycle5-interior-height-v1/interior-witness.json)
  supplies staged A, full R and T0 identity metadata from MSI. The
  [A/C/A contract](../../../integration/cycle7-height-runtime-evidence-v1/CONTRACT.json)
  retains the A and T0 pins. Full R is independently named by SHA-256
  `a2b5d61225fbd84a7dfd981f587cbae921758ccea9084e2e281c49c687821fb6`.
  No retained build step reviewed here joins A or R to the Americas
  postimage, or proves full R as a decode of T0. No live installed body
  was read for this review.

## Pairing decisions

The Americas TGA with A HGT fails both named pair identities. The Americas
HGT with T0 also fails both. Shared dimensions, equal lengths and expected
logical paths do not cure the digest mismatches. This is an exact-build
refusal, independent of how much the underlying heights differ.

At raw Stuttgart node `(5001,2171)` the reported A word is `008c0244`
and R is `b671f243`, at HGT byte 59,079,896. Under the retained RGB24
land decoder these words correspond to red levels 14 and 13 respectively.
One co-registered T0 sample decoded with that rule cannot match both exact
words. This reproduction uses the reported words and the older decoder,
with no T0 pixel read or assumption that its registration is identical.
The minimum local discriminator is a read-only receipt for the exact
T0 body/header and the corresponding three bytes after independently
confirming the row mapping. If it is the same 6801 × 3081 uncompressed
24-bit frame with the same raw row numbering, the three-byte sample starts
at `44309934`. A spot match qualifies only that node. Whole-file pairing
or derivation requires a pinned full replay or matching producer record.

The isolated native height gate and runtime behavior remain unresolved.

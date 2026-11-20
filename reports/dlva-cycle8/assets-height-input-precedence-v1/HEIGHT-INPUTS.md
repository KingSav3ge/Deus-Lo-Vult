# Stuttgart height input routes and held precedence test

Alpha 1.7 parent `4845aff358e05e7d456397c6a21cee333c931885`, tree
`d49938667b24734c3162c7c99826a349f1d3ea23`. The isolated native A/C/A gate
remains held.

## Launch and provider identity

The 288-byte checked-in `dlva.cfg`, SHA-256
`d961bb9e63abb4f41fb57714614a2ce5d53a2aee6710aaf24a2c620656a7cc71`,
matches the source authoring pin and retained Projection71 B. It names
`mods/Deus_Lo_Vult_Ascendance_Beta_1180` and configures
`[io] file_first = true`. The 269-byte `runtime-overlay/files/dlva.cfg`
names `mods/dlv_ascendance` and is a different config. The historical
288-byte config has autosave enabled. Staged A was reported with autosave
off, so the source pin cannot substitute for the isolated guest cfg.
M2EX's documented `@cfg` path is relative to the launch working directory.
For a future receipt bind actual argv, working directory, cfg path and hash,
effective mod root, game-root and pack fallbacks, and executable and
loaded-module pins for the approved guest chain.
[M2EX launch documentation](https://pannoniae.github.io/rex/gettingstarted/running-mods/)

The A/C/A contract identifies M2EX 1.5.3.0 by SHA-256
`891b2436bd3b593c4f46fbb1eaa73b4f8d2130a198c550cb31172232dfc615c0`.
This review reconciles metadata. The guest executable and terrain streams
were not rehashed or consumed.

| Logical route under the effective root | Held Stuttgart input or output |
| --- | --- |
| `data/world/maps/base/map_heights.hgt` | Candidate mod-loose input. A and C are both 83,815,532 bytes. A SHA-256 `511ad7797945ef16fe4f440e44d09af7a9d93cea9d2373e0fb9a23542f3962f8`, C SHA-256 `013945ceb089b45707cf80af71cda1ff78efdd9141384ef789ecdb302fda9782`. C changes one word at byte 59,079,896. |
| `data/world/maps/base/map_heights.tga` | Common expected mod-loose input T0, 62,861,661 bytes, SHA-256 `7ccb989aee87553242568b56745fc33a1bec495c4398357d8cdcbc350128bde4`. |
| `data/world/maps/base/map.rwm` | Expected guest mod cache destination if emitted at this route. Require both mod and game/fallback paths cold and account for any actual output or input elsewhere. |

Projection71 B is an older metadata comparator. It gives different HGT
(`769364f6ef23e1ac4e30eea1b19488dbfd834b1af5401e55677a49ce162c5ee4`),
height TGA (`a0a71525760d2eab405bf921c1faf7ea519ffd46fd33f04b49058b46bbceb1a2`)
and regions TGA pins. It contains no `map.rwm` path and does not qualify the
Stuttgart guest. The repository's legacy root LFS height pointers also
disagree with A and T0. The source-only provider map has no HGT or height
TGA route. Require actual guest readback of the resolved paths and separately
identify any fallback. The loose-file option provides no evidence of
precedence between these distinct input names.

## Evidence and limits

Start each approved comparison phase from the cold guest snapshot, with
both mod and game/fallback caches absent. Record resolved HGT, TGA and
cache paths, byte pins and read/write evidence tied to the process start
and active campaign VM. A new cache path and closed hash establish a
file output when its producer/write sequence is proven. Cache readership
requires evidence that this process and active VM used that exact cache,
such as a successful load record corroborated by the read or mapped range.
An existence check or an open event alone leaves readership unproven.
A claim of no cache use or output requires trace coverage of all effective
routes. An unexplained cache, fallback or partial trace holds that claim.
A cache hash difference alone gives no numerical terrain result.

Matching effective T0 bytes isolate the TGA as a constant in A/C/A when
the remaining effective inventory also matches. A reversible numerical C
response then supports local HGT influence under fixed T0. Equal TGA bytes
give no evidence of TGA readership, exclusion, weighting, fallback or
precedence. Even a confirmed read identifies a byte source. Its measured
effect requires a controlled contrast. These observations supply no
renderer, terrain mode, pathfinding or campaign-wide conclusion.

## Future four-way design, held

Prerequisites are independently accepted isolated A1/C/A2, separately
qualified numeric sampling of the same active VM, independently bound
Stuttgart coordinate mapping and repeatability, and a separately reviewed
T1. T1 must be a numerically justified, precisely bounded perturbation of
T0 in the accepted TGA encoding and row convention. Freeze its hash, exact
changed extent, expected detectable response and units before any proposal.
The HGT float encoding cannot select a TGA byte value. If a representable
and isolated T1 or measurable contrast cannot be established, leave the
four-way test held. No T1 is supplied here.

| Cell | HGT | Height TGA | Comparison purpose |
| --- | --- | --- | --- |
| 00 | A | T0 | Baseline |
| 10 | C | T0 | HGT contrast on common T0 |
| 01 | A | T1 | TGA contrast on A |
| 11 | C | T1 | Combined change and conditional effects |

Under separately released guest scope, use the same approved launch stack
and reset cold for every cell. Keep all other effective assets, fallback
routes, terrain settings and sampling fixed. Observe the same registered
probe, fixed controls and held-out sites. Repeat cell 00 to check restoration
and repeatability. Keep raw numeric values and same-run route/cache receipts.
Compare 10−00 and 11−01 for HGT, 01−00 and 11−10 for TGA, and the difference
between each pair for interaction. Apply the predeclared tolerance, minimum
effect and control limits. A qualifying contrast supports influence at
that site and paired input. A subthreshold contrast is inconclusive.
Control drift, unresolved reads, cache ambiguity or failed restoration holds
the comparison. Four cells establish no general renderer or precedence rule.

[Existing A/C/A receipt contract](../../../integration/cycle7-height-runtime-evidence-v1/README.md)

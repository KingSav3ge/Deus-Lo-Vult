# Vendée C2 clear corridor near Chantonnay

This sparse replay is based on private Main
`65a6c2097ef1f01e490519645ad90b8133f439f7`. It consumes the exact C2
ledger at SHA-256
`c4ddf8cbb9406aa965f574af7575f36835c44878ba632e90f1951b319b34cf28`.
It changes 100 raw BGR words from `808000` to `008000`, one byte
per word. The stencil has 28 connected centres and touches 38 logical
tiles. The declared route from (2364,1042) through the eight ledger
destinations is at least four Chebyshev tile steps from the incident
set, leaving three intervening tiles clear. The proposed woodland
view at (2348,1044) requires its own native witness.

This uses the exact installed Cranborne receiver ground hash
`88699dcad4b7050432f73526197bbe13b1c7d0539a1f246056d37df235e8a012`.
C2 requires output hash
`4464dd7eeb2001cefc1200e095889c7fe47172bb91771e50825eac0a5a97cdda`.
The inverse swaps the two hashes and recovers the exact input bytes.
The selected authoring raster and the rejected 124-byte trial are
different inputs and cannot be used with this replay.

```sh
python3 -B replay.py --repo-root EXACT_CHECKOUT
python3 -B replay.py --repo-root EXACT_CHECKOUT --source EXACT_A.tga
python3 -B replay.py --repo-root EXACT_CHECKOUT --source EXACT_B.tga --inverse
python3 -B replay.py --repo-root EXACT_CHECKOUT --receiver-map EXACT_MAP_BASE
```

The operations above read only. Add `--output-new` to forward or
inverse replay only to emit bytes at a fresh scratch path outside the
source checkout and Steam. Use the native receiver's local data. This
component carries no raster.

The separate B20 C2 receiver proposal inherits the four non-ground
Cranborne pins. Its exact five map inputs can be checked directly
with `--receiver-map`. The inherited 20 complete 47-by-47 battle
windows are disjoint, with River Seine closest at 60 raw nodes. The
historical and Cranborne catalogue choices remain as published. The
existing default catalogue command does not select this proposal.

Native A29 and B30 used the current Gloucester scene, SHA-256
`00b1e0f2ead21db38bbecbfbfaf254a4608bc3f9b02b4e87028dfb1f10f9f96d`.
B30 showed woodland at the matched view, confirmed 100 class-8
compiled nodes and 76 unchanged controls, and reproduced all eight
same-turn orders including the return to (2357,1042). One coordinate
overlay failed. The operator verified that order's input and arrival
through exact image registration against three unique landmarks.
The game exited zero and the operator restored the ground, original
logs and settings, and five saves exactly. The target cache remained
absent. B30 was a campaign test. The optional catalogue receiver
still requires its own exact five-file readback.

- B30 closed log SHA-256 `23aa90ea878596ab742551d7027d03212849555ad7691756c3043a6a73a106de`
- B30 operator receipt SHA-256 `398bcc33f997b713c7e2965ae899e90fc1e0899fb9649e8518fd7b0aa728a16f`

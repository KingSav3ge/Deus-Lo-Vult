# Cranborne Chase ground replay

This opt-in component embeds the exact MSI ledger and both checked reports.
It applies the literal 77 southwest raw TGA word changes from `808000` to
`008000`, one byte per word. It validates each coordinate, byte offset and
literal inverse, then requires the exact full receiver hashes before and
after replay.

| Ground profile | SHA-256 |
|---|---|
| MSI and original v3 B20 before | `0be4ccae978d1cc08da31a57b64559e8785b46222572843ac8273b4d8b9a432f` |
| MSI Cranborne after | `88699dcad4b7050432f73526197bbe13b1c7d0539a1f246056d37df235e8a012` |
| Selected Main source | `3b008c4ad368fc80cfa67d5377d9a5925c835244f99004591423728de92f80be` |
| Normal Main export with Guadalcanal | `da124766f480222f769ef63ccf4b911936acf7beb689e6a9c9328034a7640795` |

The two Main measurements are from source
`5f6c5c1cebaa015c8a4d58e6d14e2a2df47279dc` and cannot substitute for MSI A.
The component does not add either full raster to source or the default export.

```sh
python3 -B integration/cranborne-ground-replay-v1/replay.py
python3 -B integration/cranborne-ground-replay-v1/replay.py --source EXACT_A.tga
python3 -B integration/cranborne-ground-replay-v1/replay.py --source EXACT_B.tga --inverse
```

The first command verifies the pinned evidence and recomputes the receiver
proposal without a map file. The other commands check the actual local
raster in memory. Add `--output-new` only to write a fresh scratch file
outside the checkout and Steam. The source raster is always opened read-only.

All 20 complete 47×47 ground windows avoid the 77 raw points. River Seine
is closest at 108 fine-grid steps using Chebyshev distance. That proves
disjoint sampled ground windows. The proposed
`b20-v3-cranborne-ground-v1` receiver keeps the four other map pins and
requires exact Cranborne B. It remains separate from the active B20
profile and requires independent source review and a fresh receiver
screen before adoption.

The MSI operator verified exact full-file forward and inverse, the
compiled 77 class-8 samples, and all eight paired route legs for the
200 Gloucester Peasants. The matched view and changed/control tooltips
showed the woodland change. The operator restored exact A after the test.
The cloud review uses literal offsets and a synthetic raster to check
implementation independently. It does not repeat the physical MSI replay.

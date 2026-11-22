# Optional ancillary faction ID replay

Review base `27518f7366e799cce4021fd7dd9911f65bffe99a`, tree `8db0deb8a0b80dec6dc9053aa6723288e465a7e9`. This source recipe reproduces the approved first MSI migration reported at 21:22 UTC. It uses the selected ancillary and faction registry files under `authoring/current-source36/data/`. It has no default build entry point.

| ID | Approved ID | Character predicates | Settlement-owner operands |
| --- | --- | ---: | ---: |
| hre | holy_roman_empire | 20 | 60 |
| byzantium | byzantine_empire | 16 | 60 |
| milan | lombard_league | 15 | 60 |
| moors | almohads | 15 | 60 |
| turks | rum | 15 | 60 |
| egypt | ayyubids | 15 | 60 |

The replay replaces exactly 96 `CharFactionType` operands and 360 `I_SettlementOwner` right-hand operands. It preserves the three `not CharFactionType hre` negations, all settlement names, trigger IDs and other bytes, including CRLF. Inverse coordinates come from the exact source operands. The recipe refuses later installed outputs, including `34f883c6…` with separate settlement changes.

From this directory, with Python 3.9+ and the hydrated source checkout:

```sh
python -B replay.py /path/to/source
python -B replay.py /path/to/source --output-new /path/to/scratch/first-postimage.txt
python -B replay.py /path/to/source --restore-from /path/to/scratch/first-postimage.txt --output-new /path/to/scratch/restored.txt
DLVA_ANCILLARY_REPLAY_ROOT=/path/to/source python -B test_replay.py -v
```

Omit `--output-new` to verify without writing. Explicit output requires an absent file outside the source tree. The inverse also needs the canonical checkout so it can distinguish migrated operands from pre-existing occurrences of the current IDs. The packet carries only source code, tests and evidence pins.

| Input or output | Bytes | SHA-256 |
| --- | ---: | --- |
| Canonical source and restored inverse | 741,060 | `70ce8599e04dd9a8004c6294d71465be2c3b7f7d557ac83adf443d2d88601637` |
| First approved postimage | 743,687 | `3abcd0b007db7bc2706b83d1cb358cfdd77ce9092dd76c62b655d338e312fa47` |
| Selected faction registry | 82,470 | `438c9523b3b3d6d3cb3a5a9eb27188bdb85db8bafdd8b6d815ccb69f5c3c1fa4` |

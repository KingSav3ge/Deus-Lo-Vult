# Optional Northern European motte-and-bailey replay

Reproduce the installed original 76 × 76 settlement card in a temporary source slice based on `5026cd5424a5c890302f115946e439075a40159d` (tree `c68b81f336f0c3b5230fa925f5ed95c7ab201c1b`). The authored TGA in `REPLAY.json` is byte-identical to the earlier approved art. Its SHA-256 is `14b850b128c02c8accbd38ac6af298cad65cded81664ac0c480225a3710f83c2` and it is 12,067 bytes.

Run from this directory with Python 3.10+ and the pinned local Git object:

```sh
python -B replay.py --repo /path/to/Deus-Lo-Vult --packet REPLAY.json
DLVA_SOURCE_REPO=/path/to/Deus-Lo-Vult python -B -m unittest -v test_replay
```

The reviewed opening route is `northern_european/moot_and_bailey` at Karak and Schwerin. The replay changes line 99 only, retains its existing CAS/variant, and verifies that all other parsed routes are identical, including ordinary Northern European villages and Greek Ras. The descriptor preimage is 21,842 bytes, SHA-256 `63a4e3a1538b1a39d907a0952be3b0eb72ef383cc0690c840ea59f8cef922d84`. The one-row postimage is 21,861 bytes, SHA-256 `f7aeece9f41d5fb8ac3f310fd8c3b8cd9265134ad6285ec17c33e5a37d40222e`.

The shared validator runs on the pinned baseline (31 selectors and nine cards). The replay then uses its unchanged route parser to compare all 63 descriptor selectors, checks the nine earlier card bodies and the new TGA, and byte-verifies the full inverse. This is a one-card replay for the pinned descriptor epoch. A descriptor that already incorporates another optional replay must have a separate composition check. The replay does not stage a runtime, verify the full installed descriptor or observe native rendering.

This proposal adds only these four opt-in files. Source manifests, prior replay packets, the exporter, and shared validation remain outside the proposal. As an add-only source handoff, its inverse is removal of the four hash-matched additions. There are no stock or donor assets in the packet.

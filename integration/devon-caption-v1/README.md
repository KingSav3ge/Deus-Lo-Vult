# Exeter: show Devon as the 1180 region caption

A fresh England 1180 campaign now reads **Devon** under **Exeter - Village** in the tested candidate, instead of the internal `Devon_Province` key. Cornwall remains unchanged. No world-map or ownership data changes. `NATIVE-ACCEPTED.json` records the two scoped native observations. Both temporary arms were closed and exactly restored.

`PINS.json` distinguishes the separate installed and repository receivers. The two repository runtime-overlay mirrors share one exact UTF-16LE source blob. They deliberately do not share the installed byte offset or whole-file hash. The legacy root provider is not the active overlay and is not in scope. No full game table is carried here.

Run `python -B replay.py EXACT_CHECKOUT` for the exact pinned forward source preview and byte-for-byte inverse check. Use `--inverse` only against a checkout with the exact after bodies. Run `python -B -m unittest -v` here for the seven offline scope and drift checks.

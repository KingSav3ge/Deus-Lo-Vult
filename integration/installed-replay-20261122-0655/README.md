# Installed change replay, 2026-11-22 06:55 UTC

This packet replays five changes already verified on the single Summer 1180
MSI installation: Baghdad (optional prerequisite), London Town Militia,
Cairo, Antioch, and four Archer Militia mesh paths. It is not a mod installer,
native test, version bump, or claim that the authoring checkout is synchronized.

The named upstream commit is provenance, not the input tree. Supply the exact
per-file inputs listed in `REPLAY.json`. The four Archer mesh providers must
already exist under the supplied data root (or `--provider-root`). No vendor
asset bodies or saves are included.

```text
python -I -S -B replay.py forward DATA_ROOT
python -I -S -B replay.py reverse DATA_ROOT
```

Both commands verify by default and do not rewrite the input files. Add
`--out OFFLINE-replay` to write new scratch files inside the packet directory.
Use `--skip-baghdad` only with the exact post-Baghdad caption preimages.
The program verifies each output and its inverse. Native rendering, launching,
and release gates remain untested. Later MSI edits, such as Burgos, are outside
these pins and correctly cause refusal until separately reconciled.

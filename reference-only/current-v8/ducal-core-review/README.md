# Integrated Ife and Benin editing cores

The user selected this verified proposal as the default V8 map. The active files are in the repository's `data/` folder and current standalone download. No separate overlay step or materialization script is required.

The map now has 1803 region definitions, 1781 city markers and 482 catalogue districts. Ife and Benin remain unassigned. Exactly 1358 pixels change within the original 3010-tile Gold Coast/Bight 07 parent; every original town/port affiliation, all 547 ownership assignments and all physical layers remain unchanged. The new terrain-informed editing lines are provisional, not certified political borders or surveyed capital positions.

![Before and after](west-africa-split-preview.png)

[Current independent integration audit](../../../validation/workstream-handoffs-integration.json) records 58 passing checks. The original packet's reports and methods below are received evidence; its 28 builder and 65 independent checks are source claims, separate from the integration checks rerun here. Natural Earth registration sensitivity and historical citations are preserved without new historical certification.

`SOURCE-README.md` is the as-received description of an unapplied proposal. It describes the pinned pre-split baseline and its old counts; the current integration supersedes that installation status. Duplicate overlay data were applied to the active tree and omitted here. Embedded Git checkout metadata were omitted. The exact received ZIP hashes and copied-file hashes are in `reports/workstream-handoff-receipt.json` at the repository root. Original pre-split V8 ledgers/previews elsewhere under `reference-only/current-v8` remain baseline evidence; use the current root catalogue, this core crosswalk and the integration audit for the updated geometry.

Windows editor and M2EX runtime testing remain outstanding.

To repeat the integration audit, install `requirements-audit.txt` from the repository root. Supply the original pinned V8 extraction and the released editor source explicitly:

```sh
python tools/audit_workstream_handoffs.py --baseline /path/to/pinned-v8 --candidate . --editor-source /path/to/editor-source --registry-packet historical-registry/editor-baseline --personality-packet Ascendance_AI/matrix --map-packet reference-only/current-v8/ducal-core-review --output validation/workstream-handoffs-integration.json
```

The command above runs from the repository root. It reads both datasets and writes only the requested audit report.

# Archive

These folders hold old records that the current source no longer uses. They were moved here from the repository root on 15 December 2026:

- `downloads/`: release bundles and evidence from 30 October to 1 November 2026
- `handoffs/`: the 13 November development-stop handoff packets
- `optional-review/`: the J04 optional map review

To save space, these were removed from the tree. They remain in git history at commit `1bce76f` (paths under `downloads/`):

- the old full source zips `history/dlv-ascendance-source-2026.10.30.3` to `2026.10.31.3` and `history/2026.10.31.4/dlv-ascendance-current.zip`
- `DLVA-Morning-Handoff-2026-10-31.tar.gz`, whose unpacked copy is still in `downloads/DLVA-Morning-Handoff-2026-10-31/`

`tools/verify_v8.py` and `tools/repack_v8.py` are legacy tools that still expect `downloads/` at the root.

The loose files in the repository root were left in place, because `tools/verify_current.py` checks each one against a fixed hash manifest (`reports/source36-sync/AUTHORING-INPUTS.json`).

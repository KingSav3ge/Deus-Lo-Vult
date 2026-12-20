# DLVA TWEX pass, 20 December 2026 (staged, not installed)

A check of the live DLVA files with TWEX, the fixes it led to, a tuned campaign AI base, new presets
for the DLVA launcher, and campaign simulation medians for every faction on every preset.

Nothing here has run on Windows or in the game. The fixes are staged copies; your installed mod and
`data/` in this repository are unchanged until you run the installer.

## What's in the folder
| Path | What it is |
|---|---|
| `CHANGES.md` | Every change, why, and what was checked and left alone |
| `stage/data/` | The 14 changed files, ready to copy |
| `diffs/` | Line-by-line view of each change against the 15 December snapshot |
| `install.py`, `MANIFEST.json` | Installer with backup and rollback; sha-256 of every file before and after |
| `launcher-presets/` | Campaign AI, battle AI and script options presets for the DLVA launcher (`FORMAT.md`) |
| `sim/twex-0.8.2/` | Simulation medians per faction and preset on TWEX 0.8.2, and the sheet for in-game numbers (use these) |
| `sim/` | The same on the earlier TWEX 0.8.1 reading |
| `reports/` | TWEX check before and after, the AI fix report, the unit repricing and the preset builds |
| `tools/` | The scripts that made all of it, so the pass can be re-run on a newer snapshot |

## Installing
Python 3 on the PC with the game. Close the game first.

```
python install.py check   "C:\path\to\mods\Deus_Lo_Vult_Ascendance_Beta_1180"
python install.py install "C:\path\to\mods\Deus_Lo_Vult_Ascendance_Beta_1180"
python install.py rollback backup-YYYYMMDD-HHMMSS
```

- `check` says, for each file, whether the installed copy is the one this pass was built from. If a
  file says "DIFFERENT", it changed after 15 December: `install` then stops and changes nothing.
  Compare that file before using `--force`, because `--force` replaces it (after backing it up).
- Backups go in `backup-<time>` folders next to `install.py`.
- **With the Rise of Quetzal port kit** (`integration/roq-americas-port-v1`): install this pass first,
  then stage and install the kit. The kit adds units to `export_descr_unit.txt` and checks the file
  hasn't changed since it was staged; this pass replaces that file, so the other order would make one
  of them stop (or, with `--force`, drop the kit's units).
- **In the DLVA launcher**, the campaign and battle AI presets swap whole files. Pick "own" in both
  before installing, or the launcher will put its previous preset back over the new files.
- Start a new campaign to see the campaign AI and price changes; text and formations apply on load.

## What was tested
- `twex check` (TWEX 0.8.1) on the snapshot with the scripts beside it, before and after:
  24 errors and 310 warnings became 22 errors and 129 warnings. Of what is left, 21 errors and 45 fatal
  findings come from the map stand-in (below), 1 is the intentional Norse_Swordsmen shared dictionary,
  92 warnings are the text keys with two different texts (left for you), and the rest are listed in
  `CHANGES.md` under "Left as they are". The AI files: 0 warnings.
- The installer: install on a copy of the snapshot, then rollback: byte-identical.
- 138 campaign simulations: every preset on TWEX 0.8.2 (the version to use; `sim/twex-0.8.2/`) and on
  the earlier TWEX 0.8.1 reading (`sim/`), 6 seeds and 60 turns each, plus a 20-turn checkpoint.
- TWEX 0.8.2 `check`: the same counts as 0.8.1 on the staged files, and 0 warnings on every campaign
  AI preset.

## What was not tested
- Windows, M2EX, the game itself: no campaign start, battle, end turn or save/reload.
- The map: the live map files aren't in the repository (Git LFS), so the check used the older root
  `map_regions.tga`. The map findings say nothing about the live map.
- Battle AI and formations in a battle. The simulator has no tactical battles, so the battle presets
  and the formation fix are checked only as files.
- The script options presets in play. The simulator doesn't run Squirrel scripts.
- The `hardened` and `safe_realm` campaign presets only change how realms treat a human player; the
  simulator has no human, so they simulate like `own`.

Built by Claude from baseline f6cd0464b735d6391865863f064909e7a1bf7dc6 (snapshots/20261215).

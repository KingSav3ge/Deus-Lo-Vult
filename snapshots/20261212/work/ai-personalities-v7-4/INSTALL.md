# Installing AI personalities v7.4

Staged 2026-12-04 22:59Z (run `install\run-20261204T225922Z`). **Not installed.** Install only after Ian types approval,
with the game closed.

| file | live when staged | v7.4 | change |
|---|---|---|---|
| `script\modules\dlva_ai_reigns.nut` | 824b8ee8 (v7.3) | 1401272e | faith families, API fixes, 10 batch-3 designs, optional batch-4 designs, Leon->Castile redirect, prestige traits |
| `mods\...\imperial_campaign\descr_strat.txt` | 5fa2cdab | 681be911 | 10 batch-3 `ai_label` lines (+ batch-4 ones once those factions exist) |
| `mods\...\imperial_campaign\campaign_script.txt` | 1f7c31b1 | 94d87a83 | 8 batch-3 `set_ai_personality` tags (damot, shewa unchanged); batch-4 lines added once present |

Read-only inputs: AI db 6aaa6db8, traits f65e90e2, ancillaries 2a8c3720, sm_factions e3f510b7.
Copies for review are in `install\new\` (same paths as the game folder).

descr_strat and campaign_script change often, so the installer does not copy these staged files.
It rebuilds all three on the files that are live at that moment, then checks:
- the strat diff is only batch-3 (and present batch-4) ai_label lines;
- the script diff is only batch-3 (and present batch-4) set_ai_personality lines;
- check_nut.py passes;
- DATA has 166 factions with 10 batch-3 designs.

It refuses if:
- the game is running;
- the live nut is not 824b8ee8 (or a v7.4 it installed);
- any file changes between staging and copying.

```powershell
py -3.13 -I -B C:\Users\ian_c\Documents\DLVA\work\ai-personalities-v7-4\install_v74.py --stage
```
```powershell
py -3.13 -I -B C:\Users\ian_c\Documents\DLVA\work\ai-personalities-v7-4\install_v74.py --install
```
Rollback (prints its exact folder on install):
```powershell
py -3.13 -I -B C:\Users\ian_c\Documents\DLVA\work\ai-personalities-v7-4\install_v74.py --rollback C:\Users\ian_c\Documents\DLVA\work\ai-personalities-v7-4\install\run-<utc>
```

After install, look in system.log.txt for `[REIGN] module loaded (v7.4)` and `[REIGN] ready:`.

## Batch 4 and Leon
- `design-batch4.json` pre-stages savoy, montferrat, brandenburg, champagne, burgundy, chimor, wanka and cajamarca. A design
  is applied only when its faction is in the live descr_strat; absent factions and absent rivals or partners are skipped with
  a note. None were present at 22:59Z. A synthetic test with savoy and chimor added built 168 factions with 0 problems.
- No-horse batch-4 realms (the Andean ones are mesoamerican culture) are refused if they carry a genghis or henry header.
- If `leon` has no settlement and no character, other realms' rivals and partners that name it are redirected to castile
  (Portugal: rival castile; Castile drops its own entry). Other landless factions are dormant realms that wake later, and
  they are left alone. At 22:59Z leon still holds 4 settlements in live 5fa2cdab, so nothing was redirected.

## Archived 2026-12-05 04:10Z (C: was full)
Moved, verified file by file (size and sha256), to `D:\DLVA-archive\work-2026-12-superseded\ai-personalities-v7-4\` with the same relative paths:
- every `install\run-*` except `run-20261205T030505Z` (the batch-5 install, still here). Do not use their rollbacks: each would undo later installs.
- build output `out-reigns`, `out-reigns-57f504c4`, `out-reigns-v74`, `out-reigns-v74-b`, `out-v7-from-backup`, and scratch `base`, `stage`, `test-k`.

Still on C: `out-v7-v74` (install_v74.py reads it), `src`, `live-snapshot`, and the docs.
`work\ai-personalities-1180-v7-20261202`: `backup-before-base-fix`, `-v7-1` and `-v7-2` moved to the same archive; `backup-original` and `backup-before-v7-3` stay (3.7 MB).

## Batch 6 (staged 2026-12-07 22:03Z, not installed)
The nine Codex community factions: `src/Ascendance_AI/design-1180-v7/design-batch6.json` (commit 122ffbe6 on ai-v7-4, local).
install_v74.py now applies batch-6 header pairs (`apply_headers`, header lines only; refuses cavalry for horseless, sailor
for landlocked) and accepts the batch-5 nut 86d3a7dd. Dry run: `install\run-20261207T220305Z` (PLAN.json, header-lines.diff).
Install, after Ian's own typed approval and with the game closed: `py -3.13 -I -B install_v74.py --install` (it rebuilds on
whatever is live then and prints its rollback command).

## v7.5 (INSTALLED 2026-12-08 21:22Z as nut 25b91a7c, run-20261208T212218Z, with the runScriptCommand fix c0159b10)
Adds `dlva_reigns_state(nm)` (read-only: type, temperament, ambition, world era) for `work\ai-army-templates-20261207`
(commit on ai-v7-4). Stage run `install\run-20261207T232143Z`: strat and script unchanged, nut cf8438bf -> 7a6bf785; the rebuild
also picks up 1,506 new live ancillaries (the title ancillaries). Installed together with the armies module by
`..\ai-army-templates-20261207\install.py --install`, which calls this script.

## 12-09: run-20261209T021716Z SUPERSEDED (do not install)

That stage moved the 9 batch-6 faction blocks (upemba ... upper_xingu) above the vassals' diplomacy section (strat 8e4508c1 -> f17a0e65).
The engine stops reading faction blocks at the first faction_relationships line, so these blocks were never loaded. The Factions
thread is folding the same move into its own descr_strat stage, so descr_strat keeps one writer. Do not install this run.
install_v74.py keeps two guards. (1) Any faction blocks found after the diplomacy section move above it, as a checked
pure move; this does nothing once the Factions stage is live. (2) A set_ai_personality line for a faction that is not in
descr_sm_factions or not loaded by descr_strat is refused. The campaign_script lines need no change.

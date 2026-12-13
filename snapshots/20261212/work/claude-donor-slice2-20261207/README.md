# DLVA donor mechanics, slice 2 (2026-12-07)

Thread "Build donor campaign mechanics". Stage only until Ian types approval.

## Changes
| File (<game>\script\modules) | Change | SHA-256 |
| --- | --- | --- |
| dlva_grain.nut | v2: no new shortage after 1699-Q4; open shipments/hearings still finish (even in 1700) | 62b4d845ba0f12b45e21a974f63f3c1f895ffd76d3969bbbaeb40ea1d3773120 |
| dlva_shocks.nut | NEW: localized disasters (donor mechanic 3). First row: Levant earthquake, 20 May 1202 | cd8f491da074df45ba3d174c1bda3c84618a266d9ea7756eaea634edd40cb6aa |

Live grain v1 (eac3881e...) is backed up to backup\dlva_grain.nut at install. Rollback: rollback.bat.

## Levant earthquake rules
- Window 1197-Q2 to 1202-Q2 (May 1202 is attested, so spring, not Codex's year-only Q1). Chance per quarter 4/7/10/13/16% by year, 60% in 1202-Q2: about 95% over the window. Each quarter's roll is saved, so reloads can't re-roll it.
- Shaking ignores ownership. Severe (Acre, Sidon, Tripoli, Tartus, Damascus, Hama): walls to 50%, population -5%, 2 turns unrest. Moderate (Homs, Jerusalem): walls to 80%, -2%, 1 turn unrest. One receipt per town.
- Each owner responds once: the player gets a "Repair the broken walls?" card (400 florins per severe town, 200 per moderate); accept restores walls now, decline leaves them to the normal repair queue. AI pays if it holds 3x the cost.
- No new authored occurrence after 1699-Q4.

## Launch test
1. system.log: "script: mod loaded [dlva_shocks]", "[SHOCKS] loaded"; grain still loads.
2. sq ::dlva_shocks_force("levant_1202") then sq ::dlva_shocks_tick(): notice lists the towns; Acre's walls show damage in its building list.
3. If you own a hit town, the repair card appears. Save, accept, check walls 100% and treasury down. Reload, accept again: one charge only (probe shows receipt ask:levant_1202:<id>).
4. Without forcing, from 1197 the log shows one "[SHOCKS] ... roll N vs C%" line per quarter; reloading the same quarter shows the same roll.
5. Grain cutoff: sq ::Campaign.current().year = 1700 then sq ::dlva_grain_force() and sq ::dlva_grain_tick(): no card opens. (Moves the date only; use a throwaway save.)

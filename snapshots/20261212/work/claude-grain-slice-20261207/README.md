# DLVA grain shortage slice (2026-12-07)

Slice 3 of MECHANICS-FROM-DONORS.md: one settlement's grain shortage and recovery.
Thread "Build donor campaign mechanics". Clock decision (Ian, 2026-12-07): keep the summer 1180 start;
events read the engine's year and season (winter Q1, spring Q2, summer Q3, autumn Q4; turn 0 = 1180-Q3).

## Installs (one new file, nothing replaced)
- script/modules/dlva_grain.nut -> <Medieval II Total War>\script\modules\dlva_grain.nut
- SHA-256 eac3881ee6d117a2723a685e5b4a463297cc5ac68f67b508c4fc7a96beed0b5f

## Rollback
- Run rollback.bat (deletes the file), or replace it with a copy that has LIVE = false.
- Saves keep a small ::persistent.dlvaGrain table; it is ignored once the file is gone.

## Launch test (new 1180 campaign)
1. system.log shows "script: mod loaded [dlva_grain]" and "[GRAIN] loaded", then "[GRAIN] bound to <capital>".
2. Console: sq ::dlva_grain_force() then sq ::dlva_grain_tick(). The "grain stores run low" accept/decline card appears.
3. Accept. Treasury drops 600; "Grain is contracted" notice names a due quarter. Save (save A).
4. sq ::dlva_grain_force_result("partial") then sq ::dlva_grain_tick(): "Only part of the cargo arrives", 1 turn unrest, -1% population.
5. Save (save B). Reload save B, end turn. The hearing refunds 150 florins ONCE. Reload B again, end turn: same single refund, probe shows one receipt per step.
6. Reload save A, end turns until the due quarter: the result is the one saved at signing (probe shows it), not a new roll.
7. Second shortage: sq ::dlva_grain_force() then sq ::dlva_grain_tick() (forcing skips the cooldown). Decline: the reserve opens (1 -> 0) and no shipment stage appears. A third forced shortage with reserve 0 rations instead.
8. sq ::dlva_grain_probe() at any point prints state to system.log under [GRAIN].

Not covered yet: the 1699-Q4/1700 cutoff check (the slice has no end date; it runs open-ended like the campaign).

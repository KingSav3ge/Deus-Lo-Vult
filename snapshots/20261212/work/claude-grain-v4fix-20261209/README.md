# Grain v4.1 compile fix (2026-12-09)
v4 used `base` as a table key; `base` is reserved in Squirrel, so dlva_grain.nut failed to compile (12-09 test). v4.1 renames it to `norm`. No other change.
Built on live v4 5fca6295 (backed up to backup\ at install). New hash: SHA256SUMS. Rollback: rollback.bat.
Check after launch: "[GRAIN] registered" in system.log, no "MOD FAILED [dlva_grain]".

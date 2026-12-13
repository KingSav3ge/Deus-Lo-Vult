# ROLLBACK: landmark sepia stage 2026-12-04

**Status: STAGED ONLY. Nothing has been installed.** The live Steam mod folder was only read.

If this stage is installed later, it overwrites **378 live files** under
`C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data\ui\`:

- `ui/<culture>/buildings/#<culture>_<level>_constructed.tga` (300x245)
- `ui/<culture>/buildings/#<culture>_<level>.tga` (icon, 78x62)
- `ui/<culture>/buildings/construction/#<culture>_<level>.tga` (construction, 78x62; mesoamerican 64x51)

Cultures: northern_european, southern_european, eastern_european, greek and middle_eastern, each for the 25 staged levels (375 files), plus mesoamerican monks_mound (3 files).
The full list is in `MANIFEST.csv` (`path`). `live_sha256_before` is the hash of each live file when it was staged.

Byte-identical copies of all 378 live files are in `backup-original\data\` (hash-checked on copy).

## One-command rollback (PowerShell, game closed)

```powershell
Copy-Item -Path "C:\Users\ian_c\Documents\DLVA\work\landmark-sepia-stage-20261204\backup-original\data\*" -Destination "C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data" -Recurse -Force
```

After a rollback, check that each live file's hash matches `live_sha256_before` in MANIFEST.csv.

Before any install: if another thread has changed any of these live files since 2026-12-04, its hash will no longer match `live_sha256_before`. In that case, rebuild the stage on the live files first (`tools\build.py`).

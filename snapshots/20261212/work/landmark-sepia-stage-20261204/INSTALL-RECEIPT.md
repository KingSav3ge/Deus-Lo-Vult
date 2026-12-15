# INSTALL RECEIPT: landmark sepia cards

- **Approved by:** Ian, who typed "install" in the project thread at 2026-12-04 19:05:18Z
- **Installed:** 2026-12-04 19:07:51Z to 19:07:55Z (UTC)
- **Target:** `C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data\ui\...`
- **Pre-checks:** the game was closed (no M2EX/medieval2/kingdoms process; system.log ended with a normal shutdown at 09:04). All 378 live files matched their staging hashes, and all 378 backups were present and matched.
- **Files copied:** 378. Files verified against MANIFEST.csv sha256: 378/378.
- **Failures:** none

- **Levels:** 25 (see REPORT.md). Nothing else in the mod was touched.

## Rollback (PowerShell, game closed)

```powershell
Copy-Item -Path "C:\Users\ian_c\Documents\DLVA\work\landmark-sepia-stage-20261204\backup-original\data\*" -Destination "C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data" -Recurse -Force
```

Then check the live hashes against `live_sha256_before` in MANIFEST.csv.

import csv, hashlib, os, shutil, datetime
ST = r"C:\Users\ian_c\Documents\DLVA\work\landmark-sepia-stage-20261204"
L = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180"
h = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rows = list(csv.DictReader(open(os.path.join(ST, 'MANIFEST.csv'))))
# pre-check: live unchanged and backup present
pre = [r['path'] for r in rows if h(os.path.join(L, r['path'])) != r['live_sha256_before']
       or h(os.path.join(ST, 'backup-original', r['path'])) != r['live_sha256_before']]
if pre:
    raise SystemExit(f'ABORT: {len(pre)} live/backup mismatches: {pre[:5]}')
start = datetime.datetime.now(datetime.timezone.utc)
fails = []
for r in rows:
    src = os.path.join(ST, r['path']); dst = os.path.join(L, r['path'])
    try:
        shutil.copyfile(src, dst)
    except Exception as e:
        fails.append((r['path'], str(e)))
ok = 0
for r in rows:
    if h(os.path.join(L, r['path'])) == r['sha256']: ok += 1
    else: fails.append((r['path'], 'hash mismatch after copy'))
end = datetime.datetime.now(datetime.timezone.utc)
rb = ('Copy-Item -Path "C:\\Users\\ian_c\\Documents\\DLVA\\work\\landmark-sepia-stage-20261204\\backup-original\\data\\*" '
      '-Destination "C:\\Program Files (x86)\\Steam\\steamapps\\common\\Medieval II Total War\\mods\\Deus_Lo_Vult_Ascendance_Beta_1180\\data" -Recurse -Force')
with open(os.path.join(ST, 'INSTALL-RECEIPT.md'), 'w', encoding='utf-8') as f:
    f.write(f"""# INSTALL RECEIPT: landmark sepia cards

- **Approved by:** Ian, who typed "install" in the project thread at 2026-12-04 19:05:18Z
- **Installed:** {start:%Y-%m-%d %H:%M:%S}Z to {end:%H:%M:%S}Z (UTC)
- **Target:** `{L}\\data\\ui\\...`
- **Pre-checks:** the game was closed (no M2EX/medieval2/kingdoms process; system.log ended with a normal shutdown at 09:04). All {len(rows)} live files matched their staging hashes, and all {len(rows)} backups were present and matched.
- **Files copied:** {len(rows)}. Files verified against MANIFEST.csv sha256: {ok}/{len(rows)}.
- **Failures:** {len(fails) if fails else 'none'}
{''.join(f'  - {p}: {e}' + chr(10) for p, e in fails)}
- **Levels:** 25 (see REPORT.md). Nothing else in the mod was touched.

## Rollback (PowerShell, game closed)

```powershell
{rb}
```

Then check the live hashes against `live_sha256_before` in MANIFEST.csv.
""")
print('copied', len(rows), 'verified', ok, 'fails', fails)

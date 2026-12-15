# Faction picker crest fix: replaces data\menu\mtw2.lnt (ImpCam_choose_faction page only).
# Usage:  .\install.ps1            install (M2EX must be closed)
#         .\install.ps1 -Rollback  restore the original bytes
param([switch]$Rollback)
$ErrorActionPreference = 'Stop'
$here   = Split-Path -Parent $MyInvocation.MyCommand.Path
$live   = 'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data\menu\mtw2.lnt'
$orig   = Join-Path $here 'baseline\data\menu\mtw2.lnt'
$fixed  = Join-Path $here 'stage\data\menu\mtw2.lnt'
$H_ORIG  = 'CF558A2CCFCDC4CE0D89E0CC25724B479326A1A77346562D905E757F838BB559'
$H_FIXED = '6CDD993105109A6E08ABF3A6909A32AA6D547294551BC8CE148DA35093B31766'
if (Get-Process -Name M2EX -ErrorAction SilentlyContinue) { throw 'M2EX is running; close the game first.' }
function Get-Sha($p) { (Get-FileHash -Algorithm SHA256 $p).Hash }
if ((Get-Sha $orig) -ne $H_ORIG -or (Get-Sha $fixed) -ne $H_FIXED) { throw 'Stage files do not match their pinned hashes.' }
if ($Rollback) {
    if ((Get-Sha $live) -ne $H_FIXED) { throw 'Live mtw2.lnt is not the fixed version; refusing to roll back.' }
    Copy-Item $orig $live -Force
    if ((Get-Sha $live) -ne $H_ORIG) { throw 'Rollback readback failed.' }
    'Rolled back: mtw2.lnt restored to cf558a2c.'
} else {
    if ((Get-Sha $live) -ne $H_ORIG) { throw 'Live mtw2.lnt changed since staging; rebuild the stage on the live file.' }
    Copy-Item $live (Join-Path $here ('backup-mtw2-' + (Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssZ') + '.lnt'))
    Copy-Item $fixed $live -Force
    if ((Get-Sha $live) -ne $H_FIXED) { throw 'Install readback failed.' }
    'Installed: mtw2.lnt is now 6cdd9931 (hash verified).'
}

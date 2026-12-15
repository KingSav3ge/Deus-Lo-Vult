# One-line fix for dlva_building_reserve_pilot.nut (line 123: delete -> $rawdelete).
# Usage:  .\install.ps1          (install, with M2EX closed)
#         .\install.ps1 -Rollback
param([switch]$Rollback)
$ErrorActionPreference = 'Stop'
$here  = Split-Path -Parent $MyInvocation.MyCommand.Path
$live  = 'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\script\modules\dlva_building_reserve_pilot.nut'
$orig  = Join-Path $here 'dlva_building_reserve_pilot.nut.live'
$fixed = Join-Path $here 'dlva_building_reserve_pilot.nut'
$H_ORIG  = '2E4231D214FC5327737F631F93255D768742313AB5402FA4544DB224430BF39C'
$H_FIXED = '85500412CFD4FEFC598F4EBD96FACE79F8FC4C6584629841D283A647133DCF75'
if (Get-Process -Name M2EX -ErrorAction SilentlyContinue) { throw 'M2EX is running; close the game first.' }
function Get-Sha($p) { (Get-FileHash -Algorithm SHA256 $p).Hash }
if ((Get-Sha $orig) -ne $H_ORIG -or (Get-Sha $fixed) -ne $H_FIXED) { throw 'Stage files do not match their pinned hashes.' }
if ($Rollback) {
    if ((Get-Sha $live) -ne $H_FIXED) { throw 'Live file is not the fixed version; refusing to roll back.' }
    Copy-Item $orig $live -Force
    if ((Get-Sha $live) -ne $H_ORIG) { throw 'Rollback readback failed.' }
    'Rolled back: live file restored to 2e4231d2.'
} else {
    if ((Get-Sha $live) -ne $H_ORIG) { throw 'Live file changed since staging; rebuild the stage on the live file.' }
    Copy-Item $live (Join-Path $here ("backup-" + (Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssZ') + ".nut"))
    Copy-Item $fixed $live -Force
    if ((Get-Sha $live) -ne $H_FIXED) { throw 'Install readback failed.' }
    'Installed: live file is now 85500412 (hash verified).'
}

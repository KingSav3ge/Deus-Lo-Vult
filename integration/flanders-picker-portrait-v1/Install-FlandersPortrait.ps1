#requires -Version 7.5
[CmdletBinding()]
param(
    [ValidateSet('Plan','Apply','Rollback')][string]$Mode='Plan',
    [Parameter(Mandatory)][ValidatePattern('^[A-Za-z0-9][A-Za-z0-9_-]{0,39}$')][string]$TrialId,
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-f]{64}$')][string]$VisualSha,
    [ValidatePattern('^[0-9a-f]{64}$')][string]$ApplyReceiptSha,
    [string]$OperatorAuthorization
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
if(!$IsWindows){throw 'Use portable replay.py for a read-only non-Windows receiver'}
if($Mode -ceq 'Plan'){
    if($OperatorAuthorization -or $ApplyReceiptSha){throw 'Plan takes no write authorization'}
} else {
    if($OperatorAuthorization -cne "FLANDERS-PRODUCTION-$($Mode.ToUpperInvariant())"){
        throw 'Explicit coordinator authorization required'
    }
    if(($Mode -ceq 'Rollback') -ne [bool]$ApplyReceiptSha){throw 'Only rollback takes the closed apply receipt SHA'}
}

$work=Join-Path $HOME 'Documents/DLVA/work'
$game=Join-Path ([Environment]::GetEnvironmentVariable('ProgramFiles(x86)')) 'Steam/steamapps/common/Medieval II Total War'
$modName='Deus_Lo_Vult_Ascendance_Beta_1180'
$mod=Join-Path $game "mods/$modName"
$exe=Join-Path $game 'M2EX.exe'
$cfg=Join-Path $work 'qa-noautosave-preflight-20261122/dlva-qa-noautosave.cfg'
$py=Join-Path (Split-Path -Parent $work) 'DLVA-Python31317/python.exe'
$native=Join-Path $work 'flanders-portrait-native-48d9ffc-20261129'
$scotDir=Join-Path $work 'scotland-ug1-arm-a-48d9ffc-20261129'
$ownedCache=Join-Path $mod 'data/world/maps/base/map.rwm'

function Source-Text([string]$Path,[string]$Sha) {
    $bytes = [IO.File]::ReadAllBytes($Path)
    $actual = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes)).ToLowerInvariant()
    if ($actual -cne $Sha) { throw "Pinned file differs: $([IO.Path]::GetFileName($Path))" }
    [Text.Encoding]::UTF8.GetString($bytes).TrimStart([char]0xfeff)
}
function Source-Ast([string]$Path,[string]$Sha) {
    $tokens=$null; $errors=$null
    $tree=[Management.Automation.Language.Parser]::ParseInput((Source-Text $Path $Sha),[ref]$tokens,[ref]$errors)
    if ($errors.Count) { throw 'Reviewed source parse differs' }
    $tree
}
function Reviewed-Functions($Tree,[string[]]$Names) {
    $defs=@($Tree.EndBlock.Statements | Where-Object {
        $_ -is [Management.Automation.Language.FunctionDefinitionAst] -and $_.Name -cin $Names
    })
    if ($defs.Count -ne $Names.Count -or @($defs.Name|Sort-Object -Unique).Count -ne $Names.Count) {
        throw 'Reviewed function scope differs'
    }
    [scriptblock]::Create($defs.Extent.Text -join [Environment]::NewLine)
}

$devon=Source-Ast (Join-Path $work 'devon-native-stream-drain-20261129/Invoke-DevonPostChester-StreamGuard.ps1') '8adb0121b992c07399382bd0f0e199565918e1b0fa6c8fb530b89284e11dfd47'
. (Reviewed-Functions $devon @('Get-SafeItem','Get-Pin','Assert-Pin','Sha-Bytes','Save-Receipt','Inventory','Get-SavePaths'))
$scot=Source-Ast (Join-Path $scotDir 'Invoke-ArmA.ps1') '3a39ac1ea40d6ace4516b3a7c64d5ec13adf16f9dbe6aa3f8774a81b21f07931'
. (Reviewed-Functions $scot @('No-Game','No-Caches','Json','Exact-Saves','Exact-File','In-Window','Initialize-CacheGuard'))
$null=Source-Text (Join-Path $native 'Invoke-FlandersPicker.ps1') 'f73c672ffd4078c390e9cd71c1ea1b5d1cdc8cbb8b5e6f2bf840e5efea4b6adc'
. ([scriptblock]::Create((Source-Text (Join-Path $native 'PortraitTransaction.ps1') '7c28ad0cd61d7e3f6c8b27b66a5ce6813855a8b71f26b5746f6438e32370295c')))
. ([scriptblock]::Create((Source-Text (Join-Path $PSScriptRoot 'PairedAcceptance.ps1') '68a7b98bdf18dc599d09a8b54ab27aebdfb555d266cd068208a19da0cad70fe3')))
$expected=Source-Text (Join-Path $scotDir 'RECEIVER.json') '3cdbb9ec3ac45a67264e7c588a86df08394a732b6564cd2dd814b618cea5ff4f' | ConvertFrom-Json -AsHashtable
$known=Source-Text (Join-Path $work $expected.save_receipt.path) $expected.save_receipt.sha | ConvertFrom-Json -AsHashtable
$spec=Source-Text (Join-Path $PSScriptRoot 'contract.json') '1736c2ad172cade8d9de9586461d77333e3b6ca672349fc33b9faac1b0fd36f3' | ConvertFrom-Json -AsHashtable
$replay=Join-Path $PSScriptRoot 'replay.py'
$null=Assert-Pin $replay '344f4de872ac70eb16c74ba95833e65a3b29a5771088cb2b7e670ad4dacdcf22'
$null=Assert-Pin $py '7c2fc2b303a4ee3cc14cc17b47bc6e8bca98c78792edd123b846a560da44b203'
if($spec.main -cne $expected.main){throw 'Source and reviewed MSI receiver disagree'}
$source=Join-Path $mod $spec.source
$parentRel='data/menu/symbols/fe_faction_units'
$parent=Join-Path $mod $parentRel

$locals = @((Join-Path $HOME 'AppData/Local'),$env:LOCALAPPDATA) | Sort-Object -Unique
$roots = @($game,$mod)
foreach($local in $locals) {
    $virtual = Join-Path $local ('VirtualStore/' + $game.Substring([IO.Path]::GetPathRoot($game).Length))
    $roots += $virtual,(Join-Path $virtual "mods/$modName")
}
$roots = @($roots | Sort-Object -Unique)
$saveRoots = @($roots | ForEach-Object { Join-Path $_ 'saves' })
$cachePaths = @(
    foreach($root in $roots) {
        foreach($map in 'base','campaign/imperial_campaign','campaign/Ascendance_Editing') {
            Join-Path $root "data/world/maps/$map/map.rwm"
        }
        foreach($dir in 'data/text','data/text/english') {
            foreach($stem in 'campaign_descriptions','imperial_campaign_regions_and_settlement_names','expanded') {
                foreach($suffix in '.txt.strings.bin','.strings.bin') { Join-Path $root "$dir/$stem$suffix" }
            }
        }
    }
)

function Receiver([string]$State) {
    No-Game
    No-Caches
    $null=Exact-File $exe $expected.exe
    $null=Exact-File $cfg $expected.profile
    foreach($rel in $expected.mod.Keys) { $null=Exact-File (Join-Path $mod $rel) $expected.mod[$rel] }
    foreach($root in $roots) {
        if($root -ine $mod -and @(Portrait-Matches (Join-Path $root $parentRel)).Count){throw 'Conflicting portrait outside the selected mod'}
        if($root -ieq $game){continue}
        foreach($relative in @('data/descr_caps_ex.txt','data/descr_toggles_ex.txt',
            'data/descr_aerial_map_ground_types.txt','data/descr_aerial_map_tile_models.txt')){
            if(Get-SafeItem (Join-Path $root $relative)){throw 'Terrain fence differs'}
        }
    }
    $result=& $py '-I' '-B' $replay '--receiver' $mod '--expect' $State
    if($LASTEXITCODE -ne 0){throw 'Exact portrait receiver refused'}
    $check=($result -join [Environment]::NewLine)|ConvertFrom-Json -AsHashtable
    if($check.status -cne 'EXACT_RECEIVER' -or $check.state -cne $State -or $check.main -cne $spec.main -or
        $check.protected_pins -ne 12 -or $check.destination -cne $spec.destination -or
        $check.portrait.bytes -ne $spec.portrait.bytes -or $check.portrait.sha256 -cne $spec.portrait.sha256){
        throw 'Portable receiver attestation differs'
    }
    $scene=Get-Pin (Join-Path $mod 'data/world/maps/campaign/imperial_campaign/descr_strat.txt')
    if($scene.createdTicks -ne 639315279272892089 -or $scene.writtenTicks -ne 639314721885133102){throw 'Scene timestamp differs'}
    $small=[ordered]@{}
    foreach($leaf in $expected.small.Keys){
        $row=$expected.small[$leaf]
        $pin=Assert-Pin (Join-Path $game $leaf) $row.sha256
        if($pin.bytes -ne $row.bytes -or $pin.createdTicks -ne [long]$row.created -or $pin.writtenTicks -ne [long]$row.written){
            throw 'Incidental original file metadata differs'
        }
        $small[$leaf]=$pin
    }
    [ordered]@{saves=(Exact-Saves);small=$small;portrait_parent=(Portrait-Parent $parent)}
}

$mutex=[Threading.Mutex]::new($false,'Local\DLVA-SingleInstall-B94-DevonTrial')
$legacy=[Threading.Mutex]::new($false,'Local\DLVA-Exclusive-Operator')
$locked=$false; $oldLocked=$false
$locks=[Collections.Generic.List[IO.FileStream]]::new()
try {
    try {$locked=$mutex.WaitOne(0)} catch [Threading.AbandonedMutexException] {$locked=$true;throw 'Native slot was abandoned'}
    if(!$locked){throw 'Native slot is busy'}
    try {$oldLocked=$legacy.WaitOne(0)} catch [Threading.AbandonedMutexException] {$oldLocked=$true;throw 'Legacy native lock was abandoned'}
    if(!$oldLocked){throw 'Legacy native slot is busy'}
    $state=if($Mode -ceq 'Rollback'){'after'}else{'before'}
    $current=Receiver $state
    foreach($name in $current.saves.Keys){
        $stream=[IO.File]::Open($name,'Open','Read','Read')
        $locks.Add($stream)
        $sha=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($stream)).ToLowerInvariant()
        if($stream.Length -ne $current.saves[$name].bytes -or $sha -cne $current.saves[$name].sha256){
            throw 'Protected save changed before locking'
        }
    }
    $pair=Join-Path $native "trial-$TrialId"
    $journal=Join-Path $PSScriptRoot "production-$TrialId"
    $appliedPath=Join-Path $journal 'APPLIED.json'
    $applied=$null
    $original=$current.portrait_parent
    if($Mode -ceq 'Rollback'){
        $applied=Read-Receipt $appliedPath $ApplyReceiptSha
        if($applied.schema -cne 'dlva-flanders-production/1' -or $applied.trial -cne $TrialId -or
            $applied.main -cne $spec.main -or $applied.visual_sha256 -cne $VisualSha -or
            $applied.destination -cne $spec.destination -or $applied.ownership.pin.sha256 -cne $spec.portrait.sha256 -or
            $applied.ownership.pin.bytes -ne $spec.portrait.bytes -or
            (Json $applied.ownership.staged_parent) -cne (Json $current.portrait_parent) -or
            (Get-SafeItem (Join-Path $journal 'ROLLED-BACK.json'))){throw 'Apply receipt does not own the current portrait'}
        $original=$applied.parent_before
    }
    $baseline=[ordered]@{saves=$current.saves;small=$current.small;portrait_parent=$original}
    $fingerprint=Sha-Bytes ([Text.Encoding]::UTF8.GetBytes((Json $baseline)))
    $accepted=Confirm-PairedAcceptance $pair $TrialId $spec $fingerprint $VisualSha
    if($Mode -ceq 'Plan'){
        @{status='READY_READ_ONLY';main=$spec.main;trial=$TrialId;visual_sha256=$VisualSha;
          target=$spec.destination;postimage=$spec.portrait;save_locks=$locks.Count;cache_paths=$cachePaths.Count} | ConvertTo-Json -Depth 8
        return
    }
    Initialize-CacheGuard
    No-Game
    if($Mode -ceq 'Rollback'){
        if($applied.receiver_before -cne $fingerprint -or (Json $applied.accepted) -cne (Json $accepted)){
            throw 'Apply ownership is from a different production decision'
        }
        Undo-Portrait $parent $spec.portrait $original $applied.ownership
        if((Json (Receiver 'before')) -cne (Json $baseline)){throw 'Restored receiver differs'}
        Save-Receipt (Join-Path $journal 'ROLLED-BACK.json') @{
            status='EXACT_VACANCY_RESTORED';apply_sha256=$ApplyReceiptSha;receiver_before=$fingerprint;trial=$TrialId
        }
        return
    }
    if(Get-SafeItem $journal){throw 'Production journal ID already exists'}
    [void](New-Item -ItemType Directory -Path $journal)
    Save-Receipt (Join-Path $journal 'INTENT.json') @{
        main=$spec.main;trial=$TrialId;destination=$spec.destination;postimage=$spec.portrait;
        receiver_before=$fingerprint;parent_before=$original;accepted=$accepted
    }
    $ownership=@{created=0;pin=$null;staged_parent=$null}
    try {
        Arm-Portrait $parent ([IO.File]::ReadAllBytes($source)) $spec.portrait $original $ownership
        Save-Receipt (Join-Path $journal 'OWNERSHIP.json') $ownership
        $after=Receiver 'after'
        if((Json $after.saves) -cne (Json $baseline.saves) -or (Json $after.small) -cne (Json $baseline.small) -or
            (Json $after.portrait_parent) -cne (Json $ownership.staged_parent)){throw 'Postimage or protected state differs'}
        Save-Receipt $appliedPath ([ordered]@{
            schema='dlva-flanders-production/1';main=$spec.main;trial=$TrialId;visual_sha256=$VisualSha;
            destination=$spec.destination;receiver_before=$fingerprint;parent_before=$original;
            ownership=$ownership;accepted=$accepted
        })
    } catch {
        if($ownership.created){
            try { Undo-Portrait $parent $spec.portrait $original $ownership }
            catch { throw "Apply held after a write. Preserve the journal and target. $($_.Exception.Message)" }
        }
        throw
    }
    Get-Pin $appliedPath | ConvertTo-Json
} finally {
    try { foreach($stream in $locks){$stream.Dispose()} } finally {
        if($oldLocked){$legacy.ReleaseMutex()}
        $legacy.Dispose()
        if($locked){$mutex.ReleaseMutex()}
        $mutex.Dispose()
    }
}

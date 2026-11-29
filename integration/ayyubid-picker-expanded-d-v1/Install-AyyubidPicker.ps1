#requires -Version 7.5
[CmdletBinding()]
param(
    [ValidateSet('Plan','Rehearse','Apply','Rollback')][string]$Mode = 'Plan',
    [string]$Approval
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$work = Split-Path -Parent $PSScriptRoot
$game = Join-Path ([Environment]::GetEnvironmentVariable('ProgramFiles(x86)')) 'Steam/steamapps/common/Medieval II Total War'
$mod = Join-Path $game 'mods/Deus_Lo_Vult_Ascendance_Beta_1180'
$trial = Join-Path $work 'ayyubid-expanded-key-probe-20261129/trial-root1320d/D'
$provider = Join-Path $work 'devon-native-stream-drain-20261129/Invoke-DevonPostChester-StreamGuard.ps1'

function Digest([byte[]]$Body) {
    [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($Body)).ToLowerInvariant()
}
$helper = [IO.File]::ReadAllBytes($provider)
if ((Digest $helper) -cne '8adb0121b992c07399382bd0f0e199565918e1b0fa6c8fb530b89284e11dfd47') {
    throw 'Reviewed Windows file helper differs'
}
$tokens = $null
$errors = $null
$ast = [Management.Automation.Language.Parser]::ParseInput(
    [Text.Encoding]::UTF8.GetString($helper).TrimStart([char]0xfeff),[ref]$tokens,[ref]$errors)
$names = @('Get-SafeItem','Get-Pin','Assert-Pin','Sha-Bytes','Put-Exact')
$defs = @($ast.EndBlock.Statements | Where-Object {
    $_ -is [Management.Automation.Language.FunctionDefinitionAst] -and $_.Name -cin $names
})
if ($errors.Count -or $defs.Count -ne $names.Count -or @($defs.Name | Sort-Object -Unique).Count -ne $names.Count) {
    throw 'Pinned file helper syntax or scope differs'
}
. ([scriptblock]::Create($defs.Extent.Text -join [Environment]::NewLine))
function Item([string]$Path) {
    $o = Get-SafeItem $Path
    if ($o -and ($o.Name -cne [IO.Path]::GetFileName($Path) -or $o.LinkType)) { throw "Aliased path: $($o.Name)" }
    $o
}
function Body([string]$Path,$Pin) {
    $o = Item $Path
    if (!$o -or $o.PSIsContainer) { throw "Missing ordinary file: $([IO.Path]::GetFileName($Path))" }
    $b = [IO.File]::ReadAllBytes($Path)
    if ($b.Length -ne $Pin.bytes -or (Digest $b) -cne $Pin.sha256) { throw "File pin differs: $($o.Name)" }
    return ,$b
}
function NativeRecord([string]$Name,[string]$Sha) {
    $p = Join-Path $trial $Name
    $pin = Assert-Pin $p $Sha
    [Text.Encoding]::UTF8.GetString((Body $p $pin)) | ConvertFrom-Json -AsHashtable
}
function Emit([string]$Name,$Record) {
    $p = Join-Path $PSScriptRoot $Name
    $stream = [IO.File]::Open($p,'CreateNew','Write','None')
    try {
        $stream.Write([Text.Encoding]::UTF8.GetBytes(($Record | ConvertTo-Json -Depth 10) + [char]10))
        $stream.Flush($true)
    } finally { $stream.Dispose() }
}
function Check-Closed {
    if (@(Get-Process -Name M2EX,medieval2,kingdoms -ErrorAction SilentlyContinue).Count) { throw 'Game must be closed' }
}
function Check-Witness {
    $scenePath = Join-Path $mod 'data/world/maps/campaign/imperial_campaign/descr_strat.txt'
    $null = Body $scenePath $contract.scene
    $scene = Item $scenePath
    if ($scene.CreationTimeUtc.Ticks -ne [long]$contract.scene.created -or
        $scene.LastWriteTimeUtc.Ticks -ne [long]$contract.scene.written) { throw 'Accepted scene timestamps differ' }
    $virtual = Join-Path $env:LOCALAPPDATA ('VirtualStore/' + $game.Substring([IO.Path]::GetPathRoot($game).Length))
    $roots = @($game,$mod,$virtual,(Join-Path $virtual ('mods/' + [IO.Path]::GetFileName($mod))))
    foreach ($row in $contract.imperial) { $null = Body (Join-Path $mod $row.path) $row }
    foreach ($name in $closed.small.Keys) {
        $path = Join-Path $game $name
        $identity = Get-Pin $path
        if (!$identity -or $identity.bytes -ne $closed.small[$name].bytes -or
            $identity.sha256 -cne $closed.small[$name].sha256) { throw "Guarded runtime file differs: $name" }
    }
    foreach ($root in $roots) {
        foreach ($map in $contract.guards.map_scopes) {
            if (Get-SafeItem (Join-Path $root "data/world/maps/$map/map.rwm")) { throw "Unexpected map cache: $map" }
        }
        foreach ($dir in 'data/text','data/text/english') {
            foreach ($stem in $contract.guards.cache_stems) {
                foreach ($suffix in $contract.guards.cache_suffixes) {
                    if (Get-SafeItem (Join-Path $root "$dir/$stem$suffix")) { throw "Unexpected locale cache: $stem$suffix" }
                }
            }
        }
        if ($root -cne $game) {
            foreach ($name in 'packs','data/packs') {
                $pack = Get-SafeItem (Join-Path $root $name)
                if ($pack -and (!$pack.PSIsContainer -or @($pack.EnumerateFileSystemInfos('*.pack')).Count)) {
                    throw 'Unexpected mod or VirtualStore pack provider'
                }
            }
        }
        if ($root -cne $mod -and (Get-SafeItem (Join-Path $root $contract.portrait.path))) {
            throw 'Unexpected alternate Ayyubid portrait'
        }
    }
    $seen = @(
        foreach ($root in $roots) {
            $dir = Get-SafeItem (Join-Path $root 'saves')
            if ($dir) { $dir.EnumerateFiles() | Where-Object { $_.Extension -ieq '.sav' } }
        }
    )
    if ($seen.Count -ne 5 -or $closed.saves.Count -ne 5) { throw 'Expected exactly the five Trial D saves' }
    foreach ($entry in $seen) {
        $pin = $closed.saves[$entry.FullName]
        $live = Get-Pin $entry.FullName
        if (!$pin -or $live.bytes -ne $pin.bytes -or $live.sha256 -cne $pin.sha256 -or
            $live.createdTicks -ne $pin.createdTicks -or $live.writtenTicks -ne $pin.writtenTicks) {
            throw 'Protected save content or metadata differs'
        }
    }
}

function Caption-Body([byte[]]$Raw,$Row,[bool]$Reverse) {
    $addition = [Text.Encoding]::Unicode.GetBytes($contract.key + $contract.caption + [char]13 + [char]10)
    $at = [int]$contract.offset
    $skip = if ($Reverse) { $addition.Length } else { 0 }
    $push = if ($Reverse) { 0 } else { $addition.Length }
    $expected = if ($Reverse) { $Row.before } else { $Row.after }
    if ($Raw[0] -ne 255 -or $Raw[1] -ne 254) { throw 'Expected UTF-16LE BOM' }
    if ($Reverse -and (Digest $Raw[$at..($at+$skip-1)]) -cne (Digest $addition)) { throw 'Caption inverse token differs' }
    $out = [byte[]]::new($Raw.Length - $skip + $push)
    [Array]::Copy($Raw,0,$out,0,$at)
    if ($push) { [Array]::Copy($addition,0,$out,$at,$push) }
    [Array]::Copy($Raw,$at+$skip,$out,$at+$push,$Raw.Length-$at-$skip)
    if ($out.Length -ne $expected.bytes -or (Digest $out) -cne $expected.sha256) { throw 'Caption output pin differs' }
    return ,$out
}

function Plan([string]$Root,[bool]$Reverse,[bool]$ExactTimes) {
    $entries = @(
        foreach ($row in $contract.mirrors) {
            $path = Join-Path $Root $row.path
            $expected = if ($Reverse) { $row.after } else { $row.before }
            $before = Body $path $expected
            $item = Item $path
            if ([int]$item.Attributes -ne $row.attributes -or ($ExactTimes -and
                ($item.CreationTimeUtc.Ticks -ne [long]$row.created -or $item.LastWriteTimeUtc.Ticks -ne [long]$row.written))) {
                throw "Caption mirror metadata differs: $($row.path)"
            }
            $post = Caption-Body $before $row $Reverse
            $inverse = Caption-Body $post $row (!$Reverse)
            if ((Digest $inverse) -cne $expected.sha256) { throw 'Caption inverse differs' }
            @{path=$path; before=$before; after=$post; created=$item.CreationTimeUtc.Ticks; written=$item.LastWriteTimeUtc.Ticks; attributes=[int]$item.Attributes}
        }
    )
    $asset = Body (Join-Path $Root $contract.portrait.source) $contract.portrait
    $portrait = Join-Path $Root $contract.portrait.path
    $folder = Split-Path -Parent $portrait
    $parent = Split-Path -Parent $folder
    if (!(Item $parent).PSIsContainer) { throw 'Expected portrait parent' }
    if ($Reverse) {
        $dir = Item $folder
        if (!$dir -or !$dir.PSIsContainer -or @($dir.EnumerateFileSystemInfos()).Count -ne 1) { throw 'Portrait folder scope differs' }
        $null = Body $portrait $contract.portrait
    } elseif (Item $folder) { throw 'Portrait folder is occupied' }
    @{entries=$entries; portrait=$portrait; folder=$folder; parent=$parent; asset=$asset;
      parentTime=(Item $parent).LastWriteTimeUtc.Ticks; reverse=$Reverse; ownedDir=$null; ownedFile=$null}
}
function Match-Pin($Entry,[byte[]]$Expected) {
    $p = Assert-Pin $Entry.path (Digest $Expected)
    if ($p.bytes -ne $Expected.Length -or $p.createdTicks -ne $Entry.created -or $p.writtenTicks -ne $Entry.written -or
        [int](Item $Entry.path).Attributes -ne $Entry.attributes) { throw 'Caption metadata differs' }
}
function Put-Portrait($Plan) {
    if (Item $Plan.folder) { throw 'Portrait folder is occupied' }
    $dir = New-Item -ItemType Directory -Path $Plan.folder
    $Plan.ownedDir = $dir.CreationTimeUtc.Ticks
    $f = [IO.File]::Open($Plan.portrait,'CreateNew','Write','None')
    try {
        $Plan.ownedFile = [IO.File]::GetCreationTimeUtc($f.SafeFileHandle).Ticks
        $f.Write($Plan.asset)
        $f.Flush($true)
    } finally { $f.Dispose() }
}
function Remove-Portrait($Plan) {
    $null = Body $Plan.portrait $contract.portrait
    $dir = Item $Plan.folder
    if (@($dir.EnumerateFileSystemInfos()).Count -ne 1) { throw 'Foreign portrait-folder entry' }
    [IO.File]::Delete($Plan.portrait)
    [IO.Directory]::Delete($Plan.folder,$false)
}
function Restore-Parent($Plan) {
    [IO.Directory]::SetLastWriteTimeUtc($Plan.parent,[datetime]::new($Plan.parentTime,[DateTimeKind]::Utc))
    if ((Item $Plan.parent).LastWriteTimeUtc.Ticks -ne $Plan.parentTime) { throw 'Portrait parent timestamp differs' }
}
function Change($Plan,[bool]$Production) {
    $done = [Collections.Generic.List[object]]::new()
    $portraitStarted = $false
    try {
        foreach ($e in $Plan.entries) {
            if ($Production) { Check-Closed }
            Match-Pin $e $e.before
            $done.Add($e)
            $null = Put-Exact $e.path $e.after (Digest $e.before) $e.written
            Match-Pin $e $e.after
        }
        if ($Production) { Check-Closed }
        $portraitStarted = $true
        if ($Plan.reverse) { Remove-Portrait $Plan } else { Put-Portrait $Plan }
        Restore-Parent $Plan
        if ($Plan.reverse) {
            if (Item $Plan.folder) { throw 'Portrait vacancy readback failed' }
        } else { $null = Body $Plan.portrait $contract.portrait }
        if ($Production) { Check-Closed; Check-Witness }
    } catch {
        $failure = $_.Exception.Message
        $recovery = [Collections.Generic.List[string]]::new()
        if ($Production) { Check-Closed }
        if ($portraitStarted) {
            try {
                $folder = Item $Plan.folder
                $file = Item $Plan.portrait
                if ($Plan.reverse -and !$folder) { Put-Portrait $Plan }
                elseif (!$Plan.reverse -and $file -and $Plan.ownedDir -and $Plan.ownedFile -and
                    $folder.CreationTimeUtc.Ticks -eq $Plan.ownedDir -and $file.CreationTimeUtc.Ticks -eq $Plan.ownedFile) { Remove-Portrait $Plan }
                elseif (!$Plan.reverse -and $folder -and $Plan.ownedDir -and
                    $folder.CreationTimeUtc.Ticks -eq $Plan.ownedDir -and !@($folder.EnumerateFileSystemInfos()).Count) {
                    [IO.Directory]::Delete($Plan.folder,$false)
                }
                if ([bool](Item $Plan.folder) -ne $Plan.reverse -or [bool](Item $Plan.portrait) -ne $Plan.reverse) { throw 'Portrait recovery requires operator review' }
                Restore-Parent $Plan
            } catch { $recovery.Add($_.Exception.Message) }
        }
        for ($i=$done.Count-1; $i -ge 0; $i--) {
            $e = $done[$i]
            try {
                $now = Get-Pin $e.path
                if ($now.sha256 -ceq (Digest $e.after)) {
                    if ($now.createdTicks -ne $e.created) { throw 'Foreign caption identity preserved' }
                    $null = Put-Exact $e.path $e.before (Digest $e.after) $e.written
                }
                Match-Pin $e $e.before
            } catch { $recovery.Add($_.Exception.Message) }
        }
        if ($recovery.Count) { throw "$failure | recovery hold: $($recovery -join ' | ')" }
        throw "$failure | exact attempted changes reversed"
    }
}

function Receipt-Portrait($Plan) {
    $dir = Item $Plan.folder
    $file = Item $Plan.portrait
    [ordered]@{directory_created=$dir.CreationTimeUtc.Ticks.ToString();
      file_created=$file.CreationTimeUtc.Ticks.ToString(); file_written=$file.LastWriteTimeUtc.Ticks.ToString()}
}
function Json($Value) { $Value | ConvertTo-Json -Compress -Depth 10 }

$contractPath = Join-Path $PSScriptRoot 'contract.json'
$contractPin = Assert-Pin $contractPath '5d975b3ee0f75a8e1d18e57b96eda22d60597bf4e53c9e15a66931ad17436743'
$contract = [Text.Encoding]::UTF8.GetString((Body $contractPath $contractPin)) | ConvertFrom-Json -AsHashtable
$closed = NativeRecord 'CLOSED.json' $contract.native.closure
$observed = NativeRecord 'OBSERVATION.json' $contract.native.operator
$process = NativeRecord 'PROCESS.json' $contract.native.process
$null = Assert-Pin (Join-Path $trial 'ayyubids-picker.png') $contract.native.portrait_observation
if ($closed.main -cne $contract.main -or $closed.scene_sha256 -cne $contract.scene.sha256 -or
    $closed.trial -cne $contract.native.trial -or $closed.arm -cne 'D' -or $closed.status -cne 'RESTORED' -or
    !$closed.expanded_restored -or !$closed.portrait_vacant -or $closed.exit_code -ne 0 -or @($closed.blockers).Count -or
    $observed.trial -cne $contract.native.trial -or $observed.arm -cne 'D' -or
    $observed.closure_sha256 -cne $contract.native.closure -or $process.pid -ne $contract.native.pid) {
    throw 'Trial D exact restored evidence required'
}
$view = $observed.observation
if ($view.caption -cne $contract.caption -or $view.portrait -cne 'ghulams_fits' -or $view.exit_code -ne 0) {
    throw 'Trial D portrait and caption must have passed'
}
foreach ($key in 'no_campaign','ayyubids_crest_and_heading','england_longbowmen','poland_piast_principalities','poland_hussars','rum_unchanged','almohad_unchanged') {
    if ($view[$key] -isnot [bool] -or !$view[$key]) { throw "Trial D control differs: $key" }
}
$mutex = [Threading.Mutex]::new($false,'Local\DLVA-Exclusive-Operator')
$locked = $false
$saveLocks = [Collections.Generic.List[IO.FileStream]]::new()
try {
    if ($Mode -ne 'Rehearse') {
        $locked = $mutex.WaitOne(0)
        if (!$locked) { throw 'Another operator owns DLVA' }
        Check-Closed
        Check-Witness
        $reverse = $Mode -eq 'Rollback'
        $p = Plan $mod $reverse $true
    }
    $report = [ordered]@{main=$contract.main; mode=$Mode; native_D_closure=$contract.native.closure;
      saves_verified=5; cache_vacancy_verified=60; paths=@($contract.mirrors.path) + $contract.portrait.path;
      scope='two expanded.txt mirrors and one local portrait'; result='PLAN_PASS'}
    if ($Mode -eq 'Rehearse') {
        $scratch = Join-Path $PSScriptRoot ('rehearsal-' + [guid]::NewGuid().ToString('N'))
        $files = @($contract.mirrors.path) + $contract.portrait.source
        $dirs = [Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
        foreach ($rel in ($files + 'data/menu/symbols')) {
            $full = Join-Path $scratch $rel
            $dir = if ($rel -ceq 'data/menu/symbols') { $full } else { Split-Path -Parent $full }
            while ($dir.StartsWith($scratch + [IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)) {
                $null = $dirs.Add($dir)
                $dir = Split-Path -Parent $dir
            }
        }
        $null = New-Item -ItemType Directory -Path $scratch
        foreach ($dir in ($dirs | Sort-Object Length)) { $null = New-Item -ItemType Directory -Path $dir }
        for ($i=0; $i -lt $contract.mirrors.Count; $i++) {
            $row = $contract.mirrors[$i]
            $source = Join-Path $trial "before-expanded-$i.txt"
            $null = Body $source $row.before
            [IO.File]::Copy($source,(Join-Path $scratch $row.path),$false)
        }
        $source = Join-Path $mod $contract.portrait.source
        $null = Body $source $contract.portrait
        [IO.File]::Copy($source,(Join-Path $scratch $contract.portrait.source),$false)
        $before = Plan $scratch $false $false
        Change $before $false
        $after = Plan $scratch $true $false
        Change $after $false
        $restored = Plan $scratch $false $false
        foreach ($e in $before.entries) { Match-Pin $e $e.before }
        if ($before.parentTime -ne $restored.parentTime) { throw 'Scratch parent timestamp differs' }
        $second = $before.entries[1]
        [IO.File]::WriteAllBytes($second.path,[byte[]]@(0))
        $refusal = $false
        try { $null = Plan $scratch $false $false } catch {
            if ($_.Exception.Message -cne 'File pin differs: expanded.txt') { throw }
            $refusal = $true
        }
        if (!$refusal -or (Item $before.folder)) { throw 'Wrong second mirror did not refuse' }
        Match-Pin $before.entries[0] $before.entries[0].before
        [IO.File]::WriteAllBytes($second.path,$second.before)
        $null = New-Item -ItemType Directory -Path $before.folder
        $refusal = $false
        try { $null = Plan $scratch $false $false } catch {
            if ($_.Exception.Message -cne 'Portrait folder is occupied') { throw }
            $refusal = $true
        }
        if (!$refusal -or (Item $before.portrait)) { throw 'Occupied folder did not refuse' }
        [IO.Directory]::Delete($before.folder,$false)
        $report['refusals'] = @('wrong_second_mirror','occupied_portrait_folder')
        foreach ($rel in $files) { [IO.File]::Delete((Join-Path $scratch $rel)) }
        foreach ($dir in ($dirs | Sort-Object Length -Descending)) { [IO.Directory]::Delete($dir,$false) }
        [IO.Directory]::Delete($scratch,$false)
        $report.saves_verified = 0
        $report.cache_vacancy_verified = 0
        $report['installed_guards'] = 'DEFERRED_TO_CLOSED_GAME_PLAN'
        $report.result = 'THREE_FILE_SCRATCH_FORWARD_AND_INVERSE_PASS'
        Emit 'REHEARSAL.json' $report
    } elseif ($Mode -in 'Apply','Rollback') {
        if ($Approval -cne 'AYYUBID-PICKER-PRODUCTION') { throw 'Coordinator approval phrase required' }
        foreach ($path in $closed.saves.Keys) { $saveLocks.Add([IO.File]::Open($path,'Open','Read','Read')) }
        Check-Witness
        if ($reverse) {
            $receipt = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'APPLY-RECEIPT.json') -Raw | ConvertFrom-Json -AsHashtable
            if ($receipt.result -cne 'APPLIED' -or $receipt.main -cne $contract.main -or
                $receipt.native_D_closure -cne $contract.native.closure -or
                (Json $receipt.portrait_identity) -cne (Json (Receipt-Portrait $p))) { throw 'Forward ownership receipt differs' }
        }
        Emit ($Mode.ToUpperInvariant() + '-JOURNAL.json') ([ordered]@{
            status='INTENT'; mode=$Mode; main=$contract.main; native_D_closure=$contract.native.closure;
            mirrors=$contract.mirrors; portrait=$contract.portrait; parent_written=$p.parentTime.ToString()
        })
        Change $p $true
        $null = Plan $mod (!$reverse) $true
        if ($reverse) { $report.result = 'ROLLED_BACK' } else {
            $report.result = 'APPLIED'
            $report['portrait_identity'] = Receipt-Portrait $p
        }
        Emit ($Mode.ToUpperInvariant() + '-RECEIPT.json') $report
    }
    $report | ConvertTo-Json -Depth 10
} finally {
    foreach ($f in $saveLocks) { $f.Dispose() }
    if ($locked) { $mutex.ReleaseMutex() }
    $mutex.Dispose()
}

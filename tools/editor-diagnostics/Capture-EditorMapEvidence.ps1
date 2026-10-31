# Read-only host bridge: no editor control, repair, cache removal or game launch.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$EvidenceDirectory,
    [string]$ModRoot='C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus-Lo-Vult-main',
    [int[]]$EditorPid=@(),
    [string]$RepairReceipt='C:\Users\ian_c\Documents\Codex\2026-10-30\task-2\editor-lfs-repair-20261031T123854Z\POST-REPAIR-VALIDATION.json'
)
$ErrorActionPreference='Stop'
$started=[DateTimeOffset]::UtcNow.ToString('o')
$modFull=[IO.Path]::GetFullPath($ModRoot).TrimEnd('\')
$outFull=[IO.Path]::GetFullPath($EvidenceDirectory).TrimEnd('\')
if(-not (Test-Path -LiteralPath $modFull -PathType Container)){throw 'Mod root does not exist'}
if(Test-Path -LiteralPath $outFull){throw 'Evidence directory already exists; no overwrite'}
foreach($forbidden in @($modFull,'C:\Program Files (x86)\Steam','C:\Modding','C:\Users\ian_c\Documents\DLVA')){
    if($outFull.Equals($forbidden,[StringComparison]::OrdinalIgnoreCase) -or $outFull.StartsWith($forbidden+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Evidence output overlaps a protected tree'}
}
if(-not (Test-Path -LiteralPath ([IO.Path]::GetDirectoryName($outFull)) -PathType Container)){throw 'Evidence parent must already exist'}
function AssetIdentity([string]$AssetPath){
    try{
        $first=Get-Item -LiteralPath $AssetPath
        $buffer=New-Object byte[] 160
        $stream=[IO.File]::Open($first.FullName,[IO.FileMode]::Open,[IO.FileAccess]::Read,([IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete))
        try{$count=$stream.Read($buffer,0,$buffer.Length)}finally{$stream.Dispose()}
        $hash=(Get-FileHash -LiteralPath $first.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
        $last=Get-Item -LiteralPath $first.FullName
        $pointer=[Text.Encoding]::ASCII.GetString($buffer,0,$count).StartsWith('version https://git-lfs.github.com/spec/v1')
        $row=[ordered]@{Path=$first.FullName;Bytes=$last.Length;Sha256=$hash;LastWriteUtc=$last.LastWriteTimeUtc.ToString('o');StableDuringRead=($first.Length -eq $last.Length -and $first.LastWriteTimeUtc -eq $last.LastWriteTimeUtc);IsLFSPointer=$pointer;Attributes=[string]$first.Attributes;LinkType=$first.LinkType;LinkTarget=$first.Target}
        if($first.Extension -ieq '.tga' -and $count -ge 18){
            $row['TgaHeader']=[ordered]@{ImageType=[int]$buffer[2];BitsPerPixel=[int]$buffer[16];Width=[BitConverter]::ToUInt16($buffer,12);Height=[BitConverter]::ToUInt16($buffer,14);Descriptor=[int]$buffer[17];HeaderIsImageEvidence=(-not $pointer)}
        }
        if($first.Extension -ieq '.hgt' -and $count -ge 8){$row['HgtHeader']=[ordered]@{Width=[BitConverter]::ToUInt32($buffer,0);Height=[BitConverter]::ToUInt32($buffer,4);HeaderIsImageEvidence=(-not $pointer)}}
        [pscustomobject]$row
    }catch{[pscustomobject]@{Path=$AssetPath;Error=$_.Exception.Message}}
}
$expected=@{
 'map_regions.tga'='ec1166297a0bfce02a06cc3ee2e87040a3c9e6274e8d7a2685f025664d23ec9c'
 'map_heights.tga'='9486277b38fcbd6165354ff7cc798658c4deea0d6c331c26d9948516dbac4c52'
 'map_heights.hgt'='b2db66a8062c38bfe1c5b47fac7d8c20b1b6ca5e41e243d85467189ca948b732'
}
$critical=@(foreach($name in $expected.Keys){
    $identity=AssetIdentity (Join-Path $modFull ('data\world\maps\base\'+$name))
    [ordered]@{ExpectedSha256=$expected[$name];MatchesRepairedEditionBytes=($identity.Sha256 -eq $expected[$name]);Current=$identity}
})
$mapRoot=Join-Path $modFull 'data\world\maps'
$mapFiles=@(Get-ChildItem -LiteralPath $mapRoot -Recurse -File -ErrorAction Stop)
$overrides=@($mapFiles|Where-Object{$expected.ContainsKey($_.Name) -and $_.DirectoryName -ine (Join-Path $mapRoot 'base')}|ForEach-Object{AssetIdentity $_.FullName})
$caches=@($mapFiles|Where-Object{$_.Extension -in @('.rwm','.cache')}|ForEach-Object{[ordered]@{Path=$_.FullName;Bytes=$_.Length;LastWriteUtc=$_.LastWriteTimeUtc.ToString('o');Notice='Metadata only; freshness/loading not established; not deleted'}})
$processes=@(Get-Process|Where-Object{($EditorPid -contains $_.Id) -or $_.ProcessName -match '(?i)campaign.?editor|RTW.*editor|M2TW.*editor' -or $_.MainWindowTitle -match '(?i)Campaign.?Editor'})
$editorRows=@();$configRows=@();$configRoots=@()
foreach($process in $processes){
    try{
        $cim=Get-CimInstance Win32_Process -Filter ('ProcessId='+$process.Id)
        $exe=$cim.ExecutablePath
        $argsText=[regex]::Replace([string]$cim.CommandLine,'(?i)(--?(?:password|secret|token)\s+)\S+','$1[REDACTED]')
        $exeInfo=$null
        if($exe){$exeInfo=AssetIdentity $exe;$configRoots+=[IO.Path]::GetDirectoryName($exe)}
        $editorRows+=[ordered]@{Pid=$process.Id;Name=$process.ProcessName;WindowTitle=$process.MainWindowTitle;Executable=$exeInfo;CommandLine=$argsText;UIControlled=$false}
        foreach($parent in @($env:APPDATA,$env:LOCALAPPDATA)){
            if($parent){$candidate=Join-Path $parent $process.ProcessName;if(Test-Path -LiteralPath $candidate -PathType Container){$configRoots+=$candidate}}
        }
    }catch{$editorRows+=[ordered]@{Pid=$process.Id;Error=$_.Exception.Message}}
}
foreach($root in @($configRoots|Sort-Object -Unique)){
    foreach($file in @(Get-ChildItem -LiteralPath $root -File -ErrorAction SilentlyContinue|Where-Object{$_.Extension -in @('.ini','.cfg','.config','.json','.xml','.settings') -and $_.Length -le 524288}|Select-Object -First 32)){
        try{
            $lines=@(Get-Content -LiteralPath $file.FullName|Where-Object{$_ -match '(?i)map|campaign|path|directory|folder|Ascendance|Deus|M2TW|Medieval|RTW' -and $_ -notmatch '(?i)password|secret|token|credential|api.?key' }|Select-Object -First 80|ForEach-Object{if($_.Length -gt 1000){$_.Substring(0,1000)}else{$_}})
            $configRows+=[ordered]@{Identity=(AssetIdentity $file.FullName);RelevantPathLines=$lines;Bound='Top-level named editor directories only; no broad AppData scan'}
        }catch{$configRows+=[ordered]@{Path=$file.FullName;Error=$_.Exception.Message}}
    }
}
$receiptIdentity=AssetIdentity $RepairReceipt
$buildPath=Join-Path $modFull 'CURRENT-BUILD.json'
$observedEdition=$null
try{
    $buildIdentity=AssetIdentity $buildPath
    $buildMetadata=Get-Content -LiteralPath $buildPath -Raw -Encoding utf8|ConvertFrom-Json
    if([string]::IsNullOrWhiteSpace([string]$buildMetadata.edition)){throw 'CURRENT-BUILD has no declared edition'}
    $observedEdition=$buildMetadata.edition
    $observedBuild=[ordered]@{Identity=$buildIdentity;DeclaredEdition=$observedEdition;DeclaredCheckpoint=$buildMetadata.checkpoint;Notice='Observed metadata declaration only; not proof of editor selection, loaded bytes or complete checkout parity'}
}catch{$observedBuild=[ordered]@{Path=$buildPath;Error=$_.Exception.Message}}

$mapDirectory=Get-Item -LiteralPath $mapRoot
$report=[ordered]@{
 SchemaVersion=2;StartedUtc=$started;CompletedUtc=[DateTimeOffset]::UtcNow.ToString('o');InspectedModRoot=$modFull
 PriorRepairReceipt=$receiptIdentity;PriorRepairReceiptMatchesDelegatedHash=($receiptIdentity.Sha256 -eq 'ef542e69b6ce42adfe7dea0dab2c8694db103602dc1203000825320a2568aea4')
 MapDirectoryIdentity=[ordered]@{Path=$mapDirectory.FullName;Attributes=[string]$mapDirectory.Attributes;LinkType=$mapDirectory.LinkType;LinkTarget=$mapDirectory.Target}
 BaseMapAssets=$critical;CampaignOrOtherMapOverrides=$overrides;ObservedEditorProcesses=$editorRows;EditorConfigPathEvidence=$configRows;MapCachesMetadata=$caches
 ActualUISelectedProjectBaseAndCampaign='NOT_OBSERVED; configuration/command-line hints are not proof of selected UI project'
 CurrentErrorResolvedPath='NOT_CAPTURED; requires existing current error or coordinated host UI inspection'
 ActualEditorReloadOutcome='NOT_RUN';SourceEditionUnderComparison=$observedEdition;ObservedBuildMetadata=$observedBuild
 NoEditorControl=$true;NoModSourceWrites=$true;NoCacheDeletion=$true;NoGameLaunch=$true
}
New-Item -ItemType Directory -Path $outFull|Out-Null
$reportPath=Join-Path $outFull 'EDITOR-PATH-EVIDENCE.json'
$report|ConvertTo-Json -Depth 12|Set-Content -LiteralPath $reportPath -Encoding utf8
[ordered]@{Report=$reportPath;Sha256=(Get-FileHash -LiteralPath $reportPath -Algorithm SHA256).Hash;EditorProcessCount=$editorRows.Count;BaseAssetComparisons=$critical;ActualEditorReloadOutcome='NOT_RUN'}|ConvertTo-Json -Depth 6

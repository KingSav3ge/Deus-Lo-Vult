#requires -Version 7.5
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
. (Join-Path $PSScriptRoot 'PairedAcceptance.ps1')
# Stub the earlier Windows-only capture and file-metadata witnesses. These tests
# exercise the new pair join without any game, actual receipt or local donor.
$script:records=@{}
$script:pins=@{}
function Json($Value) { $Value | ConvertTo-Json -Compress -Depth 14 }
function Read-Receipt([string]$Path,[string]$Sha) {
    $leaf=($Path -replace '\\','/' -replace '^pair/','')
    if (!$records.Contains($leaf) -or $pins[$leaf].sha256 -cne $Sha) {throw "No exact synthetic receipt: $leaf"}
    return $records[$leaf]
}
function Get-Pin([string]$Path){
    $leaf=($Path -replace '\\','/' -replace '^pair/','')
    return $pins[$leaf]
}
function Assert-Pin([string]$Path,[string]$Sha) {
    if ((Get-Pin $Path).sha256 -cne $Sha) {throw 'Synthetic log differs'}
}
function Confirm-ClosedA($Path,$Trial,$Sha,$Main,$Baseline){
    if($Trial -cne 'paired' -or $Sha -cne ('a'*64) -or $Main -cne 'main' -or $Baseline -cne 'baseline'){
        throw 'Prior A latch refused'
    }
    return [ordered]@{closure_sha256=('b'*64);observation_sha256=$Sha;evidence_sha256=('c'*64);pid=121}
}
function Read-MenuEvidence($Path,$Start,$End){
    if ($Path -notmatch 'B$' -or $Start -ge $End -or !$script:contemporaneous){throw 'Synthetic B screenshot mistimed'}
    return $script:image
}
function Assert-PortraitDirectory($Original,$Observed,[switch]$WithPortrait){
    if (!$WithPortrait -or $Original.entries -cne 'ayyubids.tga' -or $Observed.entries -cne 'ayyubids.tga,flanders.tga'){
        throw 'Synthetic sibling list differs'
    }
}
function Set-Receipt([string]$Path,[string]$Char,$Data,[datetime]$When) {
    $records[$Path]=$Data
    $pins[$Path]=@{sha256=($Char*64);writtenTicks=$When.Ticks}
}
function Expect-Refusal([string]$Cause,[string]$Message){
    try {$null=Confirm-PairedAcceptance 'pair' 'paired' $spec 'baseline' ('d'*64)}
    catch {
        if ($_.Exception.Message -notmatch $Message){throw "Unexpected refusal for $Cause. $($_.Exception.Message)"}
        "$Cause refused"
        return
    }
    throw "Expected refusal: $Cause"
}
$origin=[datetime]::new(2026,11,29,16,0,0,[DateTimeKind]::Utc)
$bStart=$origin.AddMinutes(2)
$bEnd=$bStart.AddMinutes(1)
$spec=@{main='main';caption=@{exact_value='Goedendag Milita'};
    portrait=@{bytes=213964;sha256=('2'*64)};destination='data/menu/symbols/fe_faction_units/flanders.tga'}
$script:image=[ordered]@{bytes=50;sha256=('3'*64);createdTicks=$bStart.AddSeconds(1).Ticks;writtenTicks=$bStart.AddSeconds(2).Ticks}
$script:contemporaneous=$true
$a=Confirm-ClosedA 'pair' 'paired' ('a'*64) 'main' 'baseline'
$b=[ordered]@{
    schema='dlva-flanders-picker/1';trial='paired';arm='B';main='main';before_sha256='baseline';status='RESTORED'
    restored_exact=$true;owned_window_seen=$true;exit_code=0;issues=@();pid=122;approved_a=$a
    start_utc=$bStart.ToString('o');exit_utc=$bEnd.ToString('o');evidence=$image
    log_sha256=('4'*64);process_sha256=('5'*64);owned_outputs_sha256=('6'*64)
}
$visual=[ordered]@{
    schema='dlva-flanders-production-visual/1';trial='paired';heading='Flanders - County of Flanders';caption='Goedendag Milita'
    portrait_fitted=$true;crest_and_heading_unchanged=$true;caption_unchanged=$true
    england_unchanged=$true;poland_unchanged=$true;ayyubids_unchanged=$true;portugal_unchanged=$true
    no_campaign_started=$true;no_save_used=$true;a_observation_sha256=('a'*64);a_closed_sha256=('b'*64)
    b_closed_sha256=('7'*64);b_pid=122;b_evidence_sha256=$image.sha256;b_intent_sha256=('8'*64)
    b_ownership_sha256=('9'*64)
}
$intent=@{path=$spec.destination;postimage=$spec.portrait;parent_before=@{entries='ayyubids.tga'}}
$own=@{created=$bStart.AddSeconds(-2).Ticks;staged_parent=@{entries='ayyubids.tga,flanders.tga'};
    pin=@{bytes=$spec.portrait.bytes;sha256=$spec.portrait.sha256;createdTicks=$bStart.AddSeconds(-2).Ticks;writtenTicks=$bStart.AddSeconds(-1).Ticks}}
$outputs=@{pid=122;start=$b.start_utc;exit=$b.exit_utc;small=@{'system.log.txt'=@{sha256=$b.log_sha256}}}
Set-Receipt 'PRODUCTION-VISUAL.json' d $visual ($bEnd.AddSeconds(2))
Set-Receipt 'A/CLOSED.json' b @{exit_utc=$origin.AddMinutes(1).ToString('o')} ($origin.AddSeconds(61))
Set-Receipt 'B/CLOSED.json' 7 $b ($bEnd.AddSeconds(1))
Set-Receipt 'B/PROCESS.json' 5 @{arm='B';pid=122;start_utc=$b.start_utc} $bStart
Set-Receipt 'B/OWNED-OUTPUTS.json' 6 $outputs $bEnd
Set-Receipt 'B/A-system.log.txt' 4 @{} $bEnd
Set-Receipt 'B/PORTRAIT-INTENT.json' 8 $intent ($bStart.AddSeconds(-3))
Set-Receipt 'B/PORTRAIT-OWNERSHIP.json' 9 $own ($bStart.AddSeconds(-1))
$known=Confirm-PairedAcceptance 'pair' 'paired' $spec 'baseline' ('d'*64)
if ($known.b_closed_sha256 -cne $visual.b_closed_sha256){throw 'Exact synthetic pair refused'}
$visual.portrait_fitted=$false
Expect-Refusal 'No visual acceptance' 'visual acceptance is incomplete'
$visual.portrait_fitted=$true
$visual.portugal_unchanged='true'
Expect-Refusal 'Portugal accepted as a string' 'visual acceptance is incomplete'
$visual.portugal_unchanged=$true
$b.status='HOLD'
Expect-Refusal 'B merely attempted' 'did not close and restore'
$b.status='RESTORED'
$b.before_sha256='different'
Expect-Refusal 'B receiver drift' 'exact receiver'
$b.before_sha256='baseline'
$records['A/CLOSED.json'].exit_utc=$bEnd.ToString('o')
Expect-Refusal 'B overlapping A' 'do not follow closed A in time'
$records['A/CLOSED.json'].exit_utc=$origin.AddMinutes(1).ToString('o')
$script:contemporaneous=$false
Expect-Refusal 'Late B screenshot' 'mistimed'
$script:contemporaneous=$true
$image.sha256='c'*64
Expect-Refusal 'Reused A screenshot' 'Different contemporaneous'
$image.sha256='3'*64
$outputs.pid=123
Expect-Refusal 'B receipts from someone else' 'child and owned log receipts differ'
$outputs.pid=122
$own.pin.sha256='0'*64
Expect-Refusal 'B staged the wrong body' 'not the exact candidate portrait'
$own.pin.sha256=$spec.portrait.sha256
$own.pin.writtenTicks=$bStart.AddSeconds(1).Ticks
Expect-Refusal 'Late stage' 'not the exact candidate portrait'
'PASS: 11 synthetic pair checks'

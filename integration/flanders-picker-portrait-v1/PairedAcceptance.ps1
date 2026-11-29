function Read-Receipt([string]$Path,[string]$Sha) {
    if ($Sha -cnotmatch '^[0-9a-f]{64}$') { throw 'Expected an exact lowercase receipt digest' }
    $pin=Get-Pin $Path
    if (!$pin -or $pin.bytes -le 0 -or $pin.bytes -gt 65536 -or $pin.sha256 -cne $Sha) {
        throw 'Receipt absent, unexpectedly large or changed'
    }
    Source-Text $Path $Sha | ConvertFrom-Json -AsHashtable -DateKind String
}

function Confirm-PairedAcceptance([string]$Pair,[string]$Trial,$Spec,[string]$Baseline,[string]$VisualSha) {
    $visualPath=Join-Path $Pair 'PRODUCTION-VISUAL.json'
    $visual=Read-Receipt $visualPath $VisualSha
    $flags=@('portrait_fitted','crest_and_heading_unchanged','caption_unchanged',
        'england_unchanged','poland_unchanged','ayyubids_unchanged','portugal_unchanged',
        'no_campaign_started','no_save_used')
    if ($visual.schema -cne 'dlva-flanders-production-visual/1' -or $visual.trial -cne $Trial -or
        $visual.heading -cne 'Flanders - County of Flanders' -or $visual.caption -cne $Spec.caption.exact_value -or
        @($flags | Where-Object { $visual[$_] -isnot [bool] -or !$visual[$_] }).Count) {
        throw 'Separate explicit production visual acceptance is incomplete'
    }
    $a=Confirm-ClosedA $Pair $Trial $visual.a_observation_sha256 $Spec.main $Baseline
    if ($a.closure_sha256 -cne $visual.a_closed_sha256) { throw 'Visual review identifies a different A' }
    $aClosed=Read-Receipt (Join-Path $Pair 'A/CLOSED.json') $a.closure_sha256
    $bDir=Join-Path $Pair 'B'
    $bPath=Join-Path $bDir 'CLOSED.json'
    $b=Read-Receipt $bPath $visual.b_closed_sha256
    if ($b.schema -cne 'dlva-flanders-picker/1' -or $b.trial -cne $Trial -or $b.arm -cne 'B' -or
        $b.main -cne $Spec.main -or $b.before_sha256 -cne $Baseline -or $b.status -cne 'RESTORED' -or
        $b.restored_exact -isnot [bool] -or !$b.restored_exact -or
        $b.owned_window_seen -isnot [bool] -or !$b.owned_window_seen -or
        $b.exit_code -ne 0 -or @($b.issues).Count -or $b.pid -le 0 -or $b.pid -ne $visual.b_pid -or
        (Json $b.approved_a) -cne (Json $a)) {
        throw 'B did not close and restore against the approved A and exact receiver'
    }
    $style=[Globalization.DateTimeStyles]::RoundtripKind
    $culture=[cultureinfo]::InvariantCulture
    $aEnd=[datetime]::Parse($aClosed.exit_utc,$culture,$style)
    $start=[datetime]::Parse($b.start_utc,$culture,$style)
    $end=[datetime]::Parse($b.exit_utc,$culture,$style)
    if ($aEnd.Kind -ne [DateTimeKind]::Utc -or $start -le $aEnd -or
        (Get-Pin $bPath).writtenTicks -le $end.Ticks -or
        (Get-Pin $visualPath).writtenTicks -lt (Get-Pin $bPath).writtenTicks) {
        throw 'B and separate visual review do not follow closed A in time'
    }
    $image=Read-MenuEvidence $bDir $start $end
    if ($image.sha256 -ceq $a.evidence_sha256 -or $image.sha256 -cne $visual.b_evidence_sha256 -or
        (Json $image) -cne (Json $b.evidence)) { throw 'Different contemporaneous B evidence is required' }
    $process=Read-Receipt (Join-Path $bDir 'PROCESS.json') $b.process_sha256
    $outputs=Read-Receipt (Join-Path $bDir 'OWNED-OUTPUTS.json') $b.owned_outputs_sha256
    $null=Assert-Pin (Join-Path $bDir 'A-system.log.txt') $b.log_sha256
    if ($process.arm -cne 'B' -or $process.pid -ne $b.pid -or $process.start_utc -cne $b.start_utc -or
        $outputs.pid -ne $b.pid -or $outputs.start -cne $b.start_utc -or $outputs.exit -cne $b.exit_utc -or
        $outputs.small['system.log.txt'].sha256 -cne $b.log_sha256) { throw 'B child and owned log receipts differ' }
    $intent=Read-Receipt (Join-Path $bDir 'PORTRAIT-INTENT.json') $visual.b_intent_sha256
    $owned=Read-Receipt (Join-Path $bDir 'PORTRAIT-OWNERSHIP.json') $visual.b_ownership_sha256
    if ($intent.path -cne $Spec.destination -or $intent.postimage.bytes -ne $Spec.portrait.bytes -or
        $intent.postimage.sha256 -cne $Spec.portrait.sha256 -or
        $owned.pin.bytes -ne $Spec.portrait.bytes -or $owned.pin.sha256 -cne $Spec.portrait.sha256 -or
        $owned.created -le 0 -or $owned.created -ne $owned.pin.createdTicks -or
        $owned.pin.createdTicks -gt $owned.pin.writtenTicks -or $owned.pin.writtenTicks -gt $start.Ticks) {
        throw 'B stage was not the exact candidate portrait'
    }
    Assert-PortraitDirectory $intent.parent_before $owned.staged_parent -WithPortrait
    [ordered]@{a_closed_sha256=$a.closure_sha256;a_observation_sha256=$visual.a_observation_sha256;
        b_closed_sha256=$visual.b_closed_sha256;b_evidence_sha256=$image.sha256;
        b_ownership_sha256=$visual.b_ownership_sha256;visual_sha256=$VisualSha}
}

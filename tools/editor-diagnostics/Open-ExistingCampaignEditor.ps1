# Validate source, then optionally open an explicitly selected existing editor.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$SourceRoot,
    [Parameter(Mandatory=$true)][string]$PythonExe,
    [Parameter(Mandatory=$true)][string]$EditorExe,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$ExpectedCommit,
    [switch]$Launch
)
$ErrorActionPreference = 'Stop'
foreach ($existing in @($SourceRoot, $PythonExe, $EditorExe)) {
    if (-not (Test-Path -LiteralPath $existing)) { throw "Missing selected path: $existing" }
}
$source = (Resolve-Path -LiteralPath $SourceRoot).Path
$editor = (Resolve-Path -LiteralPath $EditorExe).Path
& $PythonExe -B (Join-Path $source 'tools\preflight_editor_source.py') --root $source --expected-commit $ExpectedCommit
if ($LASTEXITCODE -ne 0) { throw 'Editor source preflight failed; editor was not launched.' }
$running = @(Get-CimInstance Win32_Process | Where-Object { $_.ExecutablePath -and $_.ExecutablePath -ieq $editor })
Write-Host ('Select data folder: ' + (Join-Path $source 'data'))
Write-Host 'Select campaign: Ascendance_Editing; click Load. Editor loading is separate from gameplay qualification.'
if ($running.Count -gt 0) {
    Write-Host 'The selected editor is already running. Preserve unsaved work and select the folder manually.'
} elseif ($Launch) {
    Start-Process -FilePath $editor -WorkingDirectory (Split-Path -Parent $editor)
} else {
    Write-Host 'Preflight completed. Add -Launch to open this existing editor without command-line arguments.'
}

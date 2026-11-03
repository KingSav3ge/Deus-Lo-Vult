param([switch]$Full)
$ErrorActionPreference='Stop'
# Full effective payload verification; no game launch, -Full retained for interface compatibility.
& 'C:\Users\ian_c\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' -B 'C:\Users\ian_c\Documents\Codex\2026-10-30\task-2\runtime-smoke-audit-20261101\map-scale85-20261101\qa\editor-r8-20261102\runtime-harness-plan\construct_r9_runtime.py' verify --token '17be6cb40a7642e084bc51f84b550437'
exit $LASTEXITCODE

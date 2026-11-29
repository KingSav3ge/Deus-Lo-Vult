"""Run the generated production provider loop and transaction against scratch files."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import production as prod

FIXTURE = r"""
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$baseSceneSha='__A__'
$bSceneSha='__B__'
$mod=$PSScriptRoot
$sceneRelative='data/world/maps/campaign/imperial_campaign/descr_strat.txt'
$scene=Join-Path $mod $sceneRelative
$game=$mod
$roots=@($mod)
$epoch=@{main=$ConfirmMain;portrait=$null;extra_mod=@{}}
$exe=Join-Path $mod 'scratch-exe'
$cfg=Join-Path $mod 'scratch-cfg'
$expected=@{
    exe=@(1,'__EXE_SHA__')
    profile=@(1,'__CFG_SHA__')
    mod=[ordered]@{
        $sceneRelative=@(536939,$baseSceneSha)
        'data/scratch-provider.txt'=@(4,'__OTHER_SHA__')
    }
    small=@{}
}
if (Test-Path -LiteralPath (Join-Path $mod 'pin-wrong-scene')) {
    $expected.mod[$sceneRelative]=@(536943,$bSceneSha)
}
if (Test-Path -LiteralPath (Join-Path $mod 'pin-missing-scene')) {
    $expected.mod.Remove($sceneRelative)
}
if (Test-Path -LiteralPath (Join-Path $mod 'pin-scene-alias')) {
    $expected.mod['data/world/maps/campaign/imperial_campaign/./descr_strat.txt']=@(536939,$baseSceneSha)
}
$cachePaths=@('fixture-cache')
$replay=Join-Path $SourceDir 'replay.py'
$py='Fixture-Python'
$book='unused'
function Get-SafeItem($Path) {Get-Item -LiteralPath $Path -ErrorAction SilentlyContinue}
function Get-Pin($Path) {
    $item=Get-Item -LiteralPath $Path
    [ordered]@{bytes=$item.Length;sha256=(Get-FileHash -LiteralPath $Path).Hash.ToLowerInvariant();
               createdTicks=$item.CreationTimeUtc.Ticks;writtenTicks=$item.LastWriteTimeUtc.Ticks}
}
function Assert-Pin($Path,$Sha) {
    $pin=Get-Pin $Path
    if ($pin.sha256 -cne $Sha) {throw "Scratch digest mismatch $Path"}
    $pin
}
function Exact-File($Path,$Pin) {
    $out=Assert-Pin $Path $Pin[1]
    if ($out.bytes -ne $Pin[0]) {throw 'Scratch size mismatch'}
    $out
}
function Source-Text($Path,$Sha) {
    $null=Assert-Pin $Path $Sha
    [IO.File]::ReadAllText($Path)
}
function Save-Receipt($Path,$Value) {
    $stream=[IO.File]::Open($Path,'CreateNew','Write','None')
    try {
        $bytes=[Text.Encoding]::UTF8.GetBytes(($Value | ConvertTo-Json -Depth 15 -Compress))
        $stream.Write($bytes)
    } finally {$stream.Dispose()}
}
function No-Game {
    if (Get-SafeItem (Join-Path $PSScriptRoot 'active')) {throw 'Scratch game busy'}
}
function Put-Exact($Path,[byte[]]$Body,$Expected,$Ticks) {
    No-Game
    $null=Assert-Pin $Path $Expected
    $before=Get-Pin $Path
    [IO.File]::WriteAllBytes($Path,$Body)
    [IO.File]::SetLastWriteTimeUtc($Path,[datetime]::new($Ticks,[DateTimeKind]::Utc))
    $after=Get-Pin $Path
    if ($after.createdTicks -ne $before.createdTicks) {throw 'Scratch inode changed'}
    $after
}
function No-Caches {
    if (Get-SafeItem (Join-Path $PSScriptRoot 'fixture-cache')) {throw 'Scratch cache busy'}
}
function Exact-Saves {
    $saves=[ordered]@{}
    for ($i=0;$i -lt 5;$i++) {
        $save=Join-Path $PSScriptRoot "fake-save-$i"
        $saves[$save]=Get-Pin $save
    }
    $saves
}
function Fixture-Python {
    $global:LASTEXITCODE=0
    if ($args[3] -ceq 'verify') {
        if ((Get-SafeItem (Join-Path $PSScriptRoot 'refuse-proof')) -or
            ((Get-SafeItem (Join-Path $PSScriptRoot 'refuse-after-write')) -and
             (Get-Pin $scene).sha256 -ceq $bSceneSha)) {
            $global:LASTEXITCODE=2
            return
        }
        [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'proven.json'))
        return
    }
    $output=$args[7]
    $inputFile=$args[3]
    if ($args -ccontains '--inverse') {
        $null=Exact-File $inputFile @(536943,$bSceneSha)
        [IO.File]::Copy((Join-Path $PSScriptRoot 'original'),$output,$false)
    } else {
        $null=Exact-File $inputFile @(536939,$baseSceneSha)
        [IO.File]::Copy((Join-Path $PSScriptRoot 'candidate'),$output,$false)
    }
}
"""


class OperatorTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory(dir=os.environ.get("ANGERS_TEST_WORK"))
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.source = Path(prod.__file__).parent
        self.native = Path(os.environ["ANGERS_TEST_INPUT"]) / "native"
        runner, _, epoch, _ = prod.materials(self.native, self.native)
        self.original = b"A" * 536939
        self.candidate = self.original[:41487] + b"TEST" + self.original[41487:]
        self.a, self.b = map(prod.digest, (self.original, self.candidate))
        self.scene = self.root / prod.SCENE
        self.scene.parent.mkdir(parents=True)
        self.scene.write_bytes(self.original)
        (self.root / "scratch-exe").write_bytes(b"x")
        (self.root / "scratch-cfg").write_bytes(b"c")
        self.provider = self.root / "data/scratch-provider.txt"
        self.provider.write_bytes(b"keep")
        self.hgt = self.root / prod.GROUND.replace("map_ground_types.tga", "map_heights.hgt")
        self.tga = self.hgt.with_suffix(".tga")
        self.hgt.parent.mkdir(parents=True)
        self.hgt.write_bytes(b"h")
        self.tga.write_bytes(b"t")
        os.utime(self.tga, (1700000000, 1700000000))
        os.utime(self.hgt, (1700000010, 1700000010))
        for name, data in (("original", self.original), ("candidate", self.candidate)):
            (self.root / name).write_bytes(data)
        self.saves = [self.root / f"fake-save-{i}" for i in range(5)]
        for i, save in enumerate(self.saves):
            save.write_bytes(bytes([i]))
        tail = (self.source / "operator.ps1.in").read_text()
        inputs = (prod.digest((self.source / "production.py").read_bytes()),
                  prod.digest((self.source / "replay.py").read_bytes()), tail, epoch)
        built = prod.make_operator(runner, *inputs).decode()
        self.generated = self.root / "generated.ps1"
        self.generated.write_text(built)
        self.script = self.root / "fixture.ps1"
        (self.root / "EPOCH.json").write_bytes((self.native / "EPOCH.json").read_bytes())
        baseline = self.call_script("""
$p = Split-Path -Parent $args[0]
$f = @((Get-Item -LiteralPath "$p/data/world/maps/campaign/imperial_campaign/descr_strat.txt"))
$f += @(Get-ChildItem -LiteralPath $p -Filter fake-save-*)
$s = [ordered]@{}
foreach($item in $f) {
  $m = @{bytes=$item.Length;sha256=(Get-FileHash -LiteralPath $item.FullName).Hash.ToLowerInvariant();
         createdTicks=$item.CreationTimeUtc.Ticks;writtenTicks=$item.LastWriteTimeUtc.Ticks}
  if ($item.Name -ceq 'descr_strat.txt') {$scene=$m} else {$s[$item.FullName]=$m}
}
$receipt=@{scene=$scene;saves=$s;small=@{}}
$receipt |ConvertTo-Json -Depth 10 -Compress | Set-Content -LiteralPath "$p/proven.json"
""")
        self.assertEqual(baseline.returncode, 0, baseline.stderr)
        proof = prod.decode((self.root / "proven.json").read_bytes())
        logic = built[built.index("function Current-Baseline("):built.index("$selectedEpoch=")]
        logic = prod.replace_once(logic, "639315279272892089", str(proof["scene"]["createdTicks"]))
        logic = prod.replace_once(logic, "639314721885133102", str(proof["scene"]["writtenTicks"]))
        fixture = (FIXTURE.replace("__A__", self.a).replace("__B__", self.b)
                   .replace("__EXE_SHA__", prod.digest(b"x")).replace("__CFG_SHA__", prod.digest(b"c"))
                   .replace("__OTHER_SHA__", prod.digest(b"keep")))
        tail = built[built.index("$selectedEpoch="):]
        for mutex in ("Local\\DLVA-SingleInstall-B94-DevonTrial", "Local\\DLVA-Exclusive-Operator"):
            tail = prod.replace_once(tail, mutex, f"{mutex}-scratch-{self.root.name}")
        self.script.write_text(built[:built.index("$ErrorActionPreference")] + fixture + logic + tail)

    def call_script(self, code):
        child = self.root / "caller.ps1"
        child.write_text(code)
        return subprocess.run([os.environ["ANGERS_PWSH"], "-NoLogo", "-NoProfile", "-File",
                               str(child), str(self.script)], capture_output=True, text=True)

    def invoke(self, mode, *args):
        return subprocess.run([os.environ["ANGERS_PWSH"], "-NoLogo", "-NoProfile", "-File",
                               str(self.script), "-Mode", mode, "-Transaction", "demo",
                               "-ConfirmMain", prod.BASE_MAIN, "-BaseNativeDir", str(self.native),
                               "-SourceDir", str(self.source), "-Approval", "unused",
                               "-ApprovalSha", "a" * 64, *args], capture_output=True, text=True)

    def test_full_scratch_transaction(self):
        p = self.invoke("Plan")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("READY_READ_ONLY", p.stdout)
        directory = self.root / "production-demo"
        self.assertFalse(directory.exists())
        denied = self.invoke("Apply")
        self.assertNotEqual(denied.returncode, 0)
        self.assertFalse(directory.exists())
        marker = self.root / "refuse-proof"
        marker.touch()
        denied = self.invoke("Apply", "-OperatorAuthorization", "ANGERS-PRODUCTION-APPLY")
        self.assertNotEqual(denied.returncode, 0)
        self.assertFalse(directory.exists())
        marker.unlink()
        accepted = self.invoke("Apply", "-OperatorAuthorization", "ANGERS-PRODUCTION-APPLY")
        self.assertEqual(accepted.returncode, 0, accepted.stderr)
        self.assertEqual(self.scene.read_bytes(), self.candidate)
        self.assertTrue((directory / "APPLIED.json").is_file())
        wrong = self.invoke("Rollback", "-OperatorAuthorization", "ANGERS-PRODUCTION-ROLLBACK",
                            "-IntentSha", "a" * 64)
        self.assertNotEqual(wrong.returncode, 0)
        self.assertEqual(self.scene.read_bytes(), self.candidate)
        sha = prod.digest((directory / "INTENT.json").read_bytes())
        p = self.invoke("Rollback", "-OperatorAuthorization", "ANGERS-PRODUCTION-ROLLBACK",
                        "-IntentSha", sha)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(self.scene.read_bytes(), self.original)
        self.assertTrue((directory / "ROLLED-BACK.json").is_file())
        self.assertEqual([s.read_bytes() for s in self.saves], [bytes([i]) for i in range(5)])

    def test_provider_manifest_and_candidate_refusals(self):
        scenarios = [
            ("pin-wrong-scene", "does not pin the exact original"),
            ("pin-missing-scene", "provider is missing"),
            ("pin-scene-alias", "duplicated or noncanonical"),
        ]
        for name, reason in scenarios:
            with self.subTest(name=name):
                marker = self.root / name
                marker.touch()
                try:
                    p = self.invoke("Plan")
                    self.assertNotEqual(p.returncode, 0)
                    self.assertIn(reason, p.stderr)
                finally:
                    marker.unlink()
        self.provider.write_bytes(b"oops")
        p = self.invoke("Plan")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("scratch-provider.txt", p.stderr)
        self.assertEqual(self.scene.read_bytes(), self.original)

    def test_post_write_hold_requires_owned_journal_to_recover(self):
        marker = self.root / "refuse-after-write"
        marker.touch()
        rejected = self.invoke("Apply", "-OperatorAuthorization", "ANGERS-PRODUCTION-APPLY")
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("Matched root-approved native evidence did not qualify", rejected.stderr)
        journal = self.root / "production-demo"
        self.assertTrue((journal / "INTENT.json").is_file())
        self.assertFalse((journal / "APPLIED.json").exists())
        self.assertEqual(self.scene.read_bytes(), self.candidate)
        intent = prod.digest((journal / "INTENT.json").read_bytes())
        args = ["-OperatorAuthorization", "ANGERS-PRODUCTION-ROLLBACK", "-IntentSha", intent]
        marker.unlink()
        self.provider.write_bytes(b"oops")
        blocked = self.invoke("Rollback", *args)
        self.assertNotEqual(blocked.returncode, 0)
        self.assertIn("scratch-provider.txt", blocked.stderr)
        self.assertEqual(self.scene.read_bytes(), self.candidate)
        self.provider.write_bytes(b"keep")
        recovered = self.invoke("Rollback", *args)
        self.assertEqual(recovered.returncode, 0, recovered.stderr)
        self.assertEqual(self.scene.read_bytes(), self.original)
        self.assertEqual(self.provider.read_bytes(), b"keep")
        self.assertTrue((journal / "ROLLED-BACK.json").is_file())
        verify = self.invoke("Plan")
        self.assertEqual(verify.returncode, 0, verify.stderr)

    def test_generated_script_parse(self):
        p = self.call_script("""
$p = Join-Path (Split-Path -Parent $args[0]) 'generated.ps1'
$t=$null; $e=$null
$null=[System.Management.Automation.Language.Parser]::ParseFile($p,[ref]$t,[ref]$e)
if ($e.Count) {throw ($e | Out-String)}
""")
        self.assertEqual(p.returncode, 0, p.stderr)

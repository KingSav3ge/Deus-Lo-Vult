"""Verify closed Angers evidence and generate a no-launch production operator."""

import argparse
import hashlib
import json
from pathlib import Path
import re

BASE_MAIN = "0a798c6dd3cd02a09628bf561660d45a5d9a610c"
BASE_EPOCH = "e9466c95cf72b08258150475ed3d80945dd603333abefd6cfe5cd9b3778e6795"
BASE_RUNNER = "8667fe82b2e4c8e2e713935b08ab32e40926c5f30e5369a2419b6e73a54e1f57"
BASE_REVIEW = "5be6f83c6f0a8a18cdf140ebc87eda625be65fdead1191695ca01f41f6611e9d"
NATIVE_REPLAY = "b8c75fabe177796edf606c60fb8932cf72d43971b3d2994d70d34197e4e95d0a"
BASE_A = "016f5eff4523d49223216ee5ae5e4078d58460f2c0b89f503774b6031bf820d6"
BASE_A_CLOSED = "160864c519a65befb72a7e751489b22842160106498a1453ae3a783e9cfe413f"
BASE_CACHE = "6d7326a989874be58ecb1b60ab4d3a32f8e9d9c04740023395386b35ec3cf38e"
CAUX_LEDGER = "770c6c764c3938e935b08a61d4adf0566768e09bd82988a5d46654d615548c57"
GROUND = "data/world/maps/base/map_ground_types.tga"
SCENE = "data/world/maps/campaign/imperial_campaign/descr_strat.txt"
BASE_SCENE = "1523cc952bf984996dd92a6285cad085c5f28c8b5c5dcced4a4f0b97e9af486e"
B_SCENE = "c30245cf54e2e5cde545fb8968a94c446242f7eb88733937ebe436548a5544f6"


def need(predicate, message):
    if not predicate:
        raise ValueError(message)


def digest(body):
    return hashlib.sha256(body).hexdigest()


def hexpin(value, length=64):
    return isinstance(value, str) and re.fullmatch(f"[0-9a-f]{{{length}}}", value)


def exact(path, sha):
    need(hexpin(sha), f"Missing digest for {path.name}")
    body = path.read_bytes()
    need(digest(body) == sha, f"{path.name} digest differs")
    return body


def decode(body):
    def unique(pairs):
        result = dict(pairs)
        need(len(result) == len(pairs), "Duplicate receipt field")
        return result

    return json.loads(body.decode("utf-8-sig"), object_pairs_hook=unique)


def encode(value):
    return (json.dumps(value, indent=2, ensure_ascii=True) + "\n").encode()


def replace_once(body, old, new):
    need(body.count(old) == 1, "Native guard source anchor differs")
    return body.replace(old, new)


def validate_caux(root, seal_path, seal_sha):
    seal = decode(exact(seal_path, seal_sha))
    need(seal["schema"] == "dlva-caux-angers-rebind/1" and
         seal["decision"] == "INDEPENDENT_PRODUCTION_READBACK_ACCEPTED",
         "Caux comparison alone cannot admit a successor")
    need(seal["parent"] == BASE_MAIN and hexpin(seal["main"], 40)
         and seal["main"] != BASE_MAIN, "Caux Main lineage differs")
    need(seal["only_installed_change"] == GROUND and seal["words"] == 4
         and seal["other_receiver_pins_unchanged"] is True,
         "Caux did not preserve the Angers receiver")
    old, new = seal["ground_before"], seal["ground_after"]
    need(len(old) == len(new) == 2 and type(old[0]) is type(new[0]) is int and old[0] > 0
         and old[0] == new[0] and all(hexpin(p[1]) for p in (old, new))
         and old != new, "Caux ground pins differ")
    need(seal["cache_before"] == [388194735, BASE_CACHE]
         and type(seal["cache_after"][0]) is int and seal["cache_after"][0] > 0
         and len(seal["cache_after"]) == 2 and hexpin(seal["cache_after"][1])
         and seal["cache_after"][1] != BASE_CACHE, "Caux compiled cache lacks its own pin")
    need(seal["scene_sha256"] == BASE_SCENE, "Caux changed the Angers scene")
    ledger = decode(exact(root / "CAUX-CANDIDATE.json", CAUX_LEDGER))
    ground = ledger["input_pins"][GROUND]
    need(old == [ground["bytes"], ground["sha256"]], "Caux candidate preimage differs")
    for name, field in (("CAUX-SOURCE.json", "source_review_sha256"),
                        ("CAUX-INSTALL.json", "install_receipt_sha256"),
                        ("CAUX-CACHE.json", "compiled_receipt_sha256")):
        body = decode(exact(root / name, seal[field]))
        need(isinstance(body, dict) and body, f"Missing {name} evidence")
    return seal


def base_files(root):
    return (exact(root / "Invoke-Angers.ps1", BASE_RUNNER).decode(),
            decode(exact(root / "EPOCH.json", BASE_EPOCH)),
            exact(root / "review.py", BASE_REVIEW).decode())


def rebound(base, seal, seal_sha):
    native, epoch, review = base
    new_epoch = encode(dict(epoch, main=seal["main"], caux_rebind=seal_sha))
    review = replace_once(review, BASE_CACHE, seal["cache_after"][1])
    review = replace_once(review, "388194735", str(seal["cache_after"][0]))
    native = replace_once(native, BASE_REVIEW, digest(review.encode()))
    native = replace_once(native, BASE_EPOCH, digest(new_epoch))
    after_receiver = "$known = Source-Text"
    receiver_guard = (
        f"$cauxGround='{GROUND}'\n"
        f"if ($expected.mod[$cauxGround][0] -ne {seal['ground_before'][0]} -or "
        f"$expected.mod[$cauxGround][1] -cne '{seal['ground_before'][1]}' -or "
        f"$expected.cache[0] -ne 388194735 -or $expected.cache[1] -cne '{BASE_CACHE}') "
        "{throw 'Caux original receiver pins differ'}\n"
        f"$expected.mod[$cauxGround]=@({seal['ground_after'][0]},'{seal['ground_after'][1]}')\n"
        f"$expected.cache=@({seal['cache_after'][0]},'{seal['cache_after'][1]}')\n"
    )
    native = replace_once(native, after_receiver, receiver_guard + after_receiver)
    native = replace_once(native, "main=$epoch.main;arm=$Arm;profile=",
                          f"receiver_epoch='{digest(new_epoch)}';main=$epoch.main;arm=$Arm;profile=")
    native = replace_once(native, "main=$epoch.main;arm=$Arm;status=", 
                          f"receiver_epoch='{digest(new_epoch)}';main=$epoch.main;arm=$Arm;status=")
    return native, new_epoch, review


def materials(base_dir, native_dir, seal_sha=None):
    base = base_files(base_dir)
    if seal_sha is None:
        need(base_dir.resolve() == native_dir.resolve(), "Expected original Angers packet")
        runner, epoch, review = base
        epoch = encode(epoch)
        need(digest(epoch) == BASE_EPOCH, "Native epoch serialization differs")
    else:
        seal = validate_caux(native_dir, native_dir / "CAUX-REBIND.json", seal_sha)
        runner, epoch, review = rebound(base, seal, seal_sha)
        need(exact(native_dir / "Invoke-Angers.ps1", digest(runner.encode())) == runner.encode()
             and exact(native_dir / "EPOCH.json", digest(epoch)) == epoch
             and exact(native_dir / "review.py", digest(review.encode())) == review.encode(),
             "Generated Caux receiver differs")
    return runner, decode(epoch), digest(epoch), review


def validate_pair(root, epoch, epoch_sha, reviewer, approval_path, approval_sha, observed_main):
    approval = decode(exact(approval_path, approval_sha))
    need(approval["schema"] == "dlva-angers-production-approval/1"
         and approval["decision"] == "ACCEPT_MATCHED_ANGERS_B"
         and approval["both_panels_reviewed"] is True
         and approval["london_control_unchanged"] is True, "Explicit root visual approval required")
    need(approval["main"] == epoch["main"] == observed_main and
         approval["epoch_sha256"] == epoch_sha, "Approval or current Main has a different epoch")
    dirs = [root / approval[k] for k in ("a_dir", "b_dir")]
    for directory, arm in zip(dirs, ("A", "B")):
        need(re.fullmatch(fr"run-{arm}-[a-z0-9][a-z0-9-]{{0,31}}", directory.name)
             and directory.parent == root and directory.resolve() == directory.absolute(),
             "Expected dedicated, regular Angers run directory")
    a_sha, b_sha = (approval[k] for k in ("a_operator_sha256", "b_operator_sha256"))
    if observed_main == BASE_MAIN:
        need(a_sha == BASE_A and approval["a_closure_sha256"] == BASE_A_CLOSED
             and dirs[0].name == "run-A-angers1601", "Expected exact accepted Angers A")
    else:
        need(a_sha != BASE_A and observed_main != BASE_MAIN, "Old A cannot cross the Caux epoch")
    # Use the exact native reviewer for roster, process, cold cache, logs and images.
    check = {"__name__": "angers_review"}
    exec(compile(reviewer, "review.py", "exec"), check)
    a, b = [check["review"](directory / "OPERATOR.json", sha, observed_main, arm)
            for directory, sha, arm in zip(dirs, (a_sha, b_sha), ("A", "B"))]
    need(a[3] < b[2] and a[0]["unit_scale"] == b[0]["unit_scale"]
         and isinstance(a[0]["unit_scale"], str) and a[0]["unit_scale"].strip(),
         "The accepted pair differs in order or scale")
    need(a[1]["approved_a"] in (None, "") and b[1]["approved_a"] == a_sha,
         "B closure does not bind the exact A")
    intent = []
    for done, directory, arm in zip((a, b), dirs, ("A", "B")):
        witness, closure = done[:2]
        name = arm.lower()
        need(witness["closure_sha256"] == approval[f"{name}_closure_sha256"],
             "Approval has a different closure")
        run_intent = decode(exact(directory / "INTENT.json", approval[f"{name}_intent_sha256"]))
        need(run_intent["main"] == observed_main and run_intent["arm"] == arm
             and run_intent["candidate"] == (BASE_SCENE if arm == "A" else B_SCENE)
             and run_intent["approved_a"] == closure["approved_a"]
             and run_intent["owned_cache_before_absent"] is True,
             "Opening intent differs")
        if observed_main != BASE_MAIN:
            need(closure["receiver_epoch"] == run_intent["receiver_epoch"] == epoch_sha,
                 "Native receipts lack the new Caux receiver binding")
        intent.append(run_intent)
    need(intent[0]["profile"] == intent[1]["profile"]
         and intent[0]["before"] == intent[1]["before"]
         and intent[1]["before"]["scene"]["sha256"] == BASE_SCENE
         and len(intent[1]["before"]["saves"]) == 5,
         "A and B have different receiver snapshots")
    return intent[1]["before"]


def newfile(path, body):
    with path.open("xb") as handle:
        handle.write(body)


def make_operator(native, driver_sha, source_sha, tail, epoch_sha):
    start = native.index("$ErrorActionPreference = 'Stop'")
    prefix = native[start:native.index("function Trial-Check {")]
    mode_start = prefix.index("if (($Mode -eq 'Run')")
    mode_end = prefix.index("$work = ", mode_start)
    prefix = prefix[:mode_start] + prefix[mode_end:]
    pref_start = prefix.index("$d = Source-Ast")
    pref_end = prefix.index("$expected = Source-Text", pref_start)
    prefix = prefix[:pref_start] + prefix[pref_end:]
    dep_start = prefix.index("'Inventory','Get-SavePaths',")
    dep_end = prefix.index("'))", dep_start) + 1
    prefix = prefix[:dep_start] + "'Inventory','Get-SavePaths'" + prefix[dep_end:]
    prefix = replace_once(prefix, "if ($Mode -eq 'Run' -and $ConfirmMain -cne $epoch.main)",
                          "if ($ConfirmMain -cne $epoch.main)")
    prefix = replace_once(prefix, "function Current-Baseline {", "function Current-Baseline([switch]$Installed) {")
    original_loop = ("    foreach($relative in $expected.mod.Keys) { "
                     "$null=Exact-File (Join-Path $mod $relative) $expected.mod[$relative] }")
    scene_aware_loop = """    $sceneRelative = '__SCENE__'
    $scenePath = [IO.Path]::GetFullPath($scene)
    $sceneCount = 0
    foreach($relative in $expected.mod.Keys) {
        $providerPath = [IO.Path]::GetFullPath((Join-Path $mod $relative))
        $providerPin = $expected.mod[$relative]
        if ($providerPath -ieq $scenePath) {
            $sceneCount++
            if ($relative -cne $sceneRelative -or $sceneCount -ne 1) {
                throw 'Receiver scene provider is duplicated or noncanonical'
            }
            if ($providerPin.Count -ne 2 -or $providerPin[0] -ne 536939 -or
                $providerPin[1] -cne $baseSceneSha) {
                throw 'Receiver scene provider does not pin the exact original'
            }
            if ($Installed) { $providerPin = @(536943,$bSceneSha) }
        }
        $null=Exact-File $providerPath $providerPin
    }
    if ($sceneCount -ne 1) { throw 'Receiver scene provider is missing' }""".replace("__SCENE__", SCENE)
    prefix = replace_once(prefix, original_loop, scene_aware_loop)
    prefix = replace_once(prefix, "$scenePin = Exact-File $scene @(536939,$baseSceneSha)",
                          "$scenePin = if ($Installed) {Exact-File $scene @(536943,$bSceneSha)} "
                          "else {Exact-File $scene @(536939,$baseSceneSha)}")
    prefix = replace_once(prefix, "$replay = Join-Path $PSScriptRoot 'replay.py'",
                          "$replay = Join-Path $sourceDir 'replay.py'")
    return (tail.split("# RECEIVER GUARDS\n")[0] + prefix +
            tail.split("# RECEIVER GUARDS\n")[1].replace("__DRIVER_SHA__", driver_sha)
            .replace("__SOURCE_SHA__", source_sha).replace("__EPOCH_SHA__", epoch_sha)).encode()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=("bind-caux", "build", "verify"))
    cli.add_argument("--base-dir", required=True, type=Path)
    cli.add_argument("--native-dir", required=True, type=Path)
    cli.add_argument("--caux-sha")
    cli.add_argument("--approval", type=Path)
    cli.add_argument("--approval-sha")
    cli.add_argument("--main")
    cli.add_argument("--mod-root", type=Path)
    cli.add_argument("--provider-book", type=Path)
    args = cli.parse_args()
    here = Path(__file__).resolve().parent
    try:
        if args.command == "bind-caux":
            need(args.base_dir.resolve() != args.native_dir.resolve(), "Use a new Caux evidence folder")
            seal = validate_caux(args.native_dir, args.native_dir / "CAUX-REBIND.json", args.caux_sha)
            runner, epoch, review = rebound(base_files(args.base_dir), seal, args.caux_sha)
            native_replay = exact(args.base_dir / "replay.py", NATIVE_REPLAY)
            for name, data in [("Invoke-Angers.ps1", runner.encode()), ("EPOCH.json", epoch),
                               ("review.py", review.encode()), ("replay.py", native_replay)]:
                newfile(args.native_dir / name, data)
            print(digest(epoch))
            return
        native, epoch, epoch_sha, reviewer = materials(args.base_dir, args.native_dir, args.caux_sha)
        if args.command == "build":
            result = make_operator(native, digest(Path(__file__).read_bytes()),
                                   digest((here / "replay.py").read_bytes()),
                                   (here / "operator.ps1.in").read_text(), epoch_sha)
            newfile(args.native_dir / "Invoke-AngersProduction-v2.ps1", result)
            print(digest(result))
            return
        result = validate_pair(args.native_dir.resolve(), epoch, epoch_sha, reviewer,
                               args.approval, args.approval_sha, args.main)
        need(bool(args.mod_root) == bool(args.provider_book), "Supply both provider inputs")
        if args.mod_root:
            local = {"__name__": "angers_native_replay"}
            body = exact(args.base_dir / "replay.py", NATIVE_REPLAY)
            exec(compile(body, "native_replay.py", "exec"), local)
            need(local["verify_providers"](args.mod_root, args.provider_book) == 46,
                 "Mod-local providers differ")
        print(json.dumps(result))
    except (OSError, KeyError, TypeError, ValueError, IndexError, AttributeError) as error:
        cli.exit(2, f"HOLD: {error}\n")


if __name__ == "__main__":
    main()

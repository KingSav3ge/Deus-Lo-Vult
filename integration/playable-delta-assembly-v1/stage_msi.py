"""Build or verify the seven-file offline overlay from an isolated MSI snapshot."""

import argparse
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
from zipfile import ZipFile

import assemble as a


ASSETS_ZIP = {"bytes": 5959, "sha256": "9485207a3f71cae68d523343e7eec06300895d53175a1b0bf8855e91a816cf73"}
ACCEPTANCE_PIN = {"bytes": 10016, "sha256": "3ac456406fe30aede86467e79f3470e208c7c5c710fd394b4d483a6cccb081a2"}
RECIPES = {
    "campaigns/GARRISONS.json": a.GARRISONS_CONTRACT,
    "campaigns/stage.py": {"bytes": 4078, "sha256": "1f4e3a1c91276eeb62111252eb0f0184b8d2b74f239b5e2301fc71113b06ebf2"},
    "systems/guild_credit.py": {"bytes": 4500, "sha256": "05426fd641c4e7031d15d77a1b4eec411b3eb9c611602026d554b5d40e7a90d3"},
    "map/stage_yonne.py": {"bytes": 4075, "sha256": "225c0572a36ec66ac105247d538006e86acbc13add82728efff09d199e2e22a0"},
    "map/scan_interior.py": {"bytes": 7314, "sha256": "ee4976fe543fc7e8e2157b7ce6bf56b986758d15ca9c751b8435960bd58a295e"},
    "map/ashdown_pilot.py": {"bytes": 10466, "sha256": "89b4f5615b298a164bd6e6f99409a585ffb54b0cbc57247dcd8f061b52dd6e5e"},
    "campaigns/names_check.py.txt": a.NAMES_CHECKER,
}


def put(root, relative, raw):
    path = root.joinpath(*a.rel(relative).parts)
    path.parent.mkdir(parents=True, exist_ok=True)
    a.directory(path.parent)
    with path.open("xb") as stream:
        stream.write(raw)
    return {"path": relative, "pin": a.pin(raw)}


def asset_files(raw):
    from io import BytesIO

    a.require(a.pin(raw) == ASSETS_ZIP, "Wrong original FE48 archive")
    with ZipFile(BytesIO(raw)) as archive:
        expected = {"TRIAL-DELTA.json", *("payload/" + path for path in a.FE48_TARGETS)}
        members = archive.namelist()
        a.require(set(members) == expected and len(members) == len(expected), "FE48 archive inventory differs")
        assets = {}
        for path, expected_pin in a.FE48_TARGETS.items():
            asset = archive.read("payload/" + path)
            a.require(a.pin(asset) == expected_pin, f"FE48 body differs: {path}")
            assets[path] = asset
    return assets


def run_recipe(scratch, relative, *args):
    recipe = a.target(scratch, relative)
    result = subprocess.run([sys.executable, "-E", "-s", "-B", str(recipe), *map(str, args)],
                            cwd=scratch, capture_output=True, text=True)
    a.require(result.returncode == 0, f"{relative} refused: {(result.stderr or result.stdout).strip()}")
    return result.stdout


def prepare_payloads(base, local_map, recipes, scratch, raw_names, raw_assets, acceptance):
    for path, expected in RECIPES.items():
        put(scratch, path, a.read(a.target(recipes, path), expected))
    checker = {"path": "campaigns/names_check.py.txt", "pin": a.NAMES_CHECKER}
    a.require(a.pin(raw_names)["sha256"] == a.NAMES_RESULT_SHA256, "Wrong original MSI names receipt")
    evidence = {"checker": checker, "result": put(scratch, "receipts/scoped-names.json", raw_names)}
    controls = {"path": "campaigns/GARRISONS.json", "pin": a.GARRISONS_CONTRACT}
    a.guard_campaign_controls(scratch, controls, local_map, evidence)
    expected_preimages = {a.SCENE: a.SCENE_AFTER, a.GUILD: a.GUILD_BEFORE, a.HEIGHT: a.HEIGHT_BEFORE,
                          a.AUDIO: a.AUDIO_AFTER, **a.ALPHA10_TABLES}
    a.require(all(local_map.get(path) == pin for path, pin in expected_preimages.items()),
              "The exact installed scene, guild, HGT, audio or Wasteland preimage differs")
    a.require(not (local_map.keys() & a.FE48_TARGETS.keys()), "FE48 targets must be absent on the isolated baseline")
    assets = asset_files(raw_assets)
    (scratch/"outputs").mkdir()
    scene_file = scratch/"outputs/garrisons.txt"
    guild_file = scratch/"outputs/guilds.txt"
    map_file = scratch/"yonne-hgt-4808-2120/map_heights.hgt"
    scene, guild, maps = a.target(base, a.SCENE), a.target(base, a.GUILD), a.target(base, a.HEIGHT).parent
    run_recipe(scratch, "campaigns/stage.py", "forward", scene, scene_file)
    run_recipe(scratch, "campaigns/stage.py", "rollback", scene_file, scratch/"outputs/scene-inverse.txt")
    a.read(scratch/"outputs/scene-inverse.txt", a.SCENE_AFTER, content=False)
    run_recipe(scratch, "systems/guild_credit.py", "forward", "--input", guild, "--output-new", guild_file)
    run_recipe(scratch, "systems/guild_credit.py", "reverse", "--input", guild_file,
               "--output-new", scratch/"outputs/guild-inverse.txt")
    a.read(scratch/"outputs/guild-inverse.txt", a.GUILD_BEFORE, content=False)
    run_recipe(scratch, "map/stage_yonne.py", "--base", maps, "--stage-root", scratch)
    counts = (("Campaigns", a.SCENE, a.SCENE_AFTER, a.GARRISONS_AFTER, scene_file),
              ("Systems", a.GUILD, a.GUILD_BEFORE, a.GUILD_AFTER, guild_file),
              ("Map", a.HEIGHT, a.HEIGHT_BEFORE, a.HEIGHT_AFTER, map_file))
    lanes = {}
    for lane in sorted(a.LANES):
        receipt = put(scratch, f"receipts/{lane}.json",
                      a.json_bytes({"lane": lane, "integrated_acceptance_manifest": acceptance}))
        lanes[lane] = {"receipt": receipt, "changes": []}
    lanes["Campaigns"].update(scene_controls=controls, name_bindings=evidence)
    for lane, target, before, after, payload in counts:
        a.read(payload, after, content=False)
        name = payload.relative_to(scratch).as_posix()
        lanes[lane]["changes"].append({"target": target, "before": before, "after": after,
                                       "payload": {"path": name, "pin": after}})
    for target, body in assets.items():
        payload = put(scratch, "assets/" + target, body)
        lanes["Assets"]["changes"].append({"target": target, "before": None,
                                          "after": a.FE48_TARGETS[target], "payload": payload})
    return lanes


def cold_map(local_map):
    a.require(not any(a.rel(path).suffix.casefold() == ".rwm" for path in local_map),
              "Use a cold baseline snapshot without compiled map caches")
    return local_map


def record_snapshot(base, out):
    def failed(error):
        raise error

    mapping = {}
    for folder, dirs, files in os.walk(base, onerror=failed):
        folder = Path(folder)
        for name in dirs:
            path = folder/name
            a.check_node(path, path.lstat(), stat.S_ISDIR)
        for name in files:
            path = folder/name
            relative = path.relative_to(base).as_posix()
            mapping[relative] = a.read(path, content=False)
    raw = a.json_bytes(mapping)
    identity = a.pin(raw)
    cold_map(a.check_basemap(raw, identity["sha256"]))
    with out.open("xb") as stream:
        stream.write(raw)
    a.read(out, identity, content=False)
    return {"status": "PASS_SNAPSHOT_OBSERVATION", "files": len(mapping), "file_map": identity}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    for mode in ("snapshot", "stage", "verify"):
        selected = modes.add_parser(mode)
        for name in ("base", "out"):
            selected.add_argument("--" + name, type=Path, required=True)
        if mode != "snapshot":
            for name in ("base-map", "name-result", "assets"):
                selected.add_argument("--" + name, type=Path, required=True)
            selected.add_argument("--base-map-sha256", required=True)
    args = parser.parse_args()
    try:
        base = a.directory(args.base)
        toolkit = a.directory(Path(__file__).absolute().parent)
        out = Path(os.path.abspath(args.out))
        a.directory(out.parent)
        a.disjoint(base, toolkit, out)
        if args.mode == "snapshot":
            print(json.dumps(record_snapshot(base, out), sort_keys=True))
            return 0
        recipes = a.directory(toolkit/"recipes")
        if args.mode == "stage":
            a.require(not os.path.lexists(out), "Fresh overlay required")
        else:
            a.directory(out)
        local_map = cold_map(a.check_basemap(a.read(Path(os.path.abspath(args.base_map))), args.base_map_sha256))
        a.inventory(base, local_map)
        raw_names = a.read(Path(os.path.abspath(args.name_result)))
        raw_assets = a.read(Path(os.path.abspath(args.assets)), ASSETS_ZIP)
        a.read(toolkit/"ACCEPTANCE.json", ACCEPTANCE_PIN)
        with tempfile.TemporaryDirectory(prefix="dlva-overlay-inputs-", dir=out.parent) as sandbox:
            scratch = a.directory(sandbox)
            a.disjoint(base, toolkit, scratch, out)
            lanes = prepare_payloads(base, local_map, recipes, scratch, raw_names, raw_assets, ACCEPTANCE_PIN)
            plan = {"schema": a.SCHEMA, "authoring": a.AUTHORING, "base_map_sha256": args.base_map_sha256,
                    "audio": {"path": a.AUDIO, "installed": a.AUDIO_AFTER, "reconstruction": None},
                    "lanes": lanes}
            changed, receipt = a.prepare(plan, local_map, base, scratch)
            receipt["plan_sha256"] = a.pin(a.json_bytes(plan))["sha256"]
            receipt["base_map_input_sha256"] = args.base_map_sha256
            receipt["acceptance_manifest"] = ACCEPTANCE_PIN
            if args.mode == "stage":
                a.stage(out, changed, receipt)
            a.inventory(out, a.expected_files(receipt))
    except (KeyError, TypeError, AttributeError, OSError, ValueError) as error:
        print(f"HOLD: {error}", file=sys.stderr)
        return 2
    print(json.dumps({"status": "PASS_SEVEN_FILE_TEST_OVERLAY", "changed_paths": len(changed),
                      "receipt": a.pin(a.json_bytes(receipt)), "combined_native": "NOT_RUN"}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

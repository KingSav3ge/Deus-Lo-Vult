"""Assemble and verify a reversible mod delta on a pinned local snapshot."""

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys


SCHEMA = "dlva-playable-delta/1"
AUTHORING = {
    "commit": "37cd4f92b7f3e02a08df99e1912930461307528b",
    "tree": "fa73b178bd29dce246d5f9ba4d73bad960a500a5",
}
LANES = {"Assets", "Campaigns", "Factions", "Integration", "Map", "Systems"}
SCENE = "data/world/maps/campaign/imperial_campaign/descr_strat.txt"
SCENE_BEFORE = {"bytes": 536290, "sha256": "afd192ccb19fcbd810ff0eaf3513cb812f8f6995b484611030cb7a4406643a22"}
SCENE_AFTER = {"bytes": 536298, "sha256": "05923d70db2c455d5b973ba5fc5a87b7862d032773112f26aacfaeb6f1287f22"}
AUDIO = "data/export_descr_sounds_prebattle.txt"
AUDIO_AFTER = {"bytes": 342132, "sha256": "c6ba3ddc0ade263462c0d2a4e79c5e31f2bf4c5c0823456f2113a6acccf5252c"}
GARRISONS_AFTER = {"bytes": 536565, "sha256": "c35efbfe513a2b4181aab61e36c43e2c0ca398b6cbc89593356541305a6340b3"}
GARRISONS_CONTRACT = {"bytes": 40792, "sha256": "487344ff74b548b43ae6f41740b04f9406d980db224b2751e6325306e3412cfe"}
NAMES = "data/descr_names.txt"
MSI_NAMES = {"bytes": 337112, "sha256": "fda78e850cc2c47d1c00cc346d29183da29d6b1cc77ae0e1a7a99f39926b824f"}
NAMES_CHECKER = {"bytes": 4320, "sha256": "565ca0d7460b906a1f6a58f2476a6cc168b401969c8c0732f83bbc5ca4868830"}
NAMES_RESULT_SHA256 = "be476c316ef76158fa5952755969f43033142649cb6fb186df14d73b899670b2"
MSI_GARRISON_BEFORE_SHA256 = "4a97921f16c7229bf49407c515d6ee7f4d4d4063baad0761c9b87764f2818124"
NAMES_BINDINGS = {
    ("antioch", "characters", "Adam"),
    ("florence", "characters", "Alberto"),
    ("iceland", "characters", "Anund"),
    ("navarre", "characters", "Abel"),
    ("siena", "characters", "Alberto"),
    ("zengids_aleppo", "characters", "Abi"),
    ("byzantine_empire", "characters", "Manouil"),
    ("byzantine_empire", "surnames", "Komnenos"),
}
MANUEL_ACTOR_SHA256 = "fcf304a42942243e69ebc292f14288ee2b9767071e75ec02794d98acb32ce737"
MANUEL_ACTOR_BYTES = 139
FE48_TARGETS = {
    "data/menu/symbols/fe_buttons_48/symbol48_byzantine_empire" + suffix + ".tga":
    {"bytes": 13968, "sha256": sha256}
    for suffix, sha256 in {
        "": "837c1d58b30cd70fa626266f1f2f9d5a73eaeb1657f11134cd28f89eec6b2cbd",
        "_grey": "f4054596b0130231cd66ad3ee3c5db03d7f8d3bfa0688b881a69f4be4ba85bea",
        "_roll": "b2dca1d842372f981c74547801f0302aec0357e9da87dc3ea7c829b9eda0c7d0",
        "_select": "a57d5a1a71b18fab7d37d0cd4598a620194266693aebbcee3b5b5c46081cdd0b",
    }.items()
}
GUILD = "data/export_descr_guilds.txt"
GUILD_BEFORE = {"bytes": 69600, "sha256": "05f9ffa7fa6f242585166f61c06bb16cf2f41798bcaa4d666ca05ccaeba3d83c"}
GUILD_AFTER = {"bytes": 69213, "sha256": "677bca22cdfc61f76822badc4f9463b73d7aaf99a7e40878f7c44c2ae8ff421b"}
HEIGHT = "data/world/maps/base/map_heights.hgt"
HEIGHT_BEFORE = {"bytes": 83815532, "sha256": "511ad7797945ef16fe4f440e44d09af7a9d93cea9d2373e0fb9a23542f3962f8"}
HEIGHT_AFTER = {"bytes": 83815532, "sha256": "bb00943c2e118c0cc5e51cad40388ac357a9e81da87bcd40976acba4c5410f8f"}
HEIGHT_WORD = (57691720, bytes.fromhex("db7e3a43"), bytes.fromhex("49321543"))
ALPHA10_TABLES = {
    "data/text/imperial_campaign_regions_and_settlement_names.txt": {
        "bytes": 488750, "sha256": "041722ba2f5180ff623d2aa45241bfaddc43f3073bfc8f414d0990356dfbae37",
    },
    "data/text/english/imperial_campaign_regions_and_settlement_names.txt": {
        "bytes": 488162, "sha256": "337ee8d41b944c7f2d7d692107545eb3c22705db0ce3f74a467415f98e253080",
    },
}
OLD_HEADER = b"character\tAdrianos, named character, male, leader, age 35, x 2662, y 951"
NEW_HEADER = b"character\tManouil Komnenos, named character, male, leader, age 61, x 2662, y 951"
SCENE_OFFSET = 18930
PROTECTED_SUFFIXES = {".7z", ".bat", ".bin", ".cmd", ".com", ".dll", ".exe", ".lnk", ".mp3",
                      ".ogg", ".ps1", ".rar", ".rwm", ".sav", ".vbs", ".wav", ".zip"}
PROTECTED_PARTS = {"cache", "logs", "save", "saves", "sounds"}
WINDOWS = os.name == "nt"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def pin(body):
    return {"bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}


def digest(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value) is not None


def checked_pin(value):
    require(type(value) is dict and value.keys() == {"bytes", "sha256"}
            and type(value["bytes"]) is int and value["bytes"] >= 0 and digest(value["sha256"]),
            "Invalid size/SHA-256 pin")
    return value


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def parse(raw):
    def unique(pairs):
        value = dict(pairs)
        require(len(pairs) == len(value), "Duplicate JSON key")
        return value
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique)


def rel(name):
    require(isinstance(name, str) and name and len(name) <= 1024, "Invalid relative path")
    parts = name.split("/")
    for part in parts:
        require(part not in {"", ".", ".."} and not part.endswith((".", " "))
                and not any(ord(c) < 32 or c in '<>:"\\|?*' for c in part)
                and not re.fullmatch(r"(?i:aux|con|nul|prn|com[0-9¹²³]|lpt[0-9¹²³])", part.split(".")[0]),
                f"Unsafe path: {name}")
    return PurePosixPath(*parts)


def alias_free(paths):
    spellings = {}
    names = set(paths)
    for name in names:
        parts = rel(name).parts
        for depth in range(1, len(parts) + 1):
            part = "/".join(parts[:depth])
            require(depth == len(parts) or part not in names, f"File shadows a directory: {name}")
            prior = spellings.setdefault(part.casefold(), part)
            require(prior == part, f"Case alias: {name}")


def check_node(path, info, kind):
    require(not (getattr(info, "st_file_attributes", 0) & 0x400),
            f"Reparse point refused: {path}")
    require(kind(info.st_mode), f"Unexpected node type: {path}")
    if kind is stat.S_ISREG:
        require(info.st_nlink == 1, f"Hard link refused: {path}")


def directory(path):
    # Do not resolve first: that would hide a link or junction in an ancestor.
    path = Path(os.path.abspath(path))
    for part in (path, *path.parents):
        check_node(part, part.lstat(), stat.S_ISDIR)
    return path


def target(root, name):
    path = root.joinpath(*rel(name).parts)
    directory(path.parent)
    return path


def shared_stamp(info):
    identity = (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)
    if WINDOWS:
        birthtime = getattr(info, "st_birthtime_ns", None)
        require(type(birthtime) is int, "Windows file identity requires nanosecond birthtime")
        return (*identity, birthtime)
    return identity


def stamp(info):
    return (*shared_stamp(info), info.st_ctime_ns)


def read(path, expected=None, *, content=True):
    directory(path.parent)
    before = path.lstat()
    check_node(path, before, stat.S_ISREG)
    with path.open("rb") as stream:
        opened = os.fstat(stream.fileno())
        # On Windows 3.13, path and open-handle views can report different
        # ctime for the same file. Compare full stamps within each view below.
        compare_open = shared_stamp if WINDOWS else stamp
        require(compare_open(opened) == compare_open(before), f"Input opened with a different identity: {path}")
        if expected is not None:
            require(before.st_size == expected["bytes"], f"Input size differs: {path}")
        if content:
            result = stream.read()
            identity = pin(result)
        else:
            identity = {"bytes": before.st_size, "sha256": hashlib.file_digest(stream, "sha256").hexdigest()}
        require(stamp(os.fstat(stream.fileno())) == stamp(opened), f"Input changed while reading: {path}")
    require(stamp(path.lstat()) == stamp(before), f"Input changed while closing: {path}")
    if expected is not None:
        require(identity == expected, f"Input SHA-256 differs: {path}")
    return result if content else identity


def inventory(root, expected):
    found = set()
    def fail(error):
        raise error

    for folder, dirs, files in os.walk(root, onerror=fail):
        folder = Path(folder)
        for name in dirs:
            node = folder / name
            check_node(node, node.lstat(), stat.S_ISDIR)
        for name in files:
            node = folder / name
            path = node.relative_to(root).as_posix()
            require(path in expected, f"Unexpected baseline or delta path: {path}")
            read(node, expected[path], content=False)
            found.add(path)
    require(found == expected.keys(), f"Missing baseline or delta paths: {sorted(expected.keys()-found)[:5]}")


def managed_path(name):
    path = rel(name)
    parts = [part.casefold() for part in path.parts]
    require(len(parts) > 1 and parts[0] == "data", "Target must be a mod-local data file")
    require(not set(parts) & PROTECTED_PARTS and path.suffix.casefold() not in PROTECTED_SUFFIXES,
            f"Protected runtime path: {name}")
    return str(path)


def replace_exact(source, offset, expected, replacement):
    require(type(offset) is int and 0 <= offset <= len(source)
            and offset + len(expected) <= len(source)
            and source[offset:offset + len(expected)] == expected, "Exact splice bytes differ")
    return source[:offset] + replacement + source[offset + len(expected):]


def verify_manuel(body):
    start = body.find(NEW_HEADER + b"\n")
    require(start >= 0 and body.count(NEW_HEADER + b"\n") == 1
            and pin(body[start:start+MANUEL_ACTOR_BYTES])["sha256"] == MANUEL_ACTOR_SHA256,
            "Combined scene lost the exact Manuel actor and army")


def guard_scoped_names(inputs, witness, baseline, names_on_receiver, original):
    require(type(witness) is dict and witness.keys() == {"checker", "result"},
            "Exact MSI name-check evidence is required")
    require(baseline == SCENE_AFTER and names_on_receiver == MSI_NAMES,
            "Scoped names evidence applies only to the exact installed MSI predecessor")
    require(witness["checker"]["pin"] == NAMES_CHECKER, "Scoped names checker pin differs")
    input_file(inputs, witness["checker"])
    require(witness["result"]["pin"]["sha256"] == NAMES_RESULT_SHA256, "Scoped names result pin differs")
    body = parse(input_file(inputs, witness["result"]))
    require(body["outcome"] == "PASS_SCOPED_BINDINGS"
            and body["scope"] == "six retained leaders and Manuel I sentinel only"
            and body["mode"] == "reported_msi_variant"
            and body["msi_receiver_receipt_sha256"] == MSI_GARRISON_BEFORE_SHA256
            and body["expected"] == body["actual"] == MSI_NAMES, "Scoped names result differs")
    bindings = body["bindings"]
    found = set()
    require(type(bindings) is list and len(bindings) == 8, "Expected eight scoped name rows")
    for row in bindings:
        require(row["matches"] is True and row["faction_blocks"] == row["subsection_blocks"] == 1
                and type(row["matching_lines"]) is list and len(row["matching_lines"]) == 1
                and type(row["matching_lines"][0]) is int and row["matching_lines"][0] > 0,
                "Scoped name row did not match uniquely")
        found.add((row["faction"], row["kind"], row["token"]))
    require(found == NAMES_BINDINGS, "Scoped name bindings differ")
    return {"outcome": "PASS_SCOPED_BINDINGS", "bindings_matched": len(found),
            "original_contract_pin": original, "retained_receiver_pin": MSI_NAMES,
            "broad_before_receipt_sha256": MSI_GARRISON_BEFORE_SHA256,
            "broad_readback": {"matched": 53, "total": 54, "armour_matched": 46, "armour_total": 46,
                               "only_mismatch": NAMES},
            "checker": witness["checker"], "result": witness["result"]}


def guard_campaign_controls(inputs, authority, local_map, scoped_names=None):
    require(authority["pin"] == GARRISONS_CONTRACT, "Wrong exact Campaigns receiver contract")
    contract = parse(input_file(inputs, authority))
    require(contract["schema"] == "dlva-six-1180-starting-garrisons/1"
            and contract["scene"]["path"] == SCENE and contract["scene"]["before"] == SCENE_AFTER
            and contract["scene"]["after"] == GARRISONS_AFTER, "Campaigns scene chain differs")
    controls = dict(contract["install_control_pins"])
    require(len(controls) == 8 and controls.pop(SCENE) == SCENE_AFTER, "Campaigns source controls differ")
    providers = contract["initial_armour0_provider_checks"]
    require(len(providers) == 46 and sum(row["cloud_body"] is None for row in providers) == 8,
            "Campaigns armour scope differs")
    for row in providers:
        path = str(rel(row["runtime_path"]))
        require(path not in controls, f"Duplicate Campaigns provider: {path}")
        controls[path] = checked_pin(row["expected"])
    name_result = None
    if scoped_names is not None:
        name_result = guard_scoped_names(inputs, scoped_names, local_map.get(SCENE),
                                         local_map.get(NAMES), controls[NAMES])
        controls[NAMES] = MSI_NAMES
    alias_free(controls)
    for path, expected in controls.items():
        require(local_map.get(path) == expected, f"Campaigns receiver control differs: {path}")
    return controls, name_result


def check_basemap(raw, expected_sha):
    require(digest(expected_sha) and pin(raw)["sha256"] == expected_sha, "Local base file-map SHA-256 differs")
    mapping = parse(raw)
    require(type(mapping) is dict and mapping, "Complete local base file map required")
    alias_free(mapping)
    for name, identity in mapping.items():
        require(not {part.casefold() for part in rel(name).parts} & {"logs", "save", "saves"}
                and rel(name).suffix.casefold() != ".sav", f"Mutable data outside baseline scope: {name}")
        checked_pin(identity)
    return mapping


def input_file(root, item):
    require(type(item) is dict and item.keys() == {"path", "pin"}, "Invalid admitted input")
    return read(target(root, item["path"]), checked_pin(item["pin"]))


def prepare(plan, local_map, base, inputs, *, partial=False):
    require(type(plan) is dict and plan.keys() == {"schema", "authoring", "base_map_sha256", "audio", "lanes"},
            "Invalid assembly plan fields")
    require(plan["schema"] == SCHEMA and plan["authoring"] == AUTHORING, "Wrong authoring checkpoint")
    lanes = plan["lanes"]
    require(type(lanes) is dict and (lanes.keys() == LANES if not partial else 0 < len(lanes) < len(LANES)
                                    and lanes.keys() <= LANES),
            "Partial rehearsal requires a proper subset of lanes" if partial else "Six admitted lane receipts required")
    audio = plan["audio"]
    require(type(audio) is dict and audio.keys() == {"path", "installed", "reconstruction"},
            "Invalid audio inheritance entry")
    require(audio == {"path": AUDIO, "installed": AUDIO_AFTER, "reconstruction": None},
            "Bind the confirmed local audio override as-is; use the reviewed MSI-only recipe separately")
    require(all(local_map.get(path) == identity for path, identity in ALPHA10_TABLES.items()),
            "Local base lacks the exact installed Alpha 1.0 Wasteland tables")
    require(local_map.get(SCENE) in (SCENE_BEFORE, SCENE_AFTER), "Unexpected local Manuel scene identity")
    require(local_map.get(AUDIO) == AUDIO_AFTER, "Exact local audio override is required")

    inventory(base, local_map)
    changed = {}
    before_scene = read(target(base, SCENE), local_map[SCENE])
    scene = before_scene
    if local_map[SCENE] == SCENE_BEFORE:
        scene = replace_exact(before_scene, SCENE_OFFSET, OLD_HEADER, NEW_HEADER)
        require(pin(scene) == SCENE_AFTER and
                replace_exact(scene, SCENE_OFFSET, NEW_HEADER, OLD_HEADER) == before_scene,
                "Manuel scene exact forward/inverse differs")
        changed[SCENE] = (before_scene, scene)
    campaign_controls = {}
    scoped_names_result = None
    fe48_seen = set()
    seen = {AUDIO.casefold()}
    receipts, origins = {}, {path: "local-hotfix" for path in changed}
    for lane, entry in sorted(lanes.items()):
        fields = {"receipt", "changes"}
        optional_fields = {"scene_controls", "name_bindings"} if lane == "Campaigns" else set()
        require(type(entry) is dict and fields <= entry.keys() <= fields | optional_fields
                and ("name_bindings" not in entry or
                     ("scene_controls" in entry and type(entry["name_bindings"]) is dict))
                and type(entry["changes"]) is list, "Invalid lane admission")
        receipt_name = str(rel(entry["receipt"]["path"]))
        require(receipt_name.casefold() not in receipts, "Duplicate lane receipt path")
        input_file(inputs, entry["receipt"])
        receipts[receipt_name.casefold()] = {"lane": lane, "receipt": entry["receipt"]}
        for change in entry["changes"]:
            require(type(change) is dict and change.keys() == {"target", "before", "after", "payload"},
                    "Invalid admitted delta")
            name = managed_path(change["target"])
            require(name.casefold() not in seen, f"Overlapping or inherited hotfix target: {name}")
            seen.add(name.casefold())
            before = change["before"]
            if before is not None:
                checked_pin(before)
            after = checked_pin(change["after"])
            if name.casefold() in FE48_TARGETS:
                require(lane == "Assets" and name in FE48_TARGETS and before is None
                        and after == FE48_TARGETS[name], f"Unexpected FE48 addition: {name}")
                fe48_seen.add(name)
            require(after["sha256"] != AUDIO_AFTER["sha256"], "Inherited audio may only come from the local base")
            require(after != before and change["payload"]["pin"] == after, f"Invalid target postimage pin: {name}")
            if name.casefold() == SCENE.casefold():
                require(name == SCENE and lane == "Campaigns" and before == SCENE_AFTER
                        and after == GARRISONS_AFTER and "scene_controls" in entry,
                        "Only the exact post-Manuel Campaigns scene chain is admitted")
                campaign_controls, scoped_names_result = guard_campaign_controls(
                    inputs, entry["scene_controls"], local_map, entry.get("name_bindings"))
                require(pin(scene) == before, "Campaigns predecessor is not the exact Manuel postimage")
                scene = input_file(inputs, change["payload"])
                verify_manuel(scene)
                changed[name] = (before_scene, scene)
            else:
                require(local_map.get(name) == before, f"Unbound target preimage: {name}")
                if before is None:
                    require(not os.path.lexists(base/name), f"Addition target already exists: {name}")
                prior = read(target(base, name), before) if before is not None else None
                changed[name] = (prior, input_file(inputs, change["payload"]))
            origins[name] = lane
        require("name_bindings" not in entry or scoped_names_result is not None,
                "Scoped names evidence requires the exact Campaigns scene replacement")
    require(not fe48_seen or fe48_seen == FE48_TARGETS.keys(), "All four exact FE48 additions are required together")
    alias_free(set(local_map) | changed.keys())
    result_map = local_map | {name: pin(after) for name, (_, after) in changed.items()}
    inverse_map = dict(result_map)
    for name, (before, _) in changed.items():
        if before is None:
            del inverse_map[name]
        else:
            inverse_map[name] = pin(before)
    require(inverse_map == local_map, "Inverse does not restore the exact local base inventory")
    require(result_map[SCENE] == (GARRISONS_AFTER if campaign_controls else SCENE_AFTER)
            and result_map[AUDIO] == AUDIO_AFTER, "Installed hotfix chain differs")
    for name, expected in campaign_controls.items():
        require(result_map.get(name) == expected, f"Combined candidate changes a Campaigns prerequisite: {name}")
    if scoped_names_result is not None:
        known = {SCENE, GUILD, *FE48_TARGETS}
        if partial:
            require(lanes.keys() == LANES - {"Map"} and changed.keys() == known,
                    "The scoped MSI partial rehearsal admits only the known six files and no Map receipt")
        else:
            require(changed.keys() == known | {HEIGHT} and origins.get(HEIGHT) == "Map",
                    "The scoped MSI full candidate requires only the seven exact targets")
            before, after = changed[HEIGHT]
            offset, old_word, new_word = HEIGHT_WORD
            require(local_map[HEIGHT] == HEIGHT_BEFORE and result_map[HEIGHT] == HEIGHT_AFTER
                    and replace_exact(before, offset, old_word, new_word) == after
                    and replace_exact(after, offset, new_word, old_word) == before,
                    "Yonne full HGT pins or one-word inverse differ")
        require(origins[GUILD] == "Systems" and local_map[GUILD] == GUILD_BEFORE and result_map[GUILD] == GUILD_AFTER,
                "The scoped MSI partial rehearsal requires the exact guild delta")
    return changed, {
        "schema": SCHEMA, "authoring_checkpoint": AUTHORING,
        "base_file_map": pin(json_bytes(local_map)), "candidate_file_map": pin(json_bytes(result_map)),
        "lane_receipts": {item["lane"]: item["receipt"] for item in receipts.values()},
        "assembly_scope": "PARTIAL_REHEARSAL" if partial else "SIX_LANE_ASSEMBLY",
        "retained_hotfixes": {SCENE: SCENE_AFTER, AUDIO: AUDIO_AFTER},
        "scene_chain": {"snapshot": local_map[SCENE], "manuel_predecessor": SCENE_AFTER,
                        "candidate": result_map[SCENE], "rollback": local_map[SCENE]},
        "campaigns_runtime_controls": campaign_controls,
        "campaigns_scoped_names": scoped_names_result,
        "changes": {name: {"before": local_map.get(name), "after": result_map[name], "origin": origins[name]}
                    for name in sorted(changed)},
        "rollback_remove_paths": sorted(name for name, (before, _) in changed.items() if before is None),
        "native": "NOT_RUN",
    }


def expected_files(receipt):
    expected = {"RECEIPT.json": pin(json_bytes(receipt))}
    for path, row in receipt["changes"].items():
        expected["forward/" + path] = row["after"]
        if row["before"] is not None:
            expected["rollback/" + path] = row["before"]
    return expected


def stage(out, changes, receipt):
    # An incomplete directory is intentionally retained without its last-written receipt.
    out.mkdir()
    for name, (before, after) in sorted(changes.items()):
        for kind, body in (("forward", after), ("rollback", before)):
            if body is None:
                continue
            path = out/kind/name
            path.parent.mkdir(parents=True,exist_ok=True)
            directory(path.parent)
            with path.open("xb") as stream:
                stream.write(body)
    expected = expected_files(receipt)
    receipt_pin = expected.pop("RECEIPT.json")
    inventory(out, expected)
    with (out/"RECEIPT.json").open("xb") as stream:
        stream.write(json_bytes(receipt))
    read(out/"RECEIPT.json", receipt_pin, content=False)


def disjoint(*paths):
    for i, first in enumerate(paths):
        for second in paths[i+1:]:
            # casefold on Linux as well, so plan paths can move to a Windows receiver.
            a, b = str(first).casefold(), str(second).casefold()
            sep = os.sep
            require(a != b and not a.startswith(b.rstrip(sep)+sep)
                    and not b.startswith(a.rstrip(sep)+sep), "Base, admissions and output must be disjoint")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("assemble","verify","rehearse","verify-rehearsal"))
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--plan-sha256", required=True)
    parser.add_argument("--base-map", type=Path, required=True)
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--admissions", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        base, inputs = directory(args.base), directory(args.admissions)
        out = Path(os.path.abspath(args.out))
        require(args.out.name not in ("", ".", ".."), "Output must name a directory")
        directory(out.parent)
        disjoint(base,inputs,out)
        if args.command in ("assemble","rehearse"):
            require(not os.path.lexists(out), "Output already exists")
        else:
            directory(out)
        raw = read(Path(os.path.abspath(args.plan)))
        require(digest(args.plan_sha256) and pin(raw)["sha256"] == args.plan_sha256, "Plan SHA-256 differs")
        plan = parse(raw)
        local_map = check_basemap(read(Path(os.path.abspath(args.base_map))), plan["base_map_sha256"])
        partial = args.command in ("rehearse","verify-rehearsal")
        changes, receipt = prepare(plan,local_map,base,inputs,partial=partial)
        receipt["plan_sha256"] = args.plan_sha256
        receipt["base_map_input_sha256"] = plan["base_map_sha256"]
        if args.command in ("assemble","rehearse"):
            stage(out,changes,receipt)
        inventory(out,expected_files(receipt))
    except (KeyError, TypeError, AttributeError, OSError, ValueError) as error:
        print(f"HOLD: {error}",file=sys.stderr)
        return 2
    print(json.dumps({"status":"PASS_PARTIAL_LOCAL_DELTA" if partial else "PASS_EXACT_LOCAL_DELTA", "receipt_sha256":pin(json_bytes(receipt))["sha256"],
                      "changed_paths":len(changes),"native":"NOT_RUN"},sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

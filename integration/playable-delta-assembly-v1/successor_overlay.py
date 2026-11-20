"""Rehearse the six admitted successor files or stage seven with an exact Map admission."""

import argparse
import os
from pathlib import Path
import sys

import assemble as a
import successor_scene as scene
from stage_msi import cold_map
from successor_inputs import hre_crest


ADMISSIONS_PIN = {"bytes": 7083, "sha256": "925adcac9ab56a2645edd34a5788f51dc767469cdd109953a6b96b4efa116de7"}
MAP_SCHEMA = "dlva-successor-hgt-admission/1"
PARTIAL = {"preflight", "rehearse", "verify-rehearsal"}


def map_input(mode, path, digest):
    if mode in PARTIAL:
        a.require(path is None and digest is None, "The six-file rehearsal excludes Map")
        return None
    a.require(path is not None and a.digest(digest),
              "Full seven-file staging requires an exact qualified Map admission and its SHA-256")
    raw = a.read(path)
    a.require(a.pin(raw)["sha256"] == digest, "Map admission SHA-256 differs")
    return a.parse(raw), path.parent, a.pin(raw)


def admitted_map(body, approval, current):
    manifest, parent, manifest_pin = approval
    keys = {"schema", "source", "target", "before", "after", "edits", "qualification"}
    a.require(type(manifest) is dict and manifest.keys() == keys and manifest["schema"] == MAP_SCHEMA
              and manifest["source"] == scene.SOURCE and manifest["target"] == a.HEIGHT,
              "Map admission must select the exact source and HGT target")
    before, after = (a.checked_pin(manifest[key]) for key in ("before", "after"))
    a.require(before == current == a.pin(body) and after != before and after["bytes"] == before["bytes"],
              "Map predecessor, postimage or length differs")
    qualification = manifest["qualification"]
    a.require(type(qualification) is dict and set(qualification) == {"scope", "before", "after", "receipt"}
              and qualification["scope"] == "EXACT_ISOLATED_NATIVE_COMPILE"
              and qualification["before"] == before and qualification["after"] == after,
              "Map qualification must bind the exact HGT before and after")
    a.require(bool(a.input_file(parent, qualification["receipt"])), "Map qualification receipt is empty")
    a.require(type(manifest["edits"]) is list and manifest["edits"], "Map must carry exact changed HGT words")
    edits = []
    for row in manifest["edits"]:
        a.require(type(row) is dict and set(row) == {"offset", "before_hex", "after_hex"}
                  and type(row["offset"]) is int and 8 <= row["offset"] <= len(body)-4
                  and (row["offset"]-8) % 4 == 0, "Map edit must start at a full HGT word after the header")
        old, new = scene.decode_span(row["before_hex"]), scene.decode_span(row["after_hex"])
        a.require(len(old) == len(new) == 4 and old != new, "Map edit must substitute one changed four-byte word")
        edits.append(scene.Edit(row["offset"], old, new, "Map"))
    candidate = scene.reversible(body, edits)
    a.require(a.pin(candidate) == after, "Map generated postimage differs")
    return candidate, {"admission": manifest_pin, "qualification": qualification,
                       "word_count": len(edits), "inverse": "EXACT"}


def prepare_known(toolkit, base, installed, mapping, admissions):
    inputs = a.directory(toolkit/"successor_inputs")
    scene_contract, guild_contract = admissions["scene"], admissions["guild"]
    targets = admissions["hre"]["paths"]
    expected_hre = {hre_crest.path_for(state) for state in hre_crest.STATES}
    a.require(len(expected_hre) == 4 and targets.keys() == expected_hre, "Unexpected HRE output allowlist")
    # Test exact and case-folded names across the complete supplied inventory.
    a.alias_free(mapping.keys() | targets.keys())
    for path in targets:
        a.require(path not in mapping and not os.path.lexists(base/path), f"HRE addition is already present: {path}")
    a.read(inputs/"hre_crest.py", a.checked_pin(admissions["hre"]["original_crest"]), content=False)
    plan = a.parse(a.read(inputs/"PLAN.json", a.checked_pin(admissions["scene_plan"])))
    scene_before = a.read(a.target(base, a.SCENE), installed[a.SCENE])
    scene_after, lane_receipts = scene.compose(plan, inputs, scene_before, installed[a.SCENE])
    a.require(scene_contract["target"] == a.SCENE and scene_contract["before"] == installed[a.SCENE]
              and a.pin(scene_after) == scene_contract["after"] and lane_receipts == scene_contract["standalone"],
              "Combined scene or lane receipt differs from the admitted exact output")

    # The admitted Systems generator inserts one 'a' into the exact shipped table.
    guild_before = a.read(a.target(base, a.GUILD), installed[a.GUILD])
    offset = 47224
    a.require(guild_contract["target"] == a.GUILD and guild_contract["before"] == installed[a.GUILD],
              "Aarhus predecessor differs")
    guild_after = a.replace_exact(guild_before, offset, b"", b"a")
    a.require(a.pin(guild_after) == guild_contract["after"]
              and a.replace_exact(guild_after, offset, b"a", b"") == guild_before,
              "Aarhus output or inverse differs")
    changes = {a.SCENE: (scene_before, scene_after), a.GUILD: (guild_before, guild_after)}
    for state in hre_crest.STATES:
        path, body = hre_crest.path_for(state), hre_crest.render(state)
        a.require(a.pin(body) == a.checked_pin(targets[path]), f"Generated HRE texture differs: {path}")
        changes[path] = (None, body)
    return changes


def run(args):
    mode = args.operation
    toolkit = a.directory(Path(__file__).absolute().parent)
    base = a.directory(args.base)
    a.disjoint(toolkit, base)
    out = Path(os.path.abspath(args.out)) if args.out is not None else None
    if mode == "preflight":
        a.require(out is None, "Preflight does not take an output directory")
    else:
        a.require(out is not None, "A disjoint output directory is required")
        a.directory(out.parent)
        a.disjoint(toolkit, base, out)
        if mode in ("rehearse", "stage"):
            a.require(not os.path.lexists(out), "Fresh successor overlay directory required")
        else:
            a.directory(out)
    map_path = Path(os.path.abspath(args.map_plan)) if args.map_plan is not None else None
    if map_path:
        a.disjoint(base, map_path)
        if out is not None:
            a.disjoint(out, map_path.parent)
    approval = map_input(mode, map_path, args.map_plan_sha256)
    map_file = Path(os.path.abspath(args.base_map))
    a.disjoint(base, map_file)
    if out is not None:
        a.disjoint(out, map_file)
    mapping = cold_map(a.check_basemap(a.read(map_file), args.base_map_sha256))
    installed = scene.deployed_pins(toolkit)
    for path, expected in installed.items():
        a.require(mapping.get(path) == expected, f"Installed baseline pin differs: {path}")
    admissions = a.parse(a.read(toolkit/"SUCCESSOR-OVERLAY-ADMISSIONS.json", ADMISSIONS_PIN))
    a.require(admissions["schema"] == "dlva-known-successor-admissions/1"
              and admissions["source"] == scene.SOURCE, "Wrong known-lane admission")
    a.inventory(base, mapping)
    changes = prepare_known(toolkit, base, installed, mapping, admissions)
    map_evidence = None
    if approval is not None:
        before = a.read(a.target(base, a.HEIGHT), installed[a.HEIGHT])
        after, map_evidence = admitted_map(before, approval, installed[a.HEIGHT])
        changes[a.HEIGHT] = (before, after)
    result_map = mapping | {path: a.pin(after) for path, (_, after) in changes.items()}
    recovered = dict(result_map)
    for path, (before, _) in changes.items():
        if before is None:
            del recovered[path]
        else:
            recovered[path] = a.pin(before)
    a.require(recovered == mapping, "Rollback inventory does not restore the exact baseline")
    receipt = {
        "schema": "dlva-successor-overlay-receipt/1",
        "scope": "SIX_FILE_REHEARSAL_MAP_HELD" if map_evidence is None else "SEVEN_FILE_OFFLINE_STAGING",
        "source": scene.SOURCE, "known_lane_admissions": ADMISSIONS_PIN,
        "baseline_file_map_sha256": args.base_map_sha256,
        "candidate_file_map": a.pin(a.json_bytes(result_map)),
        "changes": {path: {"before": mapping.get(path), "after": result_map[path]} for path in sorted(changes)},
        "rollback_remove_paths": sorted(path for path, (before, _) in changes.items() if before is None),
        "map": {"state": "HELD"} if map_evidence is None else map_evidence,
        "combined_native": "NOT_RUN",
    }
    if mode in ("rehearse", "stage"):
        a.stage(out, changes, receipt)
    if out is not None:
        a.inventory(out, a.expected_files(receipt))
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("preflight", "rehearse", "verify-rehearsal", "stage", "verify"))
    for key in ("base", "base-map"):
        parser.add_argument("--" + key, type=Path, required=True)
    parser.add_argument("--base-map-sha256", required=True)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--map-plan", type=Path)
    parser.add_argument("--map-plan-sha256")
    try:
        receipt = run(parser.parse_args())
    except (AttributeError, KeyError, OSError, TypeError, ValueError) as error:
        print(f"HOLD: {error}", file=sys.stderr)
        return 2
    print(a.json_bytes({"status": receipt["scope"], "changed_paths": len(receipt["changes"]),
                        "receipt": a.pin(a.json_bytes(receipt)), "combined_native": "NOT_RUN"}).decode(), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

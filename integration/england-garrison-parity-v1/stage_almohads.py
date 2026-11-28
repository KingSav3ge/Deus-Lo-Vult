"""Stage or reverse the two approved Almohad qualifier removals in a sparse package."""

import argparse
import json
from pathlib import Path

import stage_a13


ID = "quarterly-ayyubids-england-garrisons-almohad-compat-1180-v1"
SCHEMA = "dlva-quarterly-playable-almohad-compat/1"
KEY = "almohad_subfaction_compatibility"
PROFILE = "main-quarterly-garrisons"
RECIPE = "almohad-subfaction-compat-v1/replay.py"
RECIPE_PIN = (4868, "93e62b887d1feb83654913d8f4bf7b039954930bf632060c5d8c1f5722d5e542")


def load_replay():
    root = Path(__file__).resolve().parent.parent
    source = stage_a13.replay.read(root, RECIPE)
    stage_a13.require(stage_a13.replay.pin(source) == RECIPE_PIN, "Reviewed Almohad replay differs")
    scope = {"__name__": "reviewed_almohad_replay"}
    exec(compile(source, RECIPE, "exec"), scope)
    return scope


def versions(raw, recipe, *, inverse):
    current = json.loads(raw)
    parent = json.loads(raw)
    _, count, before, after = recipe["PROFILES"][PROFILE]
    prior_pin = dict(zip(("bytes", "sha256"), before))
    next_pin = dict(zip(("bytes", "sha256"), after))
    scene = parent["profiles"]["canonical_source"][stage_a13.SCENE]
    if inverse:
        parent.pop(KEY, None)
        parent.update(id=stage_a13.ID, schema=stage_a13.SCHEMA)
        scene["after"] = prior_pin
    prior = stage_a13.encode(parent)
    stage_a13.require(stage_a13.replay.pin(prior) == stage_a13.SUCCESSOR_PIN
                      and (inverse or prior == raw), "Exact playable parent manifest differs")

    scene["after"] = next_pin
    parent.update(id=ID, schema=SCHEMA)
    parent[KEY] = {
        "profile": PROFILE,
        "rows": count,
        "target": stage_a13.SCENE,
        "before": prior_pin,
        "after": next_pin,
        "parent_manifest": dict(zip(("bytes", "sha256"), stage_a13.SUCCESSOR_PIN)),
        "replay_sha256": RECIPE_PIN[1],
    }
    successor = stage_a13.encode(parent)
    stage_a13.require(not inverse or successor == raw, "Exact Almohad successor manifest differs")
    return current, prior if inverse else successor


def stage(root, output, *, inverse=False):
    root, output = stage_a13.output_paths(root, output)
    stage_a13.require("steamapps" not in {part.casefold() for part in output.parts},
                      "Use a scratch output outside Steam")
    recipe = load_replay()
    raw = stage_a13.replay.read(root, stage_a13.MANIFEST)
    current, manifest = versions(raw, recipe, inverse=inverse)
    files = stage_a13.read_package(root, current)
    path = "runtime-delta/" + stage_a13.SCENE
    files[path] = recipe["replay"](files[path], PROFILE, inverse=inverse)
    files[stage_a13.MANIFEST] = manifest
    stage_a13.write_package(output, files)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package-root", type=Path, required=True)
    parser.add_argument("--output-new", type=Path, required=True)
    parser.add_argument("--inverse", action="store_true")
    args = parser.parse_args()
    try:
        stage(args.package_root, args.output_new, inverse=args.inverse)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"REFUSED: {error}\n")
    print("Exact two-row Almohad compatibility selection verified")


if __name__ == "__main__":
    main()

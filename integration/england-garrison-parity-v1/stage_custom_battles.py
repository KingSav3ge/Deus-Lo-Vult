"""Compose the exact original B20 catalogue into a fresh sparse output."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path

import stage_a13


COMPONENT = Path(__file__).resolve().parent.parent / "custom-battle-catalogue-v3"
DECLARATION = "B20-MANIFEST.json"
DECLARATION_PIN = (6877, "c38c8d91de743fcc1b336e90d01a06675ad6f1827a7c76876304f9d6f37de6c7")
KEY = "custom_battle_catalogue"
SUFFIX = "-custom-battle-catalogue-v3"
ALMOHAD_PIN = (12676, "b94ed0e79b48d03c67e2d2d01d564fd9d69a9e57713799e8373cf82780d28846")
PREFIX = "runtime-delta/"


def authored_payload():
    raw = stage_a13.replay.read(COMPONENT, DECLARATION)
    stage_a13.require(stage_a13.replay.pin(raw) == DECLARATION_PIN, "Reviewed B20 declaration differs")
    declaration = json.loads(raw)
    sources = {}
    for name, pin in declaration["source"].items():
        body = stage_a13.replay.read(COMPONENT, name)
        stage_a13.require(stage_a13.identity(body) == pin, f"Reviewed B20 source differs: {name}")
        sources[name] = body
    renderers = {}
    for name in ("replay.py", "preview.py"):
        namespace = {"__name__": "reviewed_b20_source"}
        exec(compile(sources[name], name, "exec"), namespace)
        renderers[name] = namespace

    catalog = json.loads(sources["catalog.json"])
    readback = json.loads(sources["LIVE-READBACK.json"])
    stage_a13.require(readback["pins"] == declaration["receiver_map_inputs"], "Reviewed B20 map pins differ")
    rendered = {catalog["target"]: renderers["replay.py"]["render_authored"](catalog, readback)}
    for row in catalog["locations"]:
        rendered[row["image"]] = renderers["preview.py"]["draw"](row["label"])
    expected = declaration["runtime"]
    stage_a13.require(len(rendered) == 21 and rendered.keys() == expected.keys(),
                      "Expected one catalogue and twenty original previews")
    runtime = COMPONENT / "runtime"
    stage_a13.inventory(runtime, set(expected))
    for name, body in rendered.items():
        stage_a13.require(stage_a13.identity(body) == expected[name]
                          and stage_a13.replay.read(runtime, name) == body,
                          f"Reproduced B20 body differs: {name}")
    return declaration, rendered


def verify_receiver_map(root, inputs):
    root = root.absolute()
    stage_a13.require(root.resolve(strict=True) == root and root.is_dir(),
                      "Use an unaliased receiver map base directory")
    for name, expected in inputs.items():
        path = root / name
        stage_a13.require(path.resolve(strict=True) == path and path.is_file()
                          and not getattr(path.lstat(), "st_file_attributes", 0) & 0x400,
                          f"Expected the ordinary receiver map input: {name}")
        with path.open("rb") as stream:
            size = path.stat().st_size
            stage_a13.require(size == expected["bytes"]
                              and file_digest(stream, "sha256").hexdigest() == expected["sha256"],
                              f"Exact B20 receiver map pin differs: {name}")


def stage(root, output, *, receiver_map=None, inverse=False):
    root, output = stage_a13.output_paths(root, output)
    stage_a13.require("steamapps" not in {part.casefold() for part in output.parts},
                      "Use a scratch output outside Steam")
    declaration, assets = authored_payload()
    if receiver_map is not None:
        receiver_map = receiver_map.absolute()
        stage_a13.require(not output.is_relative_to(receiver_map)
                          and not receiver_map.is_relative_to(output),
                          "Use a fresh output disjoint from the receiver map")
        verify_receiver_map(receiver_map, declaration["receiver_map_inputs"])

    raw = stage_a13.replay.read(root, stage_a13.MANIFEST)
    parent = json.loads(raw)
    if inverse:
        parent.pop(KEY, None)
    prior = stage_a13.encode(parent)
    stage_a13.require(stage_a13.replay.pin(prior) in (stage_a13.SUCCESSOR_PIN, ALMOHAD_PIN)
                      and (inverse or prior == raw), "Exact quarterly playable package required")
    loaded = parent["profiles"]["canonical_source"]
    targets = tuple(loaded) + tuple(assets)
    folded = {name.casefold() for name in targets}
    stage_a13.require(len(folded) == len(targets) == 30 and not any(
        folder.as_posix().casefold() in folded for name in targets for folder in Path(name).parents
    ), "Custom battle destinations collide with the playable package")
    profile = {
        "id": parent["id"] + SUFFIX,
        "declaration_sha256": DECLARATION_PIN[1],
        "receiver_map_inputs": declaration["receiver_map_inputs"],
        "runtime": {name: {"before": "absent", "after": pin}
                    for name, pin in declaration["runtime"].items()},
    }
    combined = stage_a13.encode({**parent, KEY: profile})
    if inverse:
        stage_a13.require(raw == combined, "Exact B20 combined receipt required for inverse")
        stage_a13.inventory(root, {PREFIX + name for name in targets} | {stage_a13.MANIFEST})
        files = {}
        for name, row in loaded.items():
            path = PREFIX + name
            body = stage_a13.replay.read(root, path)
            stage_a13.require(stage_a13.identity(body) == row["after"],
                              f"Playable package body differs: {name}")
            files[path] = body
        for name, body in assets.items():
            stage_a13.require(stage_a13.replay.read(root, PREFIX + name) == body,
                              f"B20 package body differs: {name}")
    else:
        files = stage_a13.read_package(root, parent)
        files.update({PREFIX + name: body for name, body in assets.items()})
    files[stage_a13.MANIFEST] = prior if inverse else combined
    stage_a13.write_package(output, files)
    return profile["id"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package-root", type=Path, required=True)
    parser.add_argument("--output-new", type=Path, required=True)
    parser.add_argument("--receiver-map", type=Path)
    parser.add_argument("--inverse", action="store_true")
    args = parser.parse_args()
    try:
        result = stage(args.package_root, args.output_new, receiver_map=args.receiver_map,
                       inverse=args.inverse)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"REFUSED: {error}\n")
    print(result)


if __name__ == "__main__":
    main()

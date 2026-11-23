"""Validate the Castile source/provider witnesses and build a fresh scratch overlay."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import stat

import crest


FACTIONS = "data/descr_sm_factions.txt"
IMPERIAL = "data/world/maps/campaign/imperial_campaign/descr_strat.txt"
SOURCE = {
    f"authoring/current-source36/{FACTIONS}": (
        82477, "ec79fabea38afd9f8c1856bb2e128a6f1c8bd237033354c1ba461d31703b1ec5"
    ),
    f"authoring/current-source36/{IMPERIAL}": (
        536304, "9d8abcdda65b9242aa9e8742cddcaba9b6596988fb5b92f42ae57798b0851dc5"
    ),
}
# The qualified MSI receiver has its own faction-table pin.
RECEIVER_FACTIONS = (82470, "438c9523b3b3d6d3cb3a5a9eb27188bdb85db8bafdd8b6d815ccb69f5c3c1fa4")
OUTPUTS = {
    crest.target("normal"): "ec42f56c0b4637faf8f661f73d637695dd7bebf98cf4960c8daf6287bda1b8d7",
    crest.target("grey"): "9c4365be5f861c6053e51a0666f5dd78ab3237fe30b74953a790580e22d2bd5c",
    crest.target("roll"): "ae66f881933d6927e0865ccba2c5993b849a907f27142d628c4da0cd580911fb",
    crest.target("select"): "61e7285d0c48818e201dba32b47107a5da8ed23deec1d335bf8e44de2049f44b",
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def ordinary(path, folder):
    info = path.lstat()
    linked = stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400
    require(not linked, f"Linked or reparse path: {path}")
    predicate = stat.S_ISDIR if folder else stat.S_ISREG
    require(predicate(info.st_mode), f"Unexpected path type: {path}")


def find(root, relative, folder=False):
    ordinary(root, folder=True)
    parts = Path(relative).parts
    for index, part in enumerate(parts):
        found = [entry for entry in root.iterdir() if entry.name.casefold() == part.casefold()]
        if not found:
            return None
        require(len(found) == 1 and found[0].name == part, f"Case drift at {root / part}")
        root = found[0]
        ordinary(root, folder or index < len(parts) - 1)
    return root


def read_required(root, relative):
    path = find(root, relative)
    require(path is not None, f"Missing source file: {relative}")
    return path.read_bytes()


def verify_pin(body, length, digest, label):
    require(len(body) == length and sha256(body).hexdigest() == digest, f"Pin differs: {label}")


def meaningful_lines(body):
    return [line.split(b";", 1)[0].strip() for line in body.splitlines()]


def verify_selector(factions, scene):
    slots = [fields[1] for line in meaningful_lines(factions)
             if (fields := line.split()) and fields[0] == b"faction" and len(fields) > 1]
    require(slots.count(b"castile") == slots.count(b"spain") == 1,
            "Expected distinct castile and spain faction declarations")

    lines = meaningful_lines(scene)
    playable = []
    if lines.count(b"playable") == 1:
        start = lines.index(b"playable") + 1
        if b"end" in lines[start:]:
            playable = lines[start:lines.index(b"end", start)]
    actors = [line.split(None, 1)[1].partition(b",")[0] for line in lines
              if re.match(rb"faction[ \t]+[^,]+,", line)]
    require(playable.count(b"castile") == 1 and actors.count(b"castile") == actors.count(b"spain") == 1,
            "Imperial source must have one playable castile and distinct castile/spain faction blocks")


def check_authoring(source_root):
    witnesses = []
    for relative, (length, digest) in SOURCE.items():
        body = read_required(source_root, relative)
        verify_pin(body, length, digest, relative)
        witnesses.append(body)
    verify_selector(*witnesses)


def check_receiver(game_root, mod_root, observed_scene_sha256):
    require(re.fullmatch(r"[0-9a-f]{64}", observed_scene_sha256) is not None,
            "Supply the independently observed normalized Imperial scene SHA-256")
    require(game_root.resolve() != mod_root.resolve(), "Game and mod roots must be distinct")
    factions = read_required(mod_root, FACTIONS)
    verify_pin(factions, *RECEIVER_FACTIONS, "Receiver faction table")
    scene = read_required(mod_root, IMPERIAL)
    require(sha256(scene).hexdigest() == observed_scene_sha256, "Receiver scene pin differs")
    verify_selector(factions, scene)
    for root in (game_root, mod_root):
        check_family(root, applied=False)


def check_family(root, applied):
    directory = find(root, crest.FE48, folder=True)
    require(directory is not None or not applied, f"Missing FE48 directory: {root}")
    entries = list(directory.iterdir()) if directory else []
    for relative, digest in OUTPUTS.items():
        target = Path(relative).name
        stem = target.removesuffix(".tga")
        variants = {f"{stem}{extension}" for extension in (".tga", ".dds", ".tga.dds")}
        found = [entry for entry in entries if entry.name.casefold() in variants]
        if not applied:
            require(not found, f"Occupied Castile path or competing format: {root / relative}")
            continue
        require(len(found) == 1 and found[0].name == target, f"Missing or conflicting state: {target}")
        ordinary(found[0], folder=False)
        verify_pin(found[0].read_bytes(), 13968, digest, relative)


def generate(source_root, game_root, mod_root, observed_scene_sha256, output):
    check_authoring(source_root)
    check_receiver(game_root, mod_root, observed_scene_sha256)
    resolved = output.resolve()
    for root in (source_root, game_root, mod_root):
        physical_root = root.resolve()
        require(resolved != physical_root and not resolved.is_relative_to(physical_root),
                "Output must be outside the authoring, game and mod trees")
    payload = {crest.target(state): crest.render(state) for state in crest.STATES}
    require(payload.keys() == OUTPUTS.keys(), "Unexpected artwork path set")
    for relative, body in payload.items():
        verify_pin(body, 13968, OUTPUTS[relative], relative)
        require(body.startswith(crest.HEADER) and body.endswith(crest.FOOTER), "Wrong TGA format")

    output.mkdir(exist_ok=False)
    (output / crest.FE48).mkdir(parents=True)
    for relative, body in payload.items():
        with (output / relative).open("xb") as stream:
            stream.write(body)
    check_family(output, applied=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    stage = commands.add_parser("stage")
    stage.add_argument("--source-root", required=True, type=Path)
    stage.add_argument("--game-root", required=True, type=Path)
    stage.add_argument("--mod-root", required=True, type=Path)
    stage.add_argument("--observed-scene-sha256", required=True)
    stage.add_argument("--output-new", required=True, type=Path)
    for check in ("check-before", "check-after"):
        commands.add_parser(check).add_argument("root", type=Path)
    args = parser.parse_args()
    try:
        if args.action == "stage":
            generate(args.source_root, args.game_root, args.mod_root, args.observed_scene_sha256,
                     args.output_new)
        else:
            check_family(args.root, applied=args.action == "check-after")
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Held: {exc}\n")
    print(json.dumps({
        "result": "CASTILE_LOOSE_PATHS_ABSENT" if args.action == "check-before" else "EXACT_FOUR_LOOSE_FILES",
        "paths": {path: {"bytes": 13968, "sha256": digest} for path, digest in OUTPUTS.items()},
    }, indent=2))


if __name__ == "__main__":
    main()

"""Replay only the exact post-Ouche Norwich scene in fresh scratch."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
FOLDER = "integration/norwich-town-militia-v1"
PINS = FOLDER + "/PINS.json"
REPLAY = FOLDER + "/replay.py"
PROFILE_PINS = FOLDER + "/POST-OUCHE-PINS.json"
ATLAS = FOLDER + "/POST-OUCHE-ATLAS-READBACK.json"
OUCHE = "integration/pays-d-ouche-woodland-v1/NATIVE-ACCEPTED.json"
WENLOCK = "integration/wenlock-wyre-woodland-v1/SOURCE-REVIEW.json"
GROUND = "data/world/maps/base/map_ground_types.tga"
REGIONS = "data/world/maps/base/map_regions.tga"
DESCR_REGIONS = "data/world/maps/base/descr_regions.txt"
PROFILE = "msi-post-ouche"
PROFILE_SHA256 = "a98289429af327f8efaf8bcc5b664832d5ddc197a4a289dfd20fdc3f3010ef31"


def need(condition, message):
    if not condition:
        raise ValueError(message)


def checked_bytes(root, relative, expected):
    path = root / relative
    need(path.resolve(strict=True) == path and path.is_file(), f"Unsafe source evidence path: {relative}")
    raw = path.read_bytes()
    need(sha256(raw).hexdigest() == expected, f"Source evidence differs: {relative}")
    return raw


def identity(data):
    return data["bytes"], data["sha256"]


def checked_profile(repo):
    profile = json.loads(checked_bytes(repo, PROFILE_PINS, PROFILE_SHA256))
    need(profile["schema"] == "dlva-norwich-msi-post-ouche/1" and profile["profile"] == PROFILE,
         "Unknown Norwich post-Ouche profile")
    source = profile["source_pins_sha256"]
    need(set(source) == {PINS, REPLAY, OUCHE, ATLAS, WENLOCK}, "Profile authority set differs")
    frozen = {path: checked_bytes(repo, path, digest) for path, digest in source.items()}
    norwich, ouche, atlas, wenlock = (json.loads(frozen[p]) for p in (PINS, OUCHE, ATLAS, WENLOCK))
    scene, ground, native = profile["scene"], profile["ground"], profile["native_binding"]
    observed = atlas["declared_provider_pins"]
    qa = norwich["native_qa"]
    need(qa["candidate"] == native["candidate"] == "B85"
         and qa["one_card"]["B85"] == "Town Militia"
         and qa["ordinary_round"] == "Spring to Summer" and qa["same_process_main_menu_reload"] == "PASS"
         and qa["protected_existing_saves"] == 5 and scene == norwich["msi_scene"],
         "B85 native acceptance or the exact Norwich scene pair differs")
    original = wenlock["original_packet"]
    need(original["sha256"] == native["atlas_source_sha256"]
         and atlas["norwich_receipt_sha256"] == native["norwich_readback_receipt_sha256"]
         and observed[scene["path"]] == scene["before"]["sha256"]
         and wenlock["norwich"]["before"] == scene["before"]
         and wenlock["norwich"]["after"] == scene["after"],
         "Atlas scene and native evidence link differ")
    need(observed[GROUND] == ground["sha256"] == ouche["installed_ground_sha256"]
         and atlas["ground_sha256"]["A"] == ground["sha256"]
         and ouche["restored_before_installation"] is True
         and ouche["baseline_ground_sha256"] == profile["archived_ground"]["sha256"],
         "Accepted post-Ouche ground or its archived predecessor differs")
    need((len(frozen[REPLAY]), source[REPLAY]) == identity(norwich["replay"]),
         "Archived Norwich recipe pin differs")

    # Reuse the archived parser and transformation from the exact verified bytes.
    archived = {"__name__": "norwich_archived_replay", "__file__": str(repo / REPLAY)}
    exec(compile(frozen[REPLAY], str(repo / REPLAY), "exec"), archived)
    relative, offset, before, after = archived["PROFILES"]["msi"]
    providers = {name: tuple(value) for name, value in archived["PROVIDERS"].items()}
    need(relative.as_posix() == scene["path"] and offset == scene["token_offset_zero_based"]
         and before == identity(scene["before"]) and after == identity(scene["after"]),
         "Archived Norwich scene transform differs")
    need(providers[GROUND] == identity(profile["archived_ground"]) != identity(ground)
         and providers[GROUND][0] == ground["bytes"]
         and providers[REGIONS][1] == observed[REGIONS]
         and providers[DESCR_REGIONS][1] == observed[DESCR_REGIONS],
         "Exact map provider authority differs")
    providers[GROUND] = identity(ground)
    return profile, providers, archived


def verify_providers(root, providers, archived):
    for name, expected in providers.items():
        body = archived["read"](root, Path(name))
        need(archived["pin"](body) == expected, f"Exact post-Ouche provider pin differs: {name}")
        if name == REGIONS:
            archived["check_marker"](body)


def prepare(root, contract, *, inverse=False, staged_scene_root=None):
    profile, providers, archived = contract
    scene = Path(profile["scene"]["path"])
    need(staged_scene_root is None or inverse, "A separate staged scene is for inverse only")
    if staged_scene_root is not None:
        need(archived["pin"](archived["read"](root, scene)) == identity(profile["scene"]["before"]),
             "Separate inverse requires the original pinned scene in the provider root")
    source = archived["read"](staged_scene_root or root, scene)
    output = archived["replay"](source, "msi", inverse=inverse)
    verify_providers(root, providers, archived)
    return scene, source, output


def emit_scratch(stage, roots, scene, output):
    stage = stage.absolute()
    need(stage.resolve() == stage and "steamapps" not in {p.casefold() for p in stage.parts}
         and all(stage != root and stage not in root.parents and root not in stage.parents for root in roots),
         "Output must be fresh scratch outside source roots and Steam")
    stage.mkdir()
    target = stage / scene
    target.parent.mkdir(parents=True)
    with target.open("xb") as stream:
        need(stream.write(output) == len(output), "Short scratch output write")
    need(target.read_bytes() == output, "Scratch output readback differs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--inverse", action="store_true")
    parser.add_argument("--staged-scene-root", type=Path, help="Exact forward scratch scene, for inverse only")
    parser.add_argument("--output-new", type=Path)
    args = parser.parse_args()
    try:
        contract = checked_profile(HERE.parents[1])
        root = args.source_root.resolve(strict=True)
        staged = args.staged_scene_root.resolve(strict=True) if args.staged_scene_root else None
        scene, source, output = prepare(root, contract, inverse=args.inverse, staged_scene_root=staged)
        if args.output_new is not None:
            emit_scratch(args.output_new, [root] + ([staged] if staged else []), scene, output)
        print(json.dumps({"status": "PINNED_NORWICH_REPLAY", "profile": PROFILE,
                          "path": scene.as_posix(), "inverse": args.inverse,
                          "input_sha256": sha256(source).hexdigest(), "output_sha256": sha256(output).hexdigest(),
                          "providers_checked": len(contract[1]), "native_acceptance": "B85"}, indent=2))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"HOLD: {error}\n")


if __name__ == "__main__":
    main()

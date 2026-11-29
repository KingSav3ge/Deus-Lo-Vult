"""Verify accepted replay sources and read-only receiver checkpoints."""

import argparse
import ast
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat

HERE = Path(__file__).resolve().parent
BASE = "6b941530b4b7ba34a1fd192214434c2f340aeb6e"
TREE = "87a4dc30822adaa6b6d53bdbcc26d16a60092dd9"
GROUND = "data/world/maps/base/map_ground_types.tga"
SCENE = "data/world/maps/campaign/imperial_campaign/descr_strat.txt"
AUTHORING = "reports/source36-sync/AUTHORING-INPUTS.json"
EXPORTER = "tools/export_current_authoring_source.py"
GUADALCANAL = "integration/iberia-phase1-guadalcanal-ground-v1/replay.py"
FE48 = "data/menu/symbols/fe_buttons_48/"
IRELAND_ART = {FE48 + f"symbol48_ireland{suffix}.tga" for suffix in ("", "_grey", "_roll", "_select")}
PACKETS = {
    "ouche": ("pays-d-ouche-woodland-v1", ("OUCHE-LEDGER.json", "NATIVE-ACCEPTED.json", "replay.py")),
    "norwich": ("norwich-town-militia-v1", ("PINS.json", "replay.py", "POST-OUCHE-PINS.json",
                                           "POST-OUCHE-ATLAS-READBACK.json", "replay_post_ouche.py")),
    "ireland": ("ireland-fe48-v1", ("RELEASE.json", "NATIVE-ACCEPTED.json", "build_ireland_fe48.py")),
    "wenlock": ("wenlock-wyre-woodland-v1", ("WENLOCK-LEDGER.json", "NATIVE-ACCEPTED.json", "SOURCE-REVIEW.json", "replay.py")),
    "exeter": ("exeter-town-militia-v1", ("PINS.json", "NATIVE-ACCEPTED.json", "replay.py")),
}
ORDER = tuple(PACKETS)
NOVGOROD_DIR = "integration/novgorod-fe48-v1/"
NOVGOROD_SOURCES = ("RELEASE.json", "NATIVE-ACCEPTED.json", "build_novgorod_fe48.py")
NOVGOROD_ART = {FE48 + f"symbol48_novgorod{suffix}.tga" for suffix in ("", "_grey", "_roll", "_select")}
OPENING_CHAIN_SHA256 = "9730482cd2483c50f6d089bdd1a466b128d03fe9f83f5bd2f03a0c44628b2469"
OPENING_PACKETS = {
    "eberhard": ("eberhard-opening-placement-v1", "PATCH.json"),
    "kendal": ("kendal-town-militia-v1", "PINS.json"),
    "chester": ("chester-town-militia-v1", "PATCH.json"),
}


def need(condition, message):
    if not condition:
        raise ValueError(message)


def packet_path(step, name):
    folder, files = PACKETS[step]
    need(name in files, f"Unknown packet role: {step}/{name}")
    return f"integration/{folder}/{name}"


def source_paths():
    return {AUTHORING, EXPORTER, GUADALCANAL} | {NOVGOROD_DIR + n for n in NOVGOROD_SOURCES} | {
        packet_path(step, name) for step, (_, files) in PACKETS.items() for name in files
    }


def path_under(root, relative):
    parts = PurePosixPath(relative)
    need(parts.parts and not parts.is_absolute() and ".." not in parts.parts
         and "\\" not in relative and ":" not in relative and parts.as_posix() == relative,
         f"Invalid repository-relative path: {relative}")
    path = root.joinpath(*parts.parts)
    need(path.resolve() == path, f"Aliased path refused: {relative}")
    return path


def pin(body):
    return {"bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}


def stable_pin(path):
    def stamp(info):
        return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)

    named = path.lstat()
    need(stat.S_ISREG(named.st_mode), f"Expected a regular file: {path}")
    h = hashlib.sha256()
    total = 0
    with path.open("rb") as stream:
        opened = os.fstat(stream.fileno())
        need(os.path.samestat(named, opened), f"File identity changed: {path}")
        while chunk := stream.read(1024 * 1024):
            h.update(chunk)
            total += len(chunk)
        need(stamp(os.fstat(stream.fileno())) == stamp(opened)
             and stamp(path.lstat()) == stamp(named) and total == opened.st_size,
             f"File changed while hashing: {path}")
    return {"bytes": total, "sha256": h.hexdigest()}


def load_sources(root, expected, allowed=None):
    need(set(expected) == (source_paths() if allowed is None else allowed),
         "Replay index source allowlist differs")
    sources = {}
    for relative, declared in sorted(expected.items()):
        path = path_under(root, relative)
        need(path.stat().st_size == declared["bytes"] <= 1024 * 1024,
             f"Source size differs: {relative}")
        raw = path.read_bytes()
        need(pin(raw) == declared, f"Source packet differs: {relative}")
        sources[relative] = raw
    return sources


def literal(body, key):
    for statement in ast.parse(body).body:
        if isinstance(statement, ast.Assign) and any(isinstance(target, ast.Name) and target.id == key
                                                      for target in statement.targets):
            return ast.literal_eval(statement.value)
    raise ValueError(f"Missing declared source binding: {key}")


def sized(pair):
    size, sha = pair
    return {"bytes": size, "sha256": sha}


def file_pin(value):
    return {k: value[k] for k in ("bytes", "sha256")}


def derive(sources):
    def read(step, name):
        return json.loads(sources[packet_path(step, name)])

    ireland = read("ireland", "RELEASE.json")
    ireland_qa = read("ireland", "NATIVE-ACCEPTED.json")
    ouche = read("ouche", "OUCHE-LEDGER.json")
    ouche_qa = read("ouche", "NATIVE-ACCEPTED.json")
    norwich = read("norwich", "PINS.json")
    wenlock = read("wenlock", "WENLOCK-LEDGER.json")
    wenlock_qa = read("wenlock", "NATIVE-ACCEPTED.json")
    exeter = read("exeter", "PINS.json")
    exeter_qa = read("exeter", "NATIVE-ACCEPTED.json")

    selected = json.loads(sources[AUTHORING])["files"]
    size = selected[GROUND]["bytes"]
    terrain = lambda sha: {"bytes": size, "sha256": sha}
    authored_scene = file_pin(selected[SCENE])
    authored_ground = file_pin(selected[GROUND])
    old_ground = ouche["receiver_ground_sha256"]
    last_ground = wenlock["receiver_ground_sha256"]
    msi = norwich["msi_scene"]
    exeter_msi = exeter["profiles"]["msi"]
    pre_scene, norwich_scene = file_pin(msi["before"]), file_pin(msi["after"])
    exeter_scene = sized(exeter_msi["after"])
    art = {path: file_pin(value["after"]) for path, value in ireland["files"].items()}

    need(set(art) == IRELAND_ART and not set(art) & set(selected)
         and all(v["before"] == "loose destination absent in verified control" for v in ireland["files"].values()),
         "Ireland requires the four accepted loose destinations and exact vacancy")
    need(ireland["status"] == "native-tested-and-installed"
         and all(ireland_qa[k] is True for k in ("normal", "hover", "selected"))
         and ireland_qa["scene_sha256"] == norwich_scene["sha256"],
         "Ireland evidence or post-Norwich scene differs")
    need(ouche_qa["restored_before_installation"] is True and ouche_qa["compiled_classes_changed"] == 70
         and old_ground["A"] == old_ground["A_prime"] == ouche_qa["baseline_ground_sha256"]
         and old_ground["B"] == ouche_qa["installed_ground_sha256"] == last_ground["A"],
         "Pays d’Ouche installed transition differs")
    need(last_ground["A"] == last_ground["A_prime"] == wenlock_qa["baseline_ground_sha256"]
         and last_ground["B"] == wenlock_qa["candidate_ground_sha256"]
         and wenlock_qa["compiled_ground_classes_changed"] == 30 and wenlock_qa["installed_on_msi"] is True,
         "Wenlock installed transition differs")
    need(ouche["receiver_provider_sha256"][SCENE] == pre_scene["sha256"]
         and wenlock["receiver_provider_sha256"][SCENE] == norwich_scene["sha256"]
         and wenlock["receiver_provider_sha256"][GROUND] == last_ground["A"]
         and ouche["receiver_provider_sha256"][GROUND] == old_ground["A"],
         "Woodland cross-provider predecessor differs")
    need(msi["path"] == SCENE and norwich["native_qa"]["one_card"]["B85"] == "Town Militia"
         and norwich["native_qa"]["same_process_main_menu_reload"] == "PASS"
         and pin(sources[packet_path("norwich", "replay.py")]) == file_pin(norwich["replay"]),
         "Norwich evidence or recipe bytes differ")
    norwich_guard = packet_path("norwich", "replay_post_ouche.py")
    profile_path = packet_path("norwich", "POST-OUCHE-PINS.json")
    profile = read("norwich", "POST-OUCHE-PINS.json")
    atlas = read("norwich", "POST-OUCHE-ATLAS-READBACK.json")
    need(pin(sources[profile_path])["sha256"] == literal(sources[norwich_guard], "PROFILE_SHA256")
         and all(pin(sources[path])["sha256"] == sha for path, sha in profile["source_pins_sha256"].items()),
         "Post-Ouche Norwich profile or authority differs")
    providers = {p: sized(v) for p, v in literal(sources[packet_path("norwich", "replay.py")], "PROVIDERS").items()}
    archived = providers[GROUND]
    need(archived == profile["archived_ground"] == terrain(old_ground["A"])
         and archived != profile["ground"] == terrain(old_ground["B"])
         and atlas["declared_provider_pins"][GROUND] == profile["ground"]["sha256"]
         and atlas["declared_provider_pins"][SCENE] == pre_scene["sha256"]
         and profile["scene"] == msi and profile["native_binding"]["candidate"] == "B85"
         and atlas["norwich_receipt_sha256"] == profile["native_binding"]["norwich_readback_receipt_sha256"],
         "Norwich B85 post-Ouche scene and ground join differs")
    providers[GROUND] = profile["ground"]
    need(sized(exeter_msi["before"]) == norwich_scene and exeter_msi["norwich_unit"] == "Town Militia"
         and sized(exeter["msi_providers"][GROUND]) == terrain(last_ground["B"])
         and exeter_qa["status"] == "native-tested-and-installed"
         and exeter_qa["pre_exeter_scene_sha256"] == norwich_scene["sha256"]
         and exeter_qa["installed_scene_sha256"] == exeter_scene["sha256"],
         "Exeter native scene or Wenlock ground join differs")
    novgorod = json.loads(sources[NOVGOROD_DIR + "RELEASE.json"])
    novgorod_qa = json.loads(sources[NOVGOROD_DIR + "NATIVE-ACCEPTED.json"])
    novgorod_rows = novgorod["addition_and_exact_inverse_scope"]
    novgorod_art = {row["path"]: file_pin(row["after"]) for row in novgorod_rows}
    need(len(novgorod_rows) == len(NOVGOROD_ART) and set(novgorod_art) == NOVGOROD_ART
         and not set(novgorod_art) & (set(art) | set(selected))
         and all(row["before"] == "absent" for row in novgorod_rows)
         and novgorod["status"] == "native-tested-and-installed"
         and all(novgorod_qa[k] is True for k in ("normal", "hover", "selected", "permanent_install_confirmed"))
         and novgorod["installed_scene_sha256"] == exeter_scene["sha256"],
         "Separable Novgorod endpoint or native context differs")
    need(file_pin(norwich["source_scene"]["before"]) == authored_scene
         and sized(exeter["profiles"]["main"]["before"]) == authored_scene
         and exeter["profiles"]["main"]["norwich_unit"] == "Peasants",
         "The two selected authoring opt-ins must retain their separate base")
    guad = sources[GUADALCANAL]
    need(literal(guad, "BEFORE") == authored_ground["sha256"] and literal(guad, "SIZE") == size
         and literal(sources[EXPORTER], "TERRAIN_RECIPE") == GUADALCANAL,
         "The legacy ground delta authority differs")
    legacy_delta = terrain(literal(guad, "AFTER"))
    need(legacy_delta["sha256"] not in {*old_ground.values(), *last_ground.values()},
         "Legacy and accepted runtime ground epochs must stay separate")

    guards = {
        "ouche": {"entrypoint": packet_path("ouche", "replay.py"), "mode": "read-only"},
        "norwich": {"entrypoint": norwich_guard, "profile": profile["profile"],
                    "mode": "read-only preflight or fresh scratch"},
        "ireland": {"entrypoint": packet_path("ireland", "build_ireland_fe48.py"), "mode": "fresh scratch"},
        "wenlock": {"entrypoint": packet_path("wenlock", "replay.py"), "mode": "read-only"},
        "exeter": {"entrypoint": packet_path("exeter", "replay.py"), "profile": "msi", "mode": "read-only preflight"},
    }
    changes = {
        "ouche": {GROUND: terrain(old_ground["B"])},
        "norwich": {SCENE: norwich_scene},
        "ireland": art,
        "wenlock": {GROUND: terrain(last_ground["B"])},
        "exeter": {SCENE: exeter_scene},
    }
    checks = {
        "ouche": ({p: {"sha256": h} for p, h in ouche["receiver_provider_sha256"].items()},
                  {str(PurePosixPath(GROUND).parent / p): ns for p, ns in ouche["receiver_height_mtime_ns"].items()}),
        "norwich": (providers, {}),
        "ireland": ({"data/descr_sm_factions.txt": {"sha256": ireland_qa["descriptor_sha256"]},
                     ireland["local_donor"]["path"]: file_pin(ireland["local_donor"])}, {}),
        "wenlock": ({p: {"sha256": h} for p, h in wenlock["receiver_provider_sha256"].items()},
                    {str(PurePosixPath(GROUND).parent / p): ns for p, ns in wenlock["height_provider_mtime_ns"].items()}),
        "exeter": ({p: sized(v) for p, v in exeter["msi_providers"].items()}, {}),
    }
    state = {GROUND: terrain(old_ground["A"]), SCENE: pre_scene, **{path: None for path in sorted(art)}}
    checkpoints = {"post-comminges": state.copy()}
    previous = "post-comminges"
    stages = {}
    for step in ORDER:
        stages[step] = {"from": previous, "to": step, "changes": changes[step],
                        "packet": [packet_path(step, n) for n in PACKETS[step][1]], "guard": guards[step],
                        "route": "run_packet_guard"}
        state.update(changes[step])
        checkpoints[step] = state.copy()
        previous = step
    model = {
        "legacy_selected_authoring": {
            "scene": {"provider": selected[SCENE]["repository_path"], **authored_scene},
            "ground": {"provider": selected[GROUND]["repository_path"], **authored_ground},
            "separate_guadalcanal_delta": {"provider": f"runtime-delta/{GROUND}", **legacy_delta},
            "ireland_fe48_outputs_selected": [],
            "independent_scene_opt_ins": {
                "norwich": file_pin(norwich["source_scene"]["after"]),
                "exeter": sized(exeter["profiles"]["main"]["after"]),
            },
            "composed_scene_pin_available": False,
        },
        "accepted_runtime": {
            "order": list(ORDER), "stages": stages, "checkpoints": checkpoints,
            "archived_norwich_ground": archived,
            "separable_art_endpoints": {
                "novgorod-art": {"paths": novgorod_art, "native_scene": exeter_scene,
                                 "packet": [NOVGOROD_DIR + n for n in NOVGOROD_SOURCES]},
            },
            "final_checkpoint": "exeter",
        },
    }
    return model, checks


def read_index(repo, *, expected=None):
    raw = (HERE / "INDEX.json").read_bytes()
    need(expected is None or pin(raw) == expected, "Predecessor replay index differs")
    document = json.loads(raw)
    need(document["schema"] == "dlva-accepted-runtime-replay-index/1"
         and document["base_commit"] == BASE and document["base_tree"] == TREE,
         "Replay index source epoch differs")
    model, checks = derive(load_sources(repo, document["source_pins"]))
    need(model == document["model"], "Replay index disagrees with the pinned accepted packets")
    return model, checks


def opening_path(step, member):
    folder, _ = OPENING_PACKETS[step]
    return f"integration/{folder}/{member}"


def derive_opening(sources, exeter_scene, exeter_providers):
    packets = {}
    for step, (_, recipe) in OPENING_PACKETS.items():
        packets[step] = (
            json.loads(sources[opening_path(step, recipe)]),
            json.loads(sources[opening_path(step, "NATIVE-ACCEPTED.json")]),
        )
    eberhard, eberhard_qa = packets["eberhard"]
    kendal, kendal_qa = packets["kendal"]
    chester, chester_qa = packets["chester"]
    checkpoints = {
        "exeter": exeter_scene,
        "eberhard": eberhard["after"],
        "kendal": sized(kendal["kendal_candidate"]),
        "chester": sized(chester["after"]),
    }
    need(eberhard["target"] == kendal["target"] == chester["path"] == SCENE
         and eberhard["before"] == exeter_scene
         and sized(kendal["virtual_after_exeter"]) == checkpoints["eberhard"]
         and sized(chester["before"]) == checkpoints["kendal"]
         and len({p["sha256"] for p in checkpoints.values()}) == len(checkpoints),
         "Opening scene chain does not join")
    need(eberhard_qa["status"] == "native-tested-and-installed"
         and eberhard_qa["output_sha256"] == checkpoints["eberhard"]["sha256"]
         and kendal_qa["status"] == "installed-readback-verified"
         and kendal_qa["tested_before"] == checkpoints["eberhard"]["sha256"]
         and kendal_qa["tested_and_installed_after"] == checkpoints["kendal"]["sha256"]
         and chester_qa["status"] == "installed_readback_verified"
         and chester_qa["baseline"] == checkpoints["kendal"]["sha256"]
         and chester_qa["tested_and_installed"] == checkpoints["chester"]["sha256"],
         "Opening native receipt disagrees with the scene chain")

    providers = dict(exeter_providers)
    for group in (eberhard["protected"], {p: sized(v) for p, v in kendal["providers"].items()}):
        for path, expected in group.items():
            need(providers.setdefault(path, expected) == expected, f"Opening provider conflict: {path}")
    need(len(providers) == 57 and SCENE not in providers, "Opening provider scope differs")

    stages = {}
    previous = "exeter"
    for step in OPENING_PACKETS:
        stages[step] = {
            "from": previous, "to": step, "before": checkpoints[previous], "after": checkpoints[step],
            "entrypoint": opening_path(step, "replay.py"),
        }
        previous = step
    return checkpoints, stages, providers


def read_opening_chain(repo):
    raw = (HERE / "OPENING-CHAIN.json").read_bytes()
    need(pin(raw)["sha256"] == OPENING_CHAIN_SHA256, "Opening continuation manifest differs")
    document = json.loads(raw)
    model, checks = read_index(repo, expected=document["predecessor_index"])
    allowed = {opening_path(step, member) for step, (_, recipe) in OPENING_PACKETS.items()
               for member in (recipe, "NATIVE-ACCEPTED.json", "replay.py")}
    sources = load_sources(repo, document["source_pins"], allowed)
    exeter_scene = model["accepted_runtime"]["checkpoints"]["exeter"][SCENE]
    checkpoints, stages, providers = derive_opening(sources, exeter_scene, checks["exeter"][0])
    return {
        "source_base": document["base_commit"],
        "source_tree": document["base_tree"],
        "target": SCENE,
        "forward_order": list(stages),
        "inverse_order": list(reversed(stages)),
        "stages": stages,
        "checkpoints": checkpoints,
        "protected_provider_count": len(providers),
    }, providers


def observe(root, relative, expected, observed):
    if relative in observed:
        return observed[relative]
    path = path_under(root, relative)
    if expected is None:
        siblings = path.parent.iterdir() if path.parent.is_dir() else ()
        need(not any(p.name.casefold() == path.name.casefold() for p in siblings),
             f"Expected a vacant loose destination: {relative}")
        observed[relative] = (None, None)
    else:
        before = path.lstat().st_mtime_ns
        value = stable_pin(path)
        need(path.lstat().st_mtime_ns == before, f"Timestamp changed while reading: {relative}")
        observed[relative] = value, before
    return observed[relative]


def match(root, requirements, observed):
    for relative, expected in requirements.items():
        actual, _ = observe(root, relative, expected, observed)
        same = actual is None if expected is None else (
            actual is not None and all(actual.get(k) == v for k, v in expected.items()))
        need(same, f"Stale checkpoint or provider: {relative}")


def verify_receiver(root, model, checks, *, checkpoint=None, step=None):
    runtime = model["accepted_runtime"]
    checkpoints = runtime["checkpoints"]
    observed = {}
    if step is None:
        endpoints = runtime["separable_art_endpoints"]
        if checkpoint in endpoints:
            match(root, endpoints[checkpoint]["paths"], observed)
            return {"status": "MATCHED_SEPARABLE_ART_ENDPOINT", "checkpoint": checkpoint,
                    "checked_files": len(observed)}
        need(checkpoint in checkpoints, f"Unknown checkpoint: {checkpoint}")
        match(root, checkpoints[checkpoint], observed)
        return {"status": "MATCHED_TRANCHE_CHECKPOINT", "checkpoint": checkpoint, "checked_files": len(observed)}
    need(step in runtime["stages"], f"Unknown step: {step}")
    start = runtime["stages"][step]["from"]
    match(root, checkpoints[start], observed)
    providers, times = checks[step]
    match(root, providers, observed)
    for path, mtime in times.items():
        need(observed[path][1] == mtime, f"Stale height-provider timestamp: {path}")
    return {"status": "MATCHED_TRANCHE_INPUTS", "step": step, "checkpoint": start,
            "checked_files": len(observed), "published_packet_guard_required": True,
            "guard": runtime["stages"][step]["guard"]}


def verify_opening_receiver(root, chain, providers, *, checkpoint=None, step=None):
    need((checkpoint is None) != (step is None), "Choose one opening checkpoint or next step")
    stages = chain["stages"]
    if step is not None:
        need(step in stages, f"Unknown opening step: {step}")
        checkpoint = stages[step]["from"]
    need(checkpoint in chain["checkpoints"], f"Unknown opening checkpoint: {checkpoint}")
    scene = {SCENE: chain["checkpoints"][checkpoint]}
    match(root, scene, {})
    match(root, providers, {})
    match(root, scene, {})
    result = {"status": "MATCHED_OPENING_CHECKPOINT", "checkpoint": checkpoint,
              "scene": scene[SCENE], "checked_files": len(providers) + 1}
    if step is not None:
        result.update(status="MATCHED_OPENING_INPUTS", step=step, stage=stages[step],
                      published_packet_guard_required=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=HERE.parents[1])
    parser.add_argument("--receiver", type=Path, help="Explicit existing receiver to hash read-only")
    parser.add_argument("--opening-chain", action="store_true", help="Select the post-Exeter opening continuation")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--checkpoint")
    mode.add_argument("--next", dest="step")
    args = parser.parse_args()
    try:
        need(bool(args.receiver) == bool(args.checkpoint or args.step),
             "Use --receiver together with exactly one of --checkpoint or --next")
        repo = args.repo.resolve(strict=True)
        if args.opening_chain:
            chain, providers = read_opening_chain(repo)
            if args.receiver:
                root = args.receiver.absolute()
                need(root.resolve(strict=True) == root and root.is_dir(), "Expected an unaliased receiver root")
                result = verify_opening_receiver(root, chain, providers, checkpoint=args.checkpoint, step=args.step)
            else:
                result = {"status": "OPENING_INDEX_VERIFIED", **chain}
        elif args.receiver:
            model, checks = read_index(repo)
            result = verify_receiver(args.receiver.resolve(strict=True), model, checks,
                                     checkpoint=args.checkpoint, step=args.step)
        else:
            model, _ = read_index(repo)
            result = {"status": "INDEX_VERIFIED", "source_base": BASE,
                      "order": model["accepted_runtime"]["order"],
                      "norwich_profile": model["accepted_runtime"]["stages"]["norwich"]["guard"]["profile"]}
        print(json.dumps(result, indent=2))
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(json.dumps({"status": "REFUSED", "reason": str(error)}))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

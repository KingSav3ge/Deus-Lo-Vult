"""Read pinned Alpha 1.3 metadata and print the twelve religion provider rows."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

BASE = "15c717beca42acafc4f2a7b1f1126d73d89587dd"
TREE = "7b040f183e1e13959ffb4ef2cbceb5252ef4d768"
DESCRIPTOR = "data/descr_religions.txt"
INHERITED = "reports/dlva-cycle1/DLVA-FIVE-INHERITED-RELIGION-PIPS-EVIDENCE.json"
PACK = "reports/dlva-cycle3/assets-packed-pips/PACK-MEMBERSHIP.json"
ART = "integration/reconciliation-v2/religion-art/ART-RECEIPT.json"
PROJECTION = "projection-B/EXPECTED-MOD-FILE-MAP71.json"
CAPTURE = "capture/PROVIDERS.json"
MOD_PREFIX = "mods/Deus_Lo_Vult_Ascendance_Beta_1180/"
PINS = {
    DESCRIPTOR: (857, "2d240628e6b481615c136ee266c76bf6eea9780c2698c10997b1b9c066b1c8d9"),
    INHERITED: (3067, "70c40e129a3fdc5c5296cbd5c736569a402e0cf9167888746dd59961baa79433"),
    PACK: (5454, "ed231668c200c329e1706c6bdfc3a408d05b33e502bcf1a33053f7d9d7152f40"),
    ART: (2334, "dc948fbed1b032a804d0017e337f921aedf480b23551737862f609a0d90a0c0d"),
    PROJECTION: (3475940, "a9935323a0d97396ac4bc80b52e79c79a6a8ff057af5035ad8a9e4d0cc5a60fb"),
    CAPTURE: (29885043, "6b95ec7f26bb70a8dfb2193682538350a00b330225bcd57c3dea34f13edddce4"),
}


class Refused(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Refused(reason)


def pin(raw):
    return len(raw), hashlib.sha256(raw).hexdigest()


def body_pin(row):
    size, sha = row["bytes"], row["sha256"]
    require(type(size) is int and size > 0 and re.fullmatch(r"[a-f0-9]{64}", sha), "invalid body pin")
    return {"bytes": size, "sha256": sha}


def load_json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, f"duplicate JSON key {key}")
            result[key] = value
        return result

    return json.loads(raw, object_pairs_hook=unique)


def descriptor_routes(raw):
    lines = [line.strip() for line in raw.decode("ascii").splitlines() if line.strip()]
    require(lines[:2] == ["religions", "{"] and "}" in lines, "invalid religion registry")
    end = lines.index("}")
    keys = lines[2:end]
    require(len(keys) == len(set(keys)) == 12, "missing or duplicate religion registry key")
    routes = {}
    paths = set()
    records = lines[end + 1:]
    require(len(records) == 4 * len(keys), "missing or extra religion descriptor block")
    for start in range(0, len(records), 4):
        header, opening, path_row, closing = records[start:start + 4]
        match = re.fullmatch(r"religion ([a-z][a-z0-9_]*)", header)
        route = re.fullmatch(r"pip_path[ \t]+(ui/pips/pip_[A-Za-z0-9_]+\.tga)", path_row)
        require(match and route and opening == "{" and closing == "}", "invalid pip descriptor block")
        key, path = match[1], route[1]
        require(key in keys and key not in routes, f"unexpected or duplicate religion block {key}")
        require(path.casefold() not in paths, f"duplicate descriptor path {path}")
        paths.add(path.casefold())
        routes[key] = path
    return {key: routes[key] for key in keys}


def lfs_pin(raw):
    match = re.fullmatch(
        rb"version https://git-lfs.github.com/spec/v1\noid sha256:([a-f0-9]{64})\nsize ([1-9][0-9]*)\n",
        raw,
    )
    require(match is not None, "expected a canonical Git LFS pointer")
    return {"bytes": int(match[2]), "sha256": match[1].decode("ascii")}


def exact_entries(entries, targets):
    """Retain exact targeted rows and reject any differently cased alias."""
    names = {path.casefold(): path for path in targets}
    retained = {}
    for path, value in entries.items():
        expected = names.get(path.casefold())
        if expected is not None:
            require(path == expected, f"case alias for {expected}: {path}")
            retained[path] = value
    return retained


def coverage(descriptor, inherited, pack, art, loose, projection, capture):
    routes = descriptor_routes(descriptor)
    authored = art["icons"]
    historical = {key: (literal, path, {"bytes": size, "sha256": sha})
                  for key, literal, path, size, sha in inherited["pips"]}
    require(len(historical) == len(inherited["pips"]) == 5 and len(authored) == 7,
            "incomplete or duplicate provider evidence")
    require(not historical.keys() & authored.keys()
            and set(routes) == historical.keys() | authored.keys(), "missing or overlapping provider key")
    require(pack["status"] == "MSI_REPORTED_VERIFIED_PACK_MEMBERSHIP_ONLY",
            "unexpected packed evidence basis")
    reference = pack["historical_reference"]
    require(reference["path"] == INHERITED and (reference["bytes"], reference["sha256"]) == PINS[INHERITED],
            "packed evidence references a different historical pin")
    pointer_paths = {f"data/{routes[key]}" for key in authored}
    require(set(loose) == pointer_paths, "missing authored LFS pointer or unexpected loose path/layer")

    pack_path = pack["game_pack"]["path"]
    container = body_pin(pack["game_pack"])
    scope = pack["msi_readback_scope"]
    require(pack_path == scope["selected_paths_found_only_in"] == "packs/data_2.pack"
            and pack["game_pack"]["staged_copy_matches_active_game_pack_sha256"] is True
            and scope["staged_mod_pack_names"] == []
            and scope["staged_mod_loose"] == scope["staged_game_loose"] == "absent for all five",
            "unexpected inherited archive or staged provider layer")
    members = {row["key"]: row for row in pack["members"]}
    require(len(members) == len(pack["members"]) == 5 and members.keys() == historical.keys(),
            "missing, duplicated or wrong-layer packed member")
    require(len({row["path"].casefold() for row in members.values()}) == 5,
            "duplicate packed member path")

    paths = {f"data/{literal}" for literal in routes.values()}
    authored_map = exact_entries(projection["files"], paths | {DESCRIPTOR})
    captured_mod = exact_entries(capture["files"], {
        MOD_PREFIX + path for path in paths | {DESCRIPTOR}
    })
    captured_game = exact_entries(capture["files"], paths | {pack_path})
    require(set(authored_map) == pointer_paths | {DESCRIPTOR}
            and set(captured_mod) == {MOD_PREFIX + path for path in pointer_paths | {DESCRIPTOR}},
            "missing authored mod-loose asset or unexpected mod-loose override")
    size, sha = pin(descriptor)
    require(authored_map[DESCRIPTOR] == captured_mod[MOD_PREFIX + DESCRIPTOR]["body"]
            == {"bytes": size, "sha256": sha}, "selected descriptor provenance mismatch")
    require(captured_game[pack_path]["body"] == container, "historical container pin mismatch")

    rows = []
    for key, literal in routes.items():
        path = f"data/{literal}"
        common = {"religion": key, "descriptor_literal": literal, "lookup_path": path}
        if key in historical:
            member = members[key]
            body = body_pin(member["member_pin"])
            require(historical[key] == (literal, path, body)
                    and member["path"] == path
                    and captured_game[path]["body"] == body,
                    f"inherited member identity mismatch for {key}")
            provider = {
                "layer": "game_pack",
                "body": body,
                "pack_path": pack_path,
                "index_record_pin": body_pin(member["index_record_pin"]),
                "record_ordinal_zero_based": member["record_ordinal_zero_based"],
                "record_offset": member["record_offset"],
                "member_offset": member["member_offset"],
                "mod_loose_in_projection_and_historical_capture": "ABSENT",
                "staged_mod_and_game_loose": "ABSENT",
                "historical_game_loose_pin_matches": True,
            }
        else:
            info = authored[key]
            body = body_pin(info)
            require(literal == info["pip"] and path not in captured_game
                    and lfs_pin(loose[path]) == authored_map[path]
                    == captured_mod[MOD_PREFIX + path]["body"] == body,
                    f"authored mod-loose identity or layer mismatch for {key}")
            pointer_size, pointer_sha = pin(loose[path])
            provider = {
                "layer": "authored_mod_loose",
                "body": body,
                "lfs_pointer_path": path,
                "lfs_pointer_pin": {"bytes": pointer_size, "sha256": pointer_sha},
                "mod_loose_in_projection_and_historical_capture": "PIN_MATCH",
                "historical_game_loose": "ABSENT_IN_CAPTURE",
                "game_pack_membership_for_authored_path": "NOT_TESTED",
            }
        rows.append({**common, "provider": provider, "effective_runtime_provider": "UNVERIFIED"})
    return rows


def read_source(repo):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args])

    require(git("rev-parse", BASE + "^{tree}").strip() == TREE.encode(), "wrong authoring base tree")
    selected = {name: git("show", f"{BASE}:{name}") for name in (DESCRIPTOR, INHERITED, PACK, ART)}
    listed = git("ls-tree", "-r", "-z", "--name-only", BASE).split(b"\0")
    pip_paths = [path.decode("ascii") for path in listed if path.lower().startswith(b"data/ui/pips/")]
    loose = {name: git("show", f"{BASE}:{name}") for name in pip_paths}
    return selected, loose


def build(repo, projection, capture):
    selected, loose = read_source(repo)
    selected[PROJECTION] = projection
    selected[CAPTURE] = capture
    for name, expected in PINS.items():
        require(pin(selected[name]) == expected, f"input pin mismatch for {name}")
    descriptor = selected[DESCRIPTOR]
    documents = {name: load_json(raw) for name, raw in selected.items() if name != DESCRIPTOR}
    rows = coverage(descriptor, documents[INHERITED], documents[PACK], documents[ART],
                    loose, documents[PROJECTION], documents[CAPTURE])
    return {
        "schema": "dlva.assets.religion-pip-coverage/1",
        "status": "OFFLINE_PROVIDER_COVERAGE_COMPLETE",
        "authoring_base": {"commit": BASE, "tree": TREE},
        "inputs": {name: {"bytes": size, "sha256": sha} for name, (size, sha) in PINS.items()},
        "inherited_game_pack": documents[PACK]["game_pack"],
        "provider_evidence_scope": {
            "packed": "Staged A index and member readback reported by MSI producer",
            "authored": "Selected Git LFS pointers and art receipt, Projection71 B, historical composed-mod capture",
        },
        "rows": rows,
        "coverage": {"descriptor_paths": len(rows), "game_pack": 5, "authored_mod_loose": 7},
        "live_context": {
            "receiver_sha256": None,
            "config_sha256": None,
            "pack_priority_and_loose_override": "UNVERIFIED",
            "engine_lookup": "NOT_RUN",
            "rendering": "UNOBSERVED",
            "activation": "HELD",
        },
    }


def read_pinned_input(path, label):
    with path.open("rb") as source:
        return source.read(PINS[label][0] + 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path("."))
    parser.add_argument("--projection", type=Path, required=True)
    parser.add_argument("--capture", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = build(args.repo, read_pinned_input(args.projection, PROJECTION),
                       read_pinned_input(args.capture, CAPTURE))
    except (ValueError, TypeError, KeyError, OSError, subprocess.CalledProcessError) as error:
        print(f"Refused: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

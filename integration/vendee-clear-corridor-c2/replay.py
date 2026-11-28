"""Verify the Vendée C2 sparse ground replay and its exact optional receiver."""

import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path

COMPONENT = Path(__file__).resolve().parent
LEDGER = "VENDEE-CLEAR-CORRIDOR-C2.json"
LEDGER_SHA = "c4ddf8cbb9406aa965f574af7575f36835c44878ba632e90f1951b319b34cf28"
PROFILE = "B20-CRANBORNE-VENDEE-C2-PROPOSED.json"
CRANBORNE_CODE_SHA = "bd1afa71f53a74dd5b953532d85d7f32e12e12831e61fd74f528b670a0c71dd2"
CRANBORNE_PROFILE_SHA = "7bcd27b5ef24c0b72627b8f83e2a70df6ef5a3a6e48e00a35ca39e5d5a645115"
A = "88699dcad4b7050432f73526197bbe13b1c7d0539a1f246056d37df235e8a012"
B = "4464dd7eeb2001cefc1200e095889c7fe47172bb91771e50825eac0a5a97cdda"
SCENE = "00b1e0f2ead21db38bbecbfbfaf254a4608bc3f9b02b4e87028dfb1f10f9f96d"
ROUTE_START = (2364, 1042)
DESTINATIONS = [[x, 1042] for x in (2361, 2357, 2356, 2355, 2354, 2355, 2356, 2357)]
WITNESS = (2348, 1044)
GROUND = "map_ground_types.tga"


def load_cranborne(root):
    path = root / "integration/cranborne-ground-replay-v1/replay.py"
    if path.resolve(strict=True) != path or not path.is_file():
        raise ValueError("Expected the ordinary Cranborne replay source")
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != CRANBORNE_CODE_SHA:
        raise ValueError("Cranborne replay source pin differs")
    shared = {"__file__": str(path), "__name__": "checked_cranborne_replay"}
    exec(compile(raw, str(path), "exec"), shared)
    return shared


def connected(points):
    todo = [next(iter(points))]
    seen = set(todo)
    while todo:
        x, y = todo.pop()
        for point in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if point in points and point not in seen:
                seen.add(point)
                todo.append(point)
    return seen == points


def checked_words(ledger, shared):
    require = shared["require"]
    require(ledger["A"] == ledger["A_inverse"] == A and ledger["B_virtual"] == B
            and ledger["changed_bytes"] == len(ledger["forward"]) == 100
            and ledger["old_route_destinations"] == DESTINATIONS
            and ledger["new_stencil_centre_need_own_native_witness"] == list(WITNESS),
            "Unexpected Vendée C2 ledger identity, route or count")
    words, reversed_rows = [], []
    last = -1
    for x, y, offset, old, new in ledger["forward"]:
        require(type(x) is type(y) is type(offset) is int
                and 0 <= x < shared["WIDTH"] and 0 <= y < shared["HEIGHT"]
                and offset == len(shared["HEADER"]) + 3 * (y * shared["WIDTH"] + x)
                and offset > last and (old, new) == ("808000", "008000"),
                "Unexpected Vendée C2 coordinate, offset, order or BGR word")
        words.append((x, y, offset, bytes.fromhex(old), bytes.fromhex(new)))
        reversed_rows.append([x, y, offset, new, old])
        last = offset
    require(ledger["inverse"] == reversed_rows, "Literal Vendée C2 inverse differs")

    raw_nodes = {(x, y) for x, y, *_ in words}
    centres = {(x // 2, y // 2) for x, y in raw_nodes if x % 2 == y % 2 == 1}
    require(len(centres) == ledger["centres"] == 28 and WITNESS in centres
            and connected(raw_nodes) and connected(centres),
            "Expected one connected Vendée C2 stencil with 28 logical centres")
    incident = {(a, b) for x, y in raw_nodes
                for a in range((x - 1) // 2, x // 2 + 1)
                for b in range((y - 1) // 2, y // 2 + 1)}
    route_x = [ROUTE_START[0], *(x for x, _ in DESTINATIONS)]
    route = [(x, ROUTE_START[1]) for x in range(min(route_x), max(route_x) + 1)]
    gap = min(max(abs(a - x), abs(b - y)) for a, b in incident for x, y in route)
    require(len(incident) == 38 and gap == ledger["minimum_incident_tile_chebyshev_distance_to_test_route"] == 4,
            "Vendée C2 corridor no longer leaves three clear logical tiles")
    return words, {"raw_words": len(words), "logical_centres": len(centres), "incident_tiles": len(incident),
                   "route_start": list(ROUTE_START), "ordered_destinations": DESTINATIONS,
                   "route_minimum_incident_tile_gap": gap, "visual_witness": list(WITNESS)}


def replay(body, words, shared, *, inverse=False):
    source, target = (B, A) if inverse else (A, B)
    shared["require"](len(body) == shared["SIZE"] and body.startswith(shared["HEADER"])
                      and sha256(body).hexdigest() == source, f"Exact Vendée C2 ground preimage required: {source}")
    result = shared["patch_words"](body, words, inverse=inverse)
    shared["require"](sha256(result).hexdigest() == target, f"Exact Vendée C2 ground result required: {target}")
    return result


def receiver_proposal(root, shared, words, ledger):
    require, pinned = shared["require"], shared["pinned_json"]
    catalogue = root / "integration/custom-battle-catalogue-v3"
    stock = pinned(catalogue / "B20-MANIFEST.json", shared["B20_MANIFEST_SHA"])
    readback = pinned(catalogue / "LIVE-READBACK.json", shared["B20_READBACK_SHA"])
    parent = pinned(root / "integration/cranborne-ground-replay-v1/B20-CRANBORNE-PROPOSED.json",
                    CRANBORNE_PROFILE_SHA)
    old, rows = parent["receiver_map_inputs"], readback["rows"]
    labels = stock["native"]["ordered_menu_locations"]
    require(len(old) == 5 and stock["receiver_map_inputs"] == readback["pins"]
            and {**readback["pins"], GROUND: {"bytes": shared["SIZE"], "sha256": A}} == old
            and len(labels) == len(set(labels)) == 20 and set(labels) == rows.keys(),
            "Exact historical and Cranborne catalogue receiver pins required")
    gaps = {}
    for name in labels:
        x, y = rows[name]["placement"]["coord"]
        x0, y0, x1, y1 = 2 * x - 23, 2 * y - 23, 2 * x + 23, 2 * y + 23
        require(0 <= x0 < x1 < shared["WIDTH"] and 0 <= y0 < y1 < shared["HEIGHT"],
                f"Incomplete 47 by 47 catalogue window: {name}")
        gaps[name] = min(max(x0 - a, a - x1, y0 - b, b - y1, 0) for a, b, *_ in words)
    nearest = min(gaps, key=gaps.get)
    require(nearest == "River Seine" and gaps[nearest] >= ledger["nearest_catalogue_footprint_raw_gap_floor"] == 60,
            "Vendée C2 overlaps a reviewed catalogue window or reduces its clearance")
    return {
        "id": "b20-v3-cranborne-vendee-c2-ground-v1",
        "status": "optional_receiver_hash_check_required",
        "native_campaign_B30": {
            "result": "pass_matched_woodland_and_eight_same_turn_movements",
            "operator_receipt_sha256": "398bcc33f997b713c7e2965ae899e90fc1e0899fb9649e8518fd7b0aa728a16f",
            "closed_log_sha256": "23aa90ea878596ab742551d7027d03212849555ad7691756c3043a6a73a106de",
        },
        "parent_profile_sha256": CRANBORNE_PROFILE_SHA,
        "ledger_sha256": LEDGER_SHA,
        "native_campaign_scene_context_sha256": SCENE,
        "ground_window_raw_nodes": [47, 47],
        "gap_by_location": gaps,
        "nearest_location": nearest,
        "nearest_gap_fine_nodes": gaps[nearest],
        "receiver_map_inputs": {**old, GROUND: {"bytes": shared["SIZE"], "sha256": B}},
    }


def verify_receiver(root, pins, shared):
    root = root.absolute()
    shared["require"](root.resolve(strict=True) == root and root.is_dir(), "Expected an unaliased receiver map root")
    for name, pin in pins.items():
        path = shared["ordinary"](root / name)
        with path.open("rb") as stream:
            shared["require"](path.stat().st_size == pin["bytes"]
                              and file_digest(stream, "sha256").hexdigest() == pin["sha256"],
                              f"Exact optional Vendée C2 receiver pin differs: {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=COMPONENT.parents[1])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--source", type=Path)
    mode.add_argument("--receiver-map", type=Path)
    parser.add_argument("--inverse", action="store_true")
    parser.add_argument("--output-new", type=Path)
    args = parser.parse_args()
    try:
        root = args.repo_root.resolve(strict=True)
        shared = load_cranborne(root)
        shared["require"](args.source is not None or not (args.inverse or args.output_new),
                          "An explicit raster is required for inverse or output")
        ledger_path = shared["ordinary"](COMPONENT / LEDGER)
        shared["require"](ledger_path.stat().st_size == 17951, "Exact Vendée C2 ledger length required")
        ledger = shared["pinned_json"](ledger_path, LEDGER_SHA)
        words, geometry = checked_words(ledger, shared)
        profile = receiver_proposal(root, shared, words, ledger)
        expected = (json.dumps(profile, indent=2, sort_keys=True) + "\n").encode()
        shared["require"](shared["ordinary"](COMPONENT / PROFILE).read_bytes() == expected,
                          "Optional Vendée C2 receiver profile differs from the recomputed proposal")
        result = {"geometry": geometry, "receiver_profile": profile}
        if args.source is not None:
            with shared["ordinary"](args.source).open("rb") as stream:
                output = replay(stream.read(shared["SIZE"] + 1), words, shared, inverse=args.inverse)
            if args.output_new is not None:
                shared["write_scratch"](args.output_new, output)
            result["output_sha256"] = sha256(output).hexdigest()
        if args.receiver_map is not None:
            verify_receiver(args.receiver_map, profile["receiver_map_inputs"], shared)
            result["receiver_map_hash_check"] = "pass_no_native_claim"
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"REFUSED: {error}\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

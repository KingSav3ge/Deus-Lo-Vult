"""Reconcile campaign registration to active stable IDs on exact pinned source."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import struct
import sys

IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
SEA = (41, 140, 233)
TOWN = (0, 0, 0)
FRAME = (3400, 1540)
PROFILE = "authoring/current-source36"
REGIONS = f"{PROFILE}/data/world/maps/base"
CAMPAIGNS = f"{PROFILE}/data/world/maps/campaign"
CROSSWALK = "RUNTIME-REGION-CROSSWALK.json"
CREATORS = "tools/build_runtime_region_creators.py"
CORES = "tools/validate_settlement_cores.py"
AMENDMENT = "tools/verify_region_map_amendment.py"
SCENES = ("imperial_campaign", "Ascendance_Editing")
INPUT_FILES = {
    CROSSWALK, CREATORS, CORES, AMENDMENT,
    f"{REGIONS}/descr_regions.txt", f"{REGIONS}/map_regions.tga",
    *(f"{CAMPAIGNS}/{name}/descr_strat.txt" for name in SCENES),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def repeats(items):
    return sorted(item for item, count in Counter(items).items() if count > 1)


def by_region(rows, reserved, rgb):
    require(type(rows) is list and rows, "Missing stable records")
    palette = {}
    for row in rows:
        require(type(row["index"]) is int and row["index"] > 0, "Invalid stable ID")
        require(IDENTIFIER.fullmatch(row["region"]), "Invalid region token")
        require(type(row["active"]) is bool and type(row["wasteland"]) is bool,
                "Untyped row disposition")
        color = rgb(row["rgb"])
        require(color not in reserved, f"Reserved RGB on stable ID {row['index']}")
        palette.setdefault(color, []).append(row["index"])
    shared_colors = sorted(ids for ids in palette.values() if len(ids) > 1)
    require(not shared_colors, f"Duplicate region RGB for stable IDs {shared_colors}")
    region_duplicates = repeats(row["region"] for row in rows)
    id_duplicates = repeats(row["index"] for row in rows)
    require(not (region_duplicates or id_duplicates),
            f"Duplicate crosswalk region tokens {region_duplicates} or stable IDs {id_duplicates}")
    require(sorted(row["index"] for row in rows) == list(range(1, len(rows) + 1)),
            "Missing stable ID or noncontiguous pinned inventory")
    return {row["region"]: row for row in rows}


def registration(names, active_land, rows):
    def ids(keys):
        return sorted(rows[key]["index"] for key in keys if key in rows)
    placed = set(names)
    extra = placed - active_land
    return {
        "settlement_blocks": len(names),
        "registered_active_land_ids_count": len(placed & active_land),
        "active_land_absent_ids": ids(active_land - placed),
        "unexpected_known_ids": ids(extra),
        "unknown_region_tokens": sorted(extra - rows.keys()),
        "duplicate_ids": ids(repeats(names)),
        "duplicate_unknown_tokens": sorted(set(repeats(names)) - rows.keys()),
    }


def pixel_reader(raw, width, height):
    expected_header = struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0,
                                  width, height, 24, 0)
    require(raw[:18] == expected_header and len(raw) == 18 + 3 * width * height,
            "Expected bottom-origin, 24-bit type-2 region TGA")
    def pixel(x, y):
        offset = 18 + 3 * (y * width + x)
        return tuple(raw[offset:offset + 3][::-1])
    return pixel


def town_markers(raw, rows, width, height):
    pixel = pixel_reader(raw, width, height)
    mismatches = []
    points = []
    for row in sorted(rows, key=lambda row: row["index"]):
        point = row["city_game_xy"]
        stable_id = row["index"]
        if (type(point) is not list or len(point) != 2
                or any(type(n) is not int for n in point)
                or not (0 <= point[0] < width and 0 <= point[1] < height)):
            mismatches.append({"id": stable_id, "reason": "invalid_or_missing_marker"})
            continue
        x, y = point
        points.append((x, y))
        color = pixel(x, y)
        neighbors = {pixel(a, b) for a, b in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
                     if 0 <= a < width and 0 <= b < height}
        if color == SEA:
            reason = "sea_pixel"
        elif color != TOWN:
            reason = "no_town_marker"
        elif tuple(row["rgb"]) not in neighbors:
            reason = "no_same_region_land_neighbor"
        else:
            continue
        mismatches.append({"id": stable_id, "reason": reason, "observed_rgb": color})
    duplicates = set(repeats(points))
    return {
        "mismatches": mismatches,
        "duplicate_marker_ids": sorted(row["index"] for row in rows
                                       if type(row["city_game_xy"]) is list
                                       and len(row["city_game_xy"]) == 2
                                       and all(type(n) is int for n in row["city_game_xy"])
                                       and tuple(row["city_game_xy"]) in duplicates),
        "town_markers_checked": len(rows),
    }


def review(root, contract):
    require(contract["schema"] == "dlva-cycle10-region-admission-inputs/1"
            and set(contract["files"]) == INPUT_FILES, "Incomplete or unsupported input contract")
    source = {}
    for relative, expected in contract["files"].items():
        raw = (root / relative).read_bytes()
        require({"bytes": len(raw), "sha256": sha256(raw).hexdigest()} == expected,
                f"Source pin mismatch: {relative}")
        source[relative] = raw
    amendment = runpy.run_path(str(root / AMENDMENT))
    strict_json = amendment["strict_json"]
    rgb = amendment["rgb"]
    reserved = amendment["RESERVED_RGB"]
    require({SEA, TOWN, (255, 255, 255)} == reserved, "Reserved region palette differs")
    rows = by_region(strict_json(source[CROSSWALK]), reserved, rgb)
    require(len(rows) == 1879 and sum(row["active"] for row in rows.values()) == 1618,
            "Pinned crosswalk coverage differs")

    definitions = source[f"{REGIONS}/descr_regions.txt"]
    headers = [line.partition(";")[0].strip()
               for line in definitions.decode("utf-8-sig").splitlines()
               if line and not line[0].isspace() and line.partition(";")[0].strip()]
    unknown = sorted(set(headers) - rows.keys())
    require(not unknown and not repeats(headers),
            f"Unknown native region headers {unknown} or duplicate headers {repeats(headers)}")
    native = runpy.run_path(str(root / CREATORS))["parse_regions"](definitions, set(headers))
    ordinal = {key: i for i, key in enumerate(headers, 1)}
    definition_mismatches = []
    for key, row in rows.items():
        if row["native_definition_ordinal"] != ordinal.get(key):
            definition_mismatches.append(row["index"])
            continue
        if key not in native:
            continue
        if native[key]["special_no_creator"]:
            # The reused parser establishes the Wasteland grammar; compare its RGB below.
            color = re.search(rb"(?m)^Wasteland\r?\n[ \t]+wasteland\r?\n[ \t]+([0-9 \t]+)", definitions)
            require(color is not None, "Special Wasteland RGB not found")
            matches = row["wasteland"] and row["settlement"] == "wasteland" and list(map(int, color[1].split())) == row["rgb"]
        else:
            matches = native[key]["settlement"] == row["settlement"] and list(map(int, native[key]["rgb"].split())) == row["rgb"]
        if not matches:
            definition_mismatches.append(row["index"])

    active = {key for key, row in rows.items() if row["active"]}
    active_land = {key for key in active if not rows[key]["wasteland"]}
    missing_active_definitions = sorted(rows[key]["index"] for key in active - native.keys())
    active_wasteland_ids = sorted(rows[key]["index"] for key in active - active_land)
    parse = runpy.run_path(str(root / CORES))["parse_settlements"]
    scenes = {}
    for name in SCENES:
        names = [row["region"] for row in parse(source[f"{CAMPAIGNS}/{name}/descr_strat.txt"])]
        scenes[name] = registration(names, active_land, rows)
    markers = town_markers(source[f"{REGIONS}/map_regions.tga"], [rows[key] for key in active_land], *FRAME)
    imperial = scenes["imperial_campaign"]
    required_matches = (not imperial["active_land_absent_ids"] and not missing_active_definitions
                        and not definition_mismatches and not markers["mismatches"]
                        and not markers["duplicate_marker_ids"])
    invalid = ("unexpected_known_ids", "unknown_region_tokens", "duplicate_ids", "duplicate_unknown_tokens")
    clean = required_matches and not any(scene[key] for scene in scenes.values() for key in invalid)
    return {
        "schema": "dlva-cycle10-region-admission-result/1",
        "base": contract["base"],
        "inputs": contract["files"],
        "status": "MATCH_SOURCE_ONLY" if clean else "HOLD",
        "native_qualification": None,
        "regions": {
            "stable_records": len(rows), "native_definitions": len(native),
            "active_stable_records": len(active), "active_land": len(active_land),
            "active_wasteland_ids": active_wasteland_ids,
            "inactive": len(rows) - len(active),
            "crosswalk_only": len(rows) - len(native),
            "active_missing_native_definition_ids": missing_active_definitions,
            "native_ordinal_name_or_rgb_mismatch_ids": sorted(definition_mismatches),
        },
        "scene_registration": scenes,
        "map": markers,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="Exact, hydrated source root")
    root = parser.parse_args().root
    try:
        contract = json.loads(Path(__file__).with_name("INPUTS.json").read_bytes())
        result = review(root, contract)
    except (OSError, ValueError, KeyError, TypeError) as error:
        result = {"status": "HOLD", "reason": str(error), "native_qualification": None}
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    return 0 if result["status"] == "MATCH_SOURCE_ONLY" else 2


if __name__ == "__main__":
    sys.exit(main())

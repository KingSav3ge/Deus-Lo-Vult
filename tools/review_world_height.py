"""Check reported region inventory and list unreviewed height annotations."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

from capture_runtime_identity import unique_object

MAIN_COMMIT = "6e2670bb3aa206db25cd339f2a3cbe9771090e17"
CROSSWALK = Path(__file__).resolve().parents[1] / "RUNTIME-REGION-CROSSWALK.json"
CROSSWALK_SHA256 = "2ff14bfaf732423d78d0412df0fca894049aa1274f654e8a6745570bf5db5283"
CURRENT_SCHEMA = "dlva-world-height-current/1"
CENSUS_SCHEMA = "dlva-world-height-census/1"
ANNOTATION_SCHEMA = "dlva-world-height-region-observation/2"
FRAME = "southwest-bottom-origin; x-fast"
SOURCE_KEYS = {"regions", "crosswalk", "hgt"}
NATIVE_KEYS = {"height_tga", "features", "ground", "engine", "imperial_scene", "map_cache"}
STATES = ("active", "wasteland", "inactive")
BUCKETS = {"sea", "town", "port", "unregistered_nonreserved", "unregistered_color_count"}
ARTIFACT_FIELDS = (
    "observation_sha256",
    "matched_viewpoint_control_sha256",
    "whole_region_height_and_protection_review_sha256",
    "accepted_region_decision_sha256",
)
EMPTY_SHA256 = sha256(b"").hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def integer(value):
    return type(value) is int and value >= 0


def pins(value, keys):
    return isinstance(value, dict) and set(value) == keys and all(map(digest, value.values()))


def exact_json(path, expected):
    body = path.read_bytes()
    require(sha256(body).hexdigest() == expected, f"SHA-256 mismatch for {path.name}")
    return json.loads(body, object_pairs_hook=unique_object)


def pinned_json(spec):
    expected, separator, name = spec.partition("=")
    require(separator and digest(expected) and name, "Expected SHA256=PATH")
    return exact_json(Path(name), expected), expected


def expected_states(crosswalk):
    require(isinstance(crosswalk, list), "Invalid authoritative crosswalk structure")
    states = {}
    for row in crosswalk:
        ident = row["index"]
        active, protected = row["active"], row["wasteland"]
        require(type(ident) is int and ident > 0 and ident not in states
                and type(active) is bool and type(protected) is bool,
                f"Duplicate or invalid crosswalk row {ident!r}")
        states[ident] = "wasteland" if protected else ("active" if active else "inactive")
    require("active" in states.values(), "Authoritative crosswalk has no active regions")
    return states


def read_inventory(current, census, expected):
    require(current["schema"] == CURRENT_SCHEMA and pins(current["source_pins"], SOURCE_KEYS),
            "Invalid current build declaration")
    native = current["native_pins"]
    require(native is None or pins(native, NATIVE_KEYS), "Invalid declared native build pins")
    run = current.get("run_id")
    require(run is None or (isinstance(run, str) and run.strip() and native is not None),
            "Invalid declared native run ID")
    require(census["schema"] == CENSUS_SCHEMA and census["epoch"] == "current"
            and census["frame"] == FRAME and census["grid"] == [3400, 1540],
            "Expected the current 3400x1540 southwest census")
    require(census["source_pins"] == current["source_pins"], "Census source pins differ from declaration")
    rows = {}
    for ident, state, tiles in census["rows"]:
        require(type(ident) is int and ident > 0 and ident not in rows,
                f"Duplicate or invalid census region ID {ident!r}")
        require(state in STATES and integer(tiles), f"Invalid census row {ident}")
        rows[ident] = (state, tiles)
    missing = sorted(expected.keys() - rows.keys())
    extra = sorted(rows.keys() - expected.keys())
    wrong_state = sorted(i for i in expected.keys() & rows.keys() if rows[i][0] != expected[i])
    require(not (missing or extra or wrong_state),
            f"Census IDs differ from the pinned crosswalk (missing={missing}, unexpected={extra}, state={wrong_state})")

    buckets = census["nonregion_pixels"]
    require(isinstance(buckets, dict) and set(buckets) == BUCKETS
            and all(map(integer, buckets.values())), "Invalid pixel buckets")
    unknown = buckets["unregistered_nonreserved"]
    colors = buckets["unregistered_color_count"]
    require(colors <= unknown and bool(colors) == bool(unknown), "Inconsistent unknown-color counts")
    require(sum(tiles for _, tiles in rows.values())
            + sum(buckets[k] for k in BUCKETS - {"unregistered_color_count"}) == 3400 * 1540,
            "Census counts do not partition the raster")
    joins = census["marker_join"]
    require(isinstance(joins, dict) and set(joins) == {"town", "port"} and all(
        isinstance(join, dict) and set(join) == {"extra", "missing"}
        and all(map(integer, join.values())) and join["extra"] <= buckets[kind]
        for kind, join in joins.items()), "Invalid marker join")
    return rows


def summarize_annotation(note, current, census_sha256, expected):
    """Compare declared labels only. References never become eligible evidence here."""
    require(note["schema"] == ANNOTATION_SCHEMA, "Unsupported annotation schema")
    ident = note["region_id"]
    require(type(ident) is int and ident in expected, "Annotation region is outside the pinned crosswalk")
    flags = []
    if note.get("source_pins") != current["source_pins"] or note.get("census_sha256") != census_sha256:
        flags.append("source_or_census_pin_mismatch")
    if current["native_pins"] is None or note.get("native_pins") != current["native_pins"]:
        flags.append("native_pins_unbound_or_mixed")
    if current.get("run_id") is None or note.get("run_id") != current["run_id"]:
        flags.append("run_id_unbound_or_mixed")
    if any(note.get(field) == EMPTY_SHA256 for field in ARTIFACT_FIELDS):
        flags.append("references_empty_bytes")
    return {
        "region_id": ident,
        "status": "unreviewed_annotation",
        "referenced_artifacts": "unverified",
        "binding_flags": flags,
    }


def triage(current, census, census_sha256, expected, annotations):
    rows = read_inventory(current, census, expected)
    grouped = {state: [[i, rows[i][1]] for i in sorted(expected) if expected[i] == state]
               for state in STATES}
    empty_active = [i for i, tiles in grouped["active"] if not tiles]
    inactive_with_tiles = [i for i, tiles in grouped["inactive"] if tiles]
    declared = current.get("seam_ids")
    require(declared is None or (isinstance(declared, list)
            and all(isinstance(s, str) and s.strip() == s and s for s in declared)),
            "Invalid seam hints")
    require(declared is None or len(set(declared)) == len(declared), "Duplicate seam hints")
    summaries = [dict(summarize_annotation(note, current, census_sha256, expected), sha256=pin)
                 for pin, note in sorted(annotations.items())]
    return {
        "schema": "dlva-world-height-triage/1",
        "inventory": {
            "canonical_source_commit": MAIN_COMMIT,
            "canonical_crosswalk_sha256": CROSSWALK_SHA256,
            "reported_source_pins": census["source_pins"],
            "per_region_tile_counts_and_extent": "unverified",
            "row_fields": ["id", "reported_ordinary_logical_tiles"],
            "reported_nonregion_pixels": census["nonregion_pixels"],
            "reported_marker_join": census["marker_join"],
        },
        "ordinary_regions": {
            "expected_count": len(grouped["active"]),
            "pending_review_count": len(grouped["active"]),
            "pending_review_ids": [i for i, _ in grouped["active"]],
            "reported_rows": grouped["active"],
            "ids_reporting_no_tiles": empty_active,
        },
        "protected_wasteland": {"expected_count": len(grouped["wasteland"]), "reported_rows": grouped["wasteland"]},
        "inactive_regions": {"expected_count": len(grouped["inactive"]), "reported_rows": grouped["inactive"],
                             "ids_reporting_tiles": inactive_with_tiles},
        "seams": {
            "status": "inventory_pending",
            "required_count": None,
            "unreviewed_hints": sorted(declared or []),
        },
        "annotations": summaries,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--current", required=True, metavar="SHA256=PATH")
    parser.add_argument("--census", required=True, metavar="SHA256=PATH")
    parser.add_argument("--annotation", action="append", default=[], metavar="SHA256=PATH")
    args = parser.parse_args(argv)
    try:
        expected = expected_states(exact_json(CROSSWALK, CROSSWALK_SHA256))
        current, current_sha256 = pinned_json(args.current)
        census, census_sha256 = pinned_json(args.census)
        notes = {}
        for spec in args.annotation:
            note, pin = pinned_json(spec)
            require(pin not in notes, "Duplicate annotation")
            notes[pin] = note
        result = triage(current, census, census_sha256, expected, notes)
        result["input_sha256"] = {"current": current_sha256, "census": census_sha256, "annotations": sorted(notes)}
    except (ValueError, KeyError, OSError, TypeError) as error:
        parser.exit(2, f"Height inventory review refused: {error}\n")
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

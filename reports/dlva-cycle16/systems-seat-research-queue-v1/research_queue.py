"""Derive an offline research queue from the exact Alpha 1.15 source tree."""

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import unicodedata

BASE = "cd7596b9970b496ceeccb1f8bb3002aa677b1b45"
TREE = "9473ba810fa02cdfc4cc487f23bca285cb4ec74d"
FRAME = "USER_CROP_3400x1540_GAME_BOTTOM_LEFT"
CLASS = "IMPERIAL_SLAVE_EDITING_ABSENT"
CENSUS = "reports/dlva-cycle15/systems-seat-census-v1/CENSUS.csv"
CROSSWALK = "RUNTIME-REGION-CROSSWALK.json"
MAP = "regional-maps/world-redraw-review/"
GEOGRAPHY = MAP + "NEW-GEOGRAPHIC-REGIONS.csv"
AFFINITY = MAP + "validation/archipelago-affinity-ledger.json"
PLACES = "historical-registry/research/anatolian-place-identities-v1/places.json"
PLACE_REVIEW = "historical-registry/research/anatolian-place-identities-v1/mapping-proposals.json"
PROVIDERS = "reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json"
TEXT = "authoring/current-source36/data/text/"
NAMES = TEXT + "imperial_campaign_regions_and_settlement_names.txt"
ENGLISH_NAMES = TEXT + "english/imperial_campaign_regions_and_settlement_names.txt"
HISTORICAL = (
    ("dlva-cycle11/factions-regional-sweep-v1/SWEEP.json", ("partition", "active_stable_ids"), None, 41),
    ("dlva-cycle12/campaigns-western-opening-sweep-v1/SOURCE.json", ("selected_rows",), "stable_id", 8),
    ("dlva-cycle13/factions-low-countries-marches-v1/REVIEW.json", ("rows",), "id", 12),
    ("dlva-cycle14/campaigns-maghreb-opening-docket-v1/DOCKET.json", ("source", "rows"), "stable_id", 7),
    ("dlva-cycle14/factions-iberian-frontiers-v1/REVIEW.json", ("rows",), "id", 12),
    ("dlva-cycle15/campaigns-egypt-levant-opening-v1/DOCKET.json", ("historical_rows",), "id", 14),
    ("dlva-cycle15/factions-anatolia-cilicia-v1/REVIEW.json", ("rows",), "id", 13),
)
ARTIFACTS = ("QUEUE.csv", "SUMMARY.json")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def pinned_inputs(repo):
    env = dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1", GIT_OPTIONAL_LOCKS="0")

    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args], env=env)

    require(git("rev-parse", f"{BASE}^{{tree}}").decode().strip() == TREE, "Wrong Alpha 1.15 input tree")
    paths = (CENSUS, CROSSWALK, GEOGRAPHY, AFFINITY, PLACES, PLACE_REVIEW, PROVIDERS, NAMES,
             ENGLISH_NAMES, *("reports/" + item[0] for item in HISTORICAL))
    return {path: git("cat-file", "blob", f"{BASE}:{path}") for path in paths}


def unique_index(rows, key, label):
    index = {}
    for row in rows:
        value = key(row)
        require(value not in index, f"Duplicate {label}: {value}")
        index[value] = row
    return index


def csv_rows(raw):
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline="")))


def captions(raw):
    result = {}
    for line in raw.decode("utf-16").splitlines():
        match = re.fullmatch(r"\{([^}]+)\}(.*)", line)
        if match:
            key, value = match[1], match[2].strip()
            require(key not in result or result[key] == value, f"Conflicting caption values for {key}")
            result[key] = value
    return result


def name_token(value):
    return " ".join(unicodedata.normalize("NFC", value).replace("_", " ").casefold().split())


def point_ok(point):
    return (isinstance(point, list) and len(point) == 2
            and all(type(coord) is int and 0 <= coord < bound for coord, bound in zip(point, (3400, 1540))))


def xy_text(point):
    return ",".join(map(str, point))


def historical_ids(inputs, active):
    result = set()
    for path, keys, field, expected in HISTORICAL:
        rows = json.loads(inputs["reports/" + path])
        for key in keys:
            rows = rows[key]
        ids = [row[field] if field else row for row in rows]
        require(len(ids) == len(set(ids)) == expected and set(ids) <= active.keys()
                and result.isdisjoint(ids), f"Historical coverage drift: {path}")
        result.update(ids)
    require(len(result) == 107, "Wrong historical coverage total")
    return result


def select_rows(census, active):
    require(active.keys() == census.keys(), "Census and active crosswalk ID sets differ")
    selected = {}
    for stable, row in census.items():
        current = active[stable]
        require((row["region_key"], row["seat_key"]) == (current["region"], current["settlement"]),
                f"Census seat/region mismatch for {stable}")
        matches = (row["imperial_state"], row["crosswalk_state"], row["editing_state"]) == (
            "EXPLICIT_SLAVE", "UNSET", "ABSENT")
        require(matches == (row["mechanical_priority"] == CLASS), f"Census class mismatch for {stable}")
        if matches:
            require(row["imperial_owner"] == "slave" and row["crosswalk_owner"] == row["editing_owner"] == ""
                    and row["wasteland"] == "false" and row["owner_conflicts"] == "NONE"
                    and current["owner"] == "" and current["wasteland"] is False,
                    f"Unexpected queue membership or carrier for {stable}")
            selected[stable] = current
    return selected


def place_alias_index(places):
    names = defaultdict(set)
    for place in places:
        for alias in place["aliases"]:
            names[name_token(alias["name"])].add(place["id"])
    return names


def make_rows(selected, active, geography, affinity, name_tables, annex_aliases, historical):
    seat_names = {}
    aliases = defaultdict(set)
    marker_ids = defaultdict(set)
    for stable, current in active.items():
        if current["wasteland"]:
            continue
        seat = current["settlement"]
        primary, english = (table.get(seat, "") for table in name_tables)
        require(seat and (stable not in selected or (primary and english)), f"Missing seat name for {stable}")
        require(current["current_coordinate_frame"] == FRAME, f"Unexpected coordinate frame for {stable}")
        city = current["city_game_xy"]
        require(city is None or point_ok(city), f"Invalid city marker for {stable}")
        require(all(point_ok(port) for port in current["ports_game_xy"]), f"Invalid port marker for {stable}")
        seat_names[stable] = (primary, english)
        for token in {name_token(value) for value in (seat, primary, english) if value}:
            aliases[token].add(stable)
        if city is not None:
            marker_ids[tuple(city)].add(stable)

    result = []
    for stable, current in sorted(selected.items()):
        region, seat = current["region"], current["settlement"]
        catalog = geography.get(region)
        island = affinity.get(stable)
        if catalog:
            require(catalog["settlement"] == seat and catalog["group"], f"Map catalogue join mismatch for {stable}")
        if island:
            require(island["region"] == region and island["geographic_group"], f"Affinity join mismatch for {stable}")
        if catalog:
            partition = "MAP_CATALOGUE:" + catalog["group"]
            next_step = "SCREEN_CATALOGUED_DISTRICT_FOR_DATED_LOCALITY"
        elif island:
            partition = "MAP_AFFINITY:" + island["geographic_group"]
            next_step = "CHECK_NAMED_LAND_BODY_AND_DATED_LOCALITY"
        else:
            partition = "LOCALITY_UNCLASSIFIED"
            next_step = "FIND_SOURCE_WITH_LOCALITY_AND_DISAMBIGUATING_CONTEXT"

        primary, english = seat_names[stable]
        tokens = {name_token(value) for value in (seat, primary, english)}
        peer_ids = set().union(*(aliases[token] for token in tokens)) - {stable}
        annex_ids = set().union(*(annex_aliases.get(token, set()) for token in tokens))
        city = current["city_game_xy"]
        marker_peers = marker_ids.get(tuple(city), set()) - {stable} if city is not None else set()
        flags = []
        if name_token(seat) != name_token(primary):
            flags.append("KEY_CAPTION_VARIANT")
        if name_token(primary) != name_token(english):
            flags.append("PROVIDER_CAPTION_VARIANT")
        if current["source_region"] != region:
            flags.append("SOURCE_REGION_KEY_VARIANT")
        if catalog and name_token(catalog["label"]) not in tokens:
            flags.append("CATALOGUE_LABEL_DISTINCT")
        if peer_ids:
            flags.append("SHARED_SEAT_NAME")
        if marker_peers:
            flags.append("SHARED_GAME_CITY_MARKER")
        if annex_ids:
            flags.append("GAZETTEER_ALIAS_HIT")
        if len(annex_ids) > 1:
            flags.append("MULTIPLE_GAZETTEER_IDENTITIES")

        if peer_ids or marker_peers or annex_ids or name_token(primary) != name_token(english):
            next_step = "DISAMBIGUATE_PLACE_BEFORE_DATED_RESEARCH"
        elif city is None:
            next_step = "LOCATE_SEAT_WITHOUT_GUESSING_COORDINATES"
        result.append({
            "stable_id": stable, "region_key": region, "seat_key": seat,
            "source_region_key": current["source_region"], "seat_caption": primary,
            "english_caption_variant": english if english != primary else "",
            "location_partition": partition, "map_catalogue_label": catalog["label"] if catalog else "",
            "map_affinity_group": island["geographic_group"] if island else "",
            "identity_flags": "|".join(flags),
            "shared_seat_name_ids": "|".join(map(str, sorted(peer_ids))),
            "shared_game_marker_ids": "|".join(map(str, sorted(marker_peers))),
            "gazetteer_candidate_ids": "|".join(sorted(annex_ids)),
            "game_city_xy": xy_text(city) if city is not None else "",
            "game_ports_xy": "|".join(xy_text(port) for port in current["ports_game_xy"]),
            "runtime_checklist": "SEAT_BINDING_AND_PORT_HOST" if current["ports_game_xy"] else "SEAT_BINDING",
            "next_research_step": next_step,
            "historical_worklist": "IN_107_ID_WORKLIST" if stable in historical else "OUTSIDE_107_ID_WORKLIST",
            "historical_proof": "REVIEW_DATED_SEAT_CUSTODY_SOURCES",
        })
    return result


def build(inputs):
    crosswalk = unique_index(json.loads(inputs[CROSSWALK]), lambda row: row["index"], "crosswalk ID")
    active = {stable: row for stable, row in crosswalk.items() if row["active"]}
    census = unique_index(csv_rows(inputs[CENSUS]), lambda row: int(row["stable_id"]), "census ID")
    selected = select_rows(census, active)
    require(len(active) == 1618 and len(selected) == 1152, "Wrong census population")
    historical = historical_ids(inputs, active)
    geography = unique_index(csv_rows(inputs[GEOGRAPHY]), lambda row: row["region"], "map catalogue region")
    affinity = unique_index(json.loads(inputs[AFFINITY])["regions"], lambda row: row["index"], "affinity ID")
    places = json.loads(inputs[PLACES])
    alias_index = place_alias_index(places)
    reviewed = json.loads(inputs[PLACE_REVIEW])["markers"]
    named_place_ids = {marker["index"] for marker in reviewed}
    require(all(crosswalk[marker["index"]]["region"] == marker["region"] for marker in reviewed),
            "Curated place review IDs do not match current region keys")
    rows = make_rows(selected, active, geography, affinity,
                     (captions(inputs[NAMES]), captions(inputs[ENGLISH_NAMES])), alias_index, historical)

    providers = json.loads(inputs[PROVIDERS])
    targets = unique_index(providers["targets"], lambda row: row["runtime_target_path"], "provider target")
    require(len(targets) == 40, "Unexpected provider count")
    wanted = [CROSSWALK, "data/world/maps/base/descr_regions.txt",
              "data/world/maps/campaign/imperial_campaign/descr_strat.txt",
              "data/world/maps/campaign/Ascendance_Editing/descr_strat.txt",
              NAMES.removeprefix("authoring/current-source36/"), ENGLISH_NAMES.removeprefix("authoring/current-source36/")]
    for path in (CROSSWALK, NAMES, ENGLISH_NAMES):
        target = targets[path.removeprefix("authoring/current-source36/")]
        require(target["canonical_authoring_path"] == path and target["after"] == pin(inputs[path]),
                f"Provider pin mismatch: {path}")
    summary = {
        "schema": "dlva-unassigned-seat-research-queue/1",
        "base": {"commit": BASE, "tree": TREE},
        "rows": len(rows),
        "input_pins": {path: pin(raw) for path, raw in inputs.items()},
        "location_partitions": Counter(row["location_partition"] for row in rows),
        "next_research_steps": Counter(row["next_research_step"] for row in rows),
        "identity_flags": Counter(flag for row in rows for flag in row["identity_flags"].split("|") if flag),
        "identity_conflict_review_ids": [row["stable_id"] for row in rows
                                         if row["next_research_step"] == "DISAMBIGUATE_PLACE_BEFORE_DATED_RESEARCH"],
        "curated_annex_direct_ids_outside_queue": sorted(named_place_ids - selected.keys()),
        "catalogue_and_affinity_overlap": sum(row["map_affinity_group"] != ""
                                              and row["location_partition"].startswith("MAP_CATALOGUE:") for row in rows),
        "runtime_dependencies": {
            "coordinate_frame": FRAME,
            "queue_rows_with_game_city_marker": sum(bool(row["game_city_xy"]) for row in rows),
            "queue_rows_with_port_check": sum(bool(row["game_ports_xy"]) for row in rows),
            "selected_provider_records": {path: targets[path] for path in wanted},
            "shared_map_regions_metadata_pin": providers["shared_map_regions_pin"],
            "native": "NOT_RUN",
        },
        "historical_status": {"scope": "STATUS_ONLY", "worklist_total": len(historical),
                              "queue_intersection_ids": sorted(historical & selected.keys()),
                              "outside_queue_ids": sorted(historical - selected.keys()),
                              "new_reviewed_ids": []},
    }
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return dict(zip(ARTIFACTS, (stream.getvalue().encode(),
                                (json.dumps(summary, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode())))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true")
    action.add_argument("--write-new", type=Path)
    args = parser.parse_args()
    try:
        artifacts = build(pinned_inputs(args.repo))
        if args.check:
            for name, body in artifacts.items():
                require(Path(__file__).with_name(name).read_bytes() == body, f"Generated artifact differs: {name}")
        else:
            args.write_new.mkdir()
            for name, body in artifacts.items():
                (args.write_new / name).write_bytes(body)
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as exc:
        parser.exit(2, f"HOLD: {exc}\n")
    print("PASS_UNASSIGNED_SEAT_RESEARCH_QUEUE 1152 rows")


if __name__ == "__main__":
    main()

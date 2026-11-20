"""Reproduce the source joins in the held twelve-seat review."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import sys

PROFILE = "authoring/current-source36/data"
CAMPAIGN = f"{PROFILE}/world/maps/campaign"
SCENE = f"{CAMPAIGN}/imperial_campaign/descr_strat.txt"
EDIT = f"{CAMPAIGN}/Ascendance_Editing/descr_strat.txt"
REGIONS = f"{PROFILE}/world/maps/base/descr_regions.txt"
FACTIONS = f"{PROFILE}/descr_sm_factions.txt"
CW = "RUNTIME-REGION-CROSSWALK.json"
BUILD = "CURRENT-BUILD.json"
PARSER = "tools/validate_settlement_cores.py"
PRIOR1 = "reports/dlva-cycle11/factions-regional-sweep-v1/SWEEP.json"
PRIOR3 = "reports/dlva-cycle13/factions-low-countries-marches-v1/REVIEW.json"
PRIOR2 = "reports/dlva-cycle12/campaigns-western-opening-sweep-v1/SOURCE.json"
FILES = {SCENE, EDIT, REGIONS, FACTIONS, CW, BUILD, PARSER, PRIOR1, PRIOR2, PRIOR3}
REVIEW_IDS = [87, 91, 98, 99, 100, 102, 105, 108, 109, 111, 118, 119]


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def derive(root, pins):
    require(set(pins) == FILES, "Wrong file cohort")
    bodies = {}
    for path, expected in pins.items():
        raw = (root / path).read_bytes()
        require(pin(raw) == expected, f"Source pin mismatch: {path}")
        bodies[path] = raw
    build = json.loads(bodies[BUILD])
    for path in (SCENE, EDIT, REGIONS, FACTIONS):
        require(build["active_authoring_data"][path.removeprefix("authoring/current-source36/")]
                == pins[path], f"Selected provider mismatch: {path}")

    first = set(json.loads(bodies[PRIOR1])["partition"]["active_stable_ids"])
    west = {row["stable_id"] for row in json.loads(bodies[PRIOR2])["selected_rows"]}
    low = {row["id"] for row in json.loads(bodies[PRIOR3])["rows"]}
    prior = first | west | low
    chosen = set(REVIEW_IDS)
    require((len(first), len(west), len(low), len(prior)) == (41, 8, 12, 61),
            "Prior coverage drift")
    require(not chosen & prior, "Regional review overlaps a prior batch")
    cw = json.loads(bodies[CW])
    by_id = {row["index"]: row for row in cw}
    require(len(by_id) == len(cw) == len({row["region"] for row in cw}), "Duplicate stable ID or token")
    active = {row["index"] for row in cw if row["active"]}
    require(len(active) == 1618 and prior | chosen <= active, "Active region universe drift")

    scope = runpy.run_path(str(root / PARSER))
    bodies_by_region, selectors, counts = {}, {}, {}
    for name, path in (("imperial", SCENE), ("editing", EDIT)):
        scene = scope["syntax_view"](bodies[path])
        rows = scope["parse_settlements"](bodies[path])
        bodies_by_region[name] = {row["region"]: row for row in rows}
        require(len(bodies_by_region[name]) == len(rows), "Duplicate scene settlement")
        counts[name] = Counter(row["owner"] for row in rows)
        selectors[name] = {
            token: m[1].decode()
            for m in re.finditer(rb"(?ms)^(playable|unlockable|nonplayable)[ \t]*\r?\n(.*?)^end[ \t]*\r?$", scene)
            for token in m[2].decode("ascii").split()
        }
    require(re.findall(rb"(?m)^start_date[ \t]+([^\r\n]+)", bodies[SCENE]) == [b"1180 summer"],
            "Imperial scene context drift")
    declarations = {}
    for m in re.finditer(rb"(?m)^faction[ \t]+([a-z][a-z0-9_]*)([^\r\n]*)", bodies[FACTIONS]):
        key = m[1].decode()
        require(key not in declarations, "Duplicate native declaration")
        declarations[key] = {"line": bodies[FACTIONS].count(b"\n", 0, m.start()) + 1,
                             "qualifier": m[2].strip().decode() or None}
    require(len(declarations) == 93, "Faction declaration census drift")
    needed = ("almohads", "aragon", "castile", "leon", "navarre", "portugal", "slave")
    require(set(needed) <= declarations.keys(), "Expected Iberian carriers missing")
    availability = {key: dict(declarations[key], scenes={
        name: {"selector": selectors[name][key], "holdings": counts[name][key]}
        for name in selectors}) for key in needed}
    native_regions = bodies[REGIONS].decode("utf-8-sig").splitlines()
    number_by_key = {row: i for i, row in enumerate(native_regions)
                     if row and not row[0].isspace() and not row.startswith(";")}

    result = []
    for stable_id in REVIEW_IDS:
        row = by_id[stable_id]
        require(row["active"] and not row["wasteland"], "Selected ID is not active land")
        region = row["region"]
        native_line = number_by_key[region]
        first_row = native_line + (2 if native_regions[native_line + 1].strip().startswith("legion:") else 1)
        require(native_regions[first_row].strip() == row["settlement"], "Definition seat mismatch")
        scenes = {}
        for name, path in (("imperial", SCENE), ("editing", EDIT)):
            site = bodies_by_region[name].get(region)
            if site is None:
                require(name == "editing", "Missing Imperial settlement")
                scenes[name] = None
                continue
            owner = site["owner"]
            require(owner in declarations, "Undeclared owning faction")
            creator = re.findall(rb"(?m)^[ \t]*faction_creator[ \t]+([a-z][a-z0-9_]*)\b", site["raw"])
            require(len(creator) == 1, "Unexpected creator field")
            scenes[name] = {"owner_section": owner, "creator": creator[0].decode(),
                            "block_line": bodies[path].count(b"\n", 0, site["start"]) + 1,
                            "block": pin(site["raw"]), "seat_kind": site["kind"],
                            "tier": site["level"], "population": site["population"],
                            "owner_source_selector": selectors[name][owner],
                            "owner_scene_holding_count": counts[name][owner]}
        imperative_owner = scenes["imperial"]["owner_section"]
        require(imperative_owner == (row["owner"] or "slave"), "Imperial/crosswalk owner drift")
        if stable_id == 118:
            require(row["owner"] == "" and imperative_owner == "slave" and scenes["editing"] is None,
                    "Almería Independents or sparse Editing witness drift")
        else:
            require(scenes["editing"] is not None and scenes["editing"]["owner_section"] == imperative_owner,
                    "Expected agreeing Editing owner")
        result.append({
            "id": stable_id, "region": region, "settlement": row["settlement"],
            "point": row["city_game_xy"], "crosswalk_owner": row["owner"],
            "frontiers_certified": row["geographic_frontiers_certified"],
            "base_creator": native_regions[first_row + 1].strip(), "definition_line": native_line + 1,
            "definition_ordinal": row["native_definition_ordinal"], "scenes": scenes,
        })
    coverage = {"active_total": len(active), "prior_disjoint_ids": len(prior),
                "iberian_ids": len(chosen), "distinct_ids_across_four_batches": len(prior | chosen),
                "outside_batches": len(active - (prior | chosen))}
    return result, coverage, availability


def check(root, review):
    require(review["schema"] == "dlva-factions-iberian-frontiers/1"
            and review["status"] == "HELD_EVIDENCE_ONLY_HEIGHT_FIRST", "Wrong evidence envelope")
    result, coverage, availability = derive(root, review["inputs"])
    require(result == [row["current"] for row in review["rows"]], "Current fields differ")
    require(coverage == review["coverage"] and availability == review["faction_source_availability"],
            "Partition coverage or availability differs")
    require(all(row["native_change"] is None and row["proposed_native_owner"] is None
                and row["sources"] and all(key in review["sources"] for key in row["sources"])
                for row in review["rows"]), "Review leaked a native edit or unbound evidence")
    holds = {row["id"]: row.get("historical_seat_carrier_to_review")
             for row in review["rows"] if row["decision"] == "HOLD_SEAT_OWNER_REVIEW"}
    require(holds == {105: "almohads", 118: "almohads"}, "Historical scope broadened")
    require(not review["native_changes"] and review["native_test"] == "NOT_RUN",
            "Unexpected implementation scope")
    return {"status": "MATCH_SOURCE_ONLY", "rows": len(result),
            "coverage": coverage, "native_test": "NOT_RUN"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    root = parser.parse_args().root
    try:
        review = json.loads(Path(__file__).with_name("REVIEW.json").read_bytes())
        print(json.dumps(check(root, review), sort_keys=True))
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as error:
        print(json.dumps({"status": "HOLD", "reason": str(error)}))
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

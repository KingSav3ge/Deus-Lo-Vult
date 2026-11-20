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
MAGHREB = "reports/dlva-cycle14/campaigns-maghreb-opening-docket-v1/DOCKET.json"
IBERIA = "reports/dlva-cycle14/factions-iberian-frontiers-v1/REVIEW.json"
PRIOR3 = "reports/dlva-cycle13/factions-low-countries-marches-v1/REVIEW.json"
PRIOR2 = "reports/dlva-cycle12/campaigns-western-opening-sweep-v1/SOURCE.json"
ANATOLIA = "reports/dlva-cycle15/factions-anatolia-cilicia-v1/REVIEW.json"
ACTOR_PARSER = "reports/dlva-cycle15/factions-anatolia-cilicia-v1/verify.py"
LEVANT = "reports/dlva-cycle15/campaigns-egypt-levant-opening-v1/DOCKET.json"
FILES = {SCENE, EDIT, REGIONS, FACTIONS, CW, BUILD, PARSER, PRIOR1, PRIOR2, PRIOR3,
         IBERIA, MAGHREB, ANATOLIA, ACTOR_PARSER, LEVANT}
REVIEW_IDS = [255, 256, 257, 258, 261, 262, 263, 265, 266, 268, 286, 287, 290, 301, 302]
REVIEW_CARRIERS = {256: "byzantine_empire", 261: "byzantine_empire",
                   262: "byzantine_empire", 301: "byzantine_empire"}
RETAIN = {255, 263, 265, 268, 286, 287, 290, 302}
UNRESOLVED = {257, 258, 266}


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
    spain = {row["id"] for row in json.loads(bodies[IBERIA])["rows"]}
    maghreb = {row["stable_id"] for row in json.loads(bodies[MAGHREB])["source"]["rows"]}
    anatolia = {row["id"] for row in json.loads(bodies[ANATOLIA])["rows"]}
    levant = {row["id"] for row in json.loads(bodies[LEVANT])["source"]["source_rows"]}
    counts_by_batch = [len(group) for group in (first, west, low, spain, maghreb, anatolia, levant)]
    prior = first | west | low | spain | maghreb | anatolia | levant
    chosen = set(REVIEW_IDS)
    require(counts_by_batch == [41, 8, 12, 12, 7, 13, 14] and len(prior) == 107,
            "Prior Factions or Campaigns cohorts differ")
    require(not chosen & prior, "Regional docket overlaps a prior batch")
    cw = json.loads(bodies[CW])
    by_id = {row["index"]: row for row in cw}
    require(len(by_id) == len(cw) == len({row["region"] for row in cw}), "Duplicate stable ID or token")
    active = {row["index"] for row in cw if row["active"]}
    require(len(active) == 1618 and prior | chosen <= active, "Active region universe drift")

    scope = runpy.run_path(str(root / PARSER))
    actors_in_scene = runpy.run_path(str(root / ACTOR_PARSER))["actors_in_scene"]
    bodies_by_region, selectors, counts = {}, {}, {}
    actor_rows, dormant = {}, {}
    for name, path in (("imperial", SCENE), ("editing", EDIT)):
        scene = scope["syntax_view"](bodies[path])
        rows = scope["parse_settlements"](bodies[path])
        actor_rows[name] = actors_in_scene(bodies[path], scene)
        blocks = list(re.finditer(rb"(?m)^faction[ 	]+([a-z][a-z0-9_]*),", scene))
        dormant[name] = {
            m[1].decode(): bool(re.search(rb"(?m)^dead_until_resurrected\b",
                scene[m.end(): blocks[i + 1].start() if i + 1 < len(blocks) else len(scene)]))
            for i, m in enumerate(blocks)
        }
        bodies_by_region[name] = {row["region"]: row for row in rows}
        require(len(bodies_by_region[name]) == len(rows), "Duplicate scene settlement")
        counts[name] = Counter(row["owner"] for row in rows)
        selectors[name] = {
            token: m[1].decode()
            for m in re.finditer(rb"(?ms)^(playable|unlockable|nonplayable)[ \t]*\r?\n(.*?)^end[ \t]*\r?$", scene)
            for token in m[2].decode("ascii").split()
        }
    require(all(re.findall(rb"(?m)^start_date[ \t]+([^\r\n]+)", bodies[path]) == [b"1180 summer"]
                for path in (SCENE, EDIT)), "Scene opening drift")
    declarations = {}
    for m in re.finditer(rb"(?m)^faction[ \t]+([a-z][a-z0-9_]*)([^\r\n]*)", bodies[FACTIONS]):
        key = m[1].decode()
        require(key not in declarations, "Duplicate native declaration")
        declarations[key] = {"line": bodies[FACTIONS].count(b"\n", 0, m.start()) + 1,
                             "qualifier": m[2].strip().decode() or None}
    require(len(declarations) == 93, "Faction declaration census drift")
    needed = ("byzantine_empire", "venice", "hungary", "serbia", "bosnia", "sicily", "slave")
    require(set(needed) <= declarations.keys(), "Expected scenario carriers missing")
    availability = {key: dict(declarations[key], scenes={
        name: {"selector": selectors[name][key], "holdings": counts[name][key],
               "dead_until_resurrected": dormant[name][key]}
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
        imperial_owner = scenes["imperial"]["owner_section"]
        require(imperial_owner == (row["owner"] or "slave"), "Imperial/crosswalk owner drift")
        if stable_id == 301:
            require(row["owner"] == "" and imperial_owner == "slave" and scenes["editing"] is None,
                    "Independents or sparse Editing witness drift")
        else:
            require(scenes["editing"] is not None and scenes["editing"]["owner_section"] == imperial_owner,
                    "Expected agreeing Editing owner")
        marker = {name: [record for record in actors if record["point"] == row["city_game_xy"]]
                  for name, actors in actor_rows.items()}
        require(len(marker["imperial"]) == 1 and not marker["editing"], "Marker actor cohort drift")
        require(marker["imperial"][0]["owner_section"] == imperial_owner, "Actor scene owner mismatch")
        receiving_controls = None
        if stable_id in REVIEW_CARRIERS:
            candidate = REVIEW_CARRIERS[stable_id]
            receiving_controls = {"section": candidate, "same_name_actors": [
                record for record in actor_rows["imperial"]
                if record["owner_section"] == candidate and record["name"] == marker["imperial"][0]["name"]
            ]}
        result.append({
            "marker_actors": marker, "historical_candidate_actor_witness": receiving_controls,
            "id": stable_id, "region": region, "settlement": row["settlement"],
            "point": row["city_game_xy"], "crosswalk_owner": row["owner"],
            "frontiers_certified": row["geographic_frontiers_certified"],
            "base_creator": native_regions[first_row + 1].strip(), "definition_line": native_line + 1,
            "definition_ordinal": row["native_definition_ordinal"], "scenes": scenes,
        })
    coverage = {"active_total": len(active), "prior_disjoint_ids": len(prior),
                "balkans_adriatic_ids": len(chosen), "distinct_ids_across_eight_batches": len(prior | chosen),
                "outside_batches": len(active - (prior | chosen))}
    return result, coverage, availability


def check(root, review):
    require(review["schema"] == "dlva-factions-western-balkans-adriatic/1"
            and review["status"] == "HELD_EVIDENCE_ONLY_HEIGHT_FIRST", "Wrong evidence envelope")
    current, coverage, availability = derive(root, review["inputs"])
    require(current == [row["current"] for row in review["rows"]], "Current fields differ")
    require(coverage == review["coverage"] and availability == review["faction_source_availability"],
            "Coverage or faction availability differs")
    require(all(row["id"] == row["current"]["id"] and row["native_operation"] is None
                and row["historical"]["sources"]
                and set(row["historical"]["sources"]) <= review["sources"].keys()
                for row in review["rows"]), "Unexpected native operation, missing source or wrong stable ID")
    require({row["id"] for row in review["rows"] if row["decision"] == "RETAIN_SEAT_SCOPE"} == RETAIN
            and {row["id"] for row in review["rows"] if row["decision"] == "HOLD_LOCAL_AUTHORITY"} == UNRESOLVED
            and {row["id"]: row["historical_carrier"] for row in review["rows"]
                 if row["decision"] == "HOLD_CARRIER_REVIEW"} == REVIEW_CARRIERS,
            "Unreviewed disposition or historical carrier")
    require(not review["native_changes"] and review["native_test"] == "NOT_RUN",
            "Unexpected implementation scope")
    return {"status": "MATCH_SOURCE_ONLY", "rows": len(current),
            "coverage": coverage, "native_test": "NOT_RUN"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    args = parser.parse_args()
    try:
        review = json.loads(Path(__file__).with_name("REVIEW.json").read_bytes())
        print(json.dumps(check(args.root, review), sort_keys=True))
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as error:
        print(json.dumps({"status": "HOLD", "reason": str(error)}))
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

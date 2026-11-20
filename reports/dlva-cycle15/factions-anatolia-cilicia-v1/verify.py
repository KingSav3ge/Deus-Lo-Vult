"""Reproduce the source joins in the held twelve-seat review."""
import argparse
from bisect import bisect_right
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
NAMES = f"{PROFILE}/descr_names.txt"
CW = "RUNTIME-REGION-CROSSWALK.json"
BUILD = "CURRENT-BUILD.json"
PARSER = "tools/validate_settlement_cores.py"
PRIOR1 = "reports/dlva-cycle11/factions-regional-sweep-v1/SWEEP.json"
MAGHREB = "reports/dlva-cycle14/campaigns-maghreb-opening-docket-v1/DOCKET.json"
IBERIA = "reports/dlva-cycle14/factions-iberian-frontiers-v1/REVIEW.json"
PRIOR3 = "reports/dlva-cycle13/factions-low-countries-marches-v1/REVIEW.json"
PRIOR2 = "reports/dlva-cycle12/campaigns-western-opening-sweep-v1/SOURCE.json"
FILES = {SCENE, EDIT, REGIONS, FACTIONS, NAMES, CW, BUILD, PARSER, PRIOR1, PRIOR2, PRIOR3, IBERIA, MAGHREB}
REVIEW_IDS = [329, 331, 333, 335, 336, 337, 340, 352, 353, 355, 358, 364, 366]


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def actors_in_scene(raw, code):
    faction = list(re.finditer(rb"(?m)^faction[ 	]+([a-z][a-z0-9_]*)[ 	]*,", code))
    starts = [m.start() for m in faction]
    result = []
    for actor in re.finditer(rb"(?m)^character[ 	]+([^\r\n]+)", code):
        position = re.search(rb"\bx[ 	]+(\d+),[ 	]*y[ 	]+(\d+)\b", actor[1])
        if not position:
            continue
        owner = faction[bisect_right(starts, actor.start()) - 1][1].decode()
        require(actor.start() > starts[0], "Actor outside scene owner section")
        tokens = [entry.strip() for entry in actor[1].decode().split(",")]
        sub = tokens.pop(0).split()[1] if tokens[0].startswith("sub_faction ") else None
        army = re.compile(rb"\r?\n[ 	]*army[ 	]*\r?\n((?:[ 	]*unit[ 	]+[^\r\n]+\r?\n)+)").match(raw, actor.end())
        units = [] if army is None else [
            {"type": m[1].decode().strip(), "experience": int(m[2]),
             "armour": int(m[3]), "weapon": int(m[4])}
            for m in re.finditer(rb"(?m)^[ 	]*unit[ 	]+(.+?)[ 	]+exp[ 	]+(\d+)[ 	]+armour[ 	]+(\d+)[ 	]+weapon_lvl[ 	]+(\d+)", army[1])
        ]
        end = actor.end() if army is None else army.end()
        result.append({"name": tokens[0], "owner_section": owner, "sub_faction": sub,
                       "role": tokens[1], "leader": "leader" in tokens,
                       "point": list(map(int, position.groups())), "units": units,
                       "line": raw.count(b"\n", 0, actor.start()) + 1,
                       "header": pin(raw[actor.start():actor.end()]),
                       "actor_and_army": pin(raw[actor.start():end])})
    return result


def derive(root, pins):
    require(set(pins) == FILES, "Wrong file cohort")
    bodies = {}
    for path, expected in pins.items():
        raw = (root / path).read_bytes()
        require(pin(raw) == expected, f"Source pin mismatch: {path}")
        bodies[path] = raw
    build = json.loads(bodies[BUILD])
    for path in (SCENE, EDIT, REGIONS, FACTIONS, NAMES):
        require(build["active_authoring_data"][path.removeprefix("authoring/current-source36/")]
                == pins[path], f"Selected provider mismatch: {path}")

    first = set(json.loads(bodies[PRIOR1])["partition"]["active_stable_ids"])
    west = {row["stable_id"] for row in json.loads(bodies[PRIOR2])["selected_rows"]}
    low = {row["id"] for row in json.loads(bodies[PRIOR3])["rows"]}
    spain = {row["id"] for row in json.loads(bodies[IBERIA])["rows"]}
    maghreb_rows = json.loads(bodies[MAGHREB])["source"]["rows"]
    maghreb = {row["stable_id"] for row in maghreb_rows}
    prior = first | west | low | spain | maghreb
    chosen = set(REVIEW_IDS)
    require((len(first), len(west), len(low), len(spain), len(maghreb), len(prior)) == (41, 8, 12, 12, 7, 80),
            "Prior coverage drift")
    require(not chosen & prior, "Regional review overlaps a prior batch")
    cw = json.loads(bodies[CW])
    by_id = {row["index"]: row for row in cw}
    require(len(by_id) == len(cw) == len({row["region"] for row in cw}), "Duplicate stable ID or token")
    active = {row["index"] for row in cw if row["active"]}
    require(len(active) == 1618 and prior | chosen <= active, "Active region universe drift")

    scope = runpy.run_path(str(root / PARSER))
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
    require(re.findall(rb"(?m)^start_date[ \t]+([^\r\n]+)", bodies[SCENE]) == [b"1180 summer"],
            "Imperial scene context drift")
    declarations = {}
    for m in re.finditer(rb"(?m)^faction[ \t]+([a-z][a-z0-9_]*)([^\r\n]*)", bodies[FACTIONS]):
        key = m[1].decode()
        require(key not in declarations, "Duplicate native declaration")
        declarations[key] = {"line": bodies[FACTIONS].count(b"\n", 0, m.start()) + 1,
                             "qualifier": m[2].strip().decode() or None}
    require(len(declarations) == 93, "Faction declaration census drift")
    needed = ("byzantine_empire", "rum", "cilicia", "almohads", "slave")
    require(set(needed) <= declarations.keys(), "Expected Iberian carriers missing")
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
        imperative_owner = scenes["imperial"]["owner_section"]
        require(imperative_owner == (row["owner"] or "slave"), "Imperial/crosswalk owner drift")
        if stable_id in {333, 335, 336, 340, 352, 353, 364, 366}:
            require(row["owner"] == "" and imperative_owner == "slave" and scenes["editing"] is None,
                    "Independents or sparse Editing witness drift")
        else:
            require(scenes["editing"] is not None and scenes["editing"]["owner_section"] == imperative_owner,
                    "Expected agreeing Editing owner")
        marker = {name: [record for record in actors if record["point"] == row["city_game_xy"]]
                  for name, actors in actor_rows.items()}
        require(len(marker["imperial"]) == 1 and not marker["editing"], "Marker actor cohort drift")
        require(marker["imperial"][0]["owner_section"] == imperative_owner, "Actor scene owner mismatch")
        receiving_controls = {
            owner: [record for record in actor_rows["imperial"]
                    if record["owner_section"] == owner and record["name"] == marker["imperial"][0]["name"]
                    and record["point"] != row["city_game_xy"]]
            for owner in ("rum", "byzantine_empire", "cilicia")
        }
        result.append({
            "marker_actors": marker, "same_name_in_reviewed_receiving_sections": receiving_controls,
            "id": stable_id, "region": region, "settlement": row["settlement"],
            "point": row["city_game_xy"], "crosswalk_owner": row["owner"],
            "frontiers_certified": row["geographic_frontiers_certified"],
            "base_creator": native_regions[first_row + 1].strip(), "definition_line": native_line + 1,
            "definition_ordinal": row["native_definition_ordinal"], "scenes": scenes,
        })
    examples = []
    for row in maghreb_rows:
        if row["stable_id"] not in {627, 628}:
            continue
        prior_actor, = row["scenes"]["imperial_campaign"]["residents"]
        name = prior_actor["name_token"]
        current = [r for r in actor_rows["imperial"] if r["name"] == name]
        source, = [r for r in current if r["owner_section"] == "slave"
                   and r["point"] == row["coordinates"] and r["sub_faction"] == "almohads"]
        namesake, = [r for r in current if r["owner_section"] == "almohads"]
        require(source["actor_and_army"] == prior_actor["record"], "Maghreb resident body drift")
        require(namesake["point"] in row["same_name_in_almohads_if_transferred"],
                "Maghreb name preimage differs")
        examples.append({"existing_review_id": row["stable_id"], "intended_actor": source,
                         "existing_namesake": namesake})
    require(len(examples) == 2, "Maghreb preimage cohort mismatch")
    coverage = {"active_total": len(active), "prior_disjoint_ids": len(prior),
                "anatolia_cilicia_ids": len(chosen), "distinct_ids_across_six_batches": len(prior | chosen),
                "outside_batches": len(active - (prior | chosen))}
    pool = re.split(rb"(?m)^faction:[ 	]*almohads[ 	]*\r?$", bodies[NAMES])[1]
    men = pool.split(b"faction:", 1)[0].split(b"women", 1)[0].splitlines()
    trial_labels = ["Mahbub", "Majlad"]
    for label in trial_labels:
        token = label.encode()
        require(sum(line.strip() == token for line in men) == 1, "Almohad first-name pool drift")
        pattern = rb"(?<![A-Za-z0-9_])" + token + rb"(?![A-Za-z0-9_])"
        require(not any(re.search(pattern, bodies[path]) for path in (SCENE, EDIT)),
                "Trial label is already present in either scene")
    identity_review = {"preimages": examples, "unassigned_pool_options": trial_labels,
                       "selected_rename": None, "merge_allowed": False,
                       "visible_name_provider_qualified": False}
    return result, coverage, availability, identity_review



def check(root, review):
    require(review["schema"] == "dlva-factions-anatolia-cilicia/1"
            and review["status"] == "HELD_EVIDENCE_ONLY_HEIGHT_FIRST", "Wrong evidence envelope")
    result, coverage, availability, examples = derive(root, review["inputs"])
    require(examples == review["attab_attiyah_no_merge_review"], "Maghreb witness differs")
    require(result == [row["current"] for row in review["rows"]], "Current fields differ")
    require(coverage == review["coverage"] and availability == review["faction_source_availability"],
            "Partition coverage or availability differs")
    require(all(row["native_change"] is None and row["proposed_native_owner"] is None
                and row["sources"] and all(key in review["sources"] for key in row["sources"])
                for row in review["rows"]), "Review leaked a native edit or unbound evidence")
    holds = {row["id"]: row.get("historical_seat_carrier_to_review")
             for row in review["rows"] if row["decision"] == "HOLD_SEAT_CARRIER_REVIEW"}
    require(holds == {336: "byzantine_empire", 340: "byzantine_empire", 352: "rum",
                      353: "rum", 364: "byzantine_empire", 366: "rum"}, "Historical scope broadened")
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

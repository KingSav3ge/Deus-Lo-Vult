"""Audit occupied actor hosts. The reversible preview uses only synthetic records."""
import argparse
from bisect import bisect_right
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import struct
import sys

PROFILE = "authoring/current-source36/data"
CAMPAIGN = f"{PROFILE}/world/maps/campaign"
SCENE = f"{CAMPAIGN}/imperial_campaign/descr_strat.txt"
EDITING = f"{CAMPAIGN}/Ascendance_Editing/descr_strat.txt"
MAP = f"{PROFILE}/world/maps/base/map_regions.tga"
EDU = f"{PROFILE}/export_descr_unit.txt"
FACTIONS = f"{PROFILE}/descr_sm_factions.txt"
PARSER = "tools/validate_settlement_cores.py"
SWEEP = "reports/dlva-cycle11/factions-regional-sweep-v1/SWEEP.json"
CROSSWALK = "RUNTIME-REGION-CROSSWALK.json"
BUILD = "CURRENT-BUILD.json"
INPUTS = {SCENE, EDITING, MAP, EDU, FACTIONS, PARSER, SWEEP, CROSSWALK, BUILD}
CASES = {42: ("sweden", "Asbjorn"), 40: ("sweden", "Alf"),
         10: ("scotland", "Aengus"), 1: ("scotland", "Amlaib")}
ACTOR = re.compile(rb"(?m)^character[ \t]+([^\r\n]+)")
FACTION = re.compile(rb"(?m)^faction[ \t]+([a-z][a-z0-9_]*)[ \t]*,")
UNIT = re.compile(rb"(?m)^[ \t]*unit[ \t]+(.+?)[ \t]+exp[ \t]+")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def read_inputs(root, contract):
    require(contract["schema"] == "dlva-cycle12-actor-host-inputs/1" and
            set(contract["files"]) == INPUTS, "Wrong input cohort")
    bodies = {}
    for relative, expected in contract["files"].items():
        raw = (root / relative).read_bytes()
        require(pin(raw) == expected, f"Pin mismatch: {relative}")
        bodies[relative] = raw
    native = json.loads(bodies[BUILD])["active_authoring_data"]
    for relative in (SCENE, EDITING, MAP, EDU, FACTIONS):
        require(native[relative.removeprefix("authoring/current-source36/")] == pin(bodies[relative]),
                f"Wrong selected native provider: {relative}")
    return bodies


def placement_refusals(source, destination, actor):
    reasons = []
    if destination["owner"] != actor["faction"] or not destination["land_marker"]:
        reasons.append("destination_not_proved_friendly_land")
    if destination["actors"]:
        reasons.append("destination_already_occupied")
    if source["remaining_companies_after_departure"] == 0:
        reasons.append("departure_removes_only_observed_local_companies")
    return reasons


def synthetic_checks():
    """Exercise a friendly vacancy without authoring any real actor coordinates."""
    actor = {"name": "TestGeneral", "faction": "example", "companies": ["test-company"]}
    before = {"origin": {"owner": "example", "land_marker": True, "actors": [actor],
                         "remaining_companies_after_departure": 1},
              "vacancy": {"owner": "example", "land_marker": True, "actors": []}}
    current = deepcopy(before)
    require(not placement_refusals(current["origin"], current["vacancy"], actor), "Positive fixture refused")
    current["vacancy"]["actors"].append(current["origin"]["actors"].pop())
    require(not current["origin"]["actors"] and current["vacancy"]["actors"] == [actor],
            "Synthetic preview changed unexpected fields")
    current["origin"]["actors"].append(current["vacancy"]["actors"].pop())
    require(current == before, "Synthetic inverse changed the original state")
    vacancy = before["vacancy"]
    for proposal, expected in [
        ({**vacancy, "owner": "other"}, ["destination_not_proved_friendly_land"]),
        ({**vacancy, "land_marker": False}, ["destination_not_proved_friendly_land"]),
        ({**vacancy, "actors": [actor]}, ["destination_already_occupied"]),
    ]:
        require(placement_refusals(before["origin"], proposal, actor) == expected,
                "Unsafe synthetic target was accepted")
    require(placement_refusals({**before["origin"], "remaining_companies_after_departure": 0}, vacancy, actor)
            == ["departure_removes_only_observed_local_companies"], "Empty synthetic origin was accepted")
    return {"synthetic_forward_inverse_exact": True, "refusals_checked": 4,
            "actual_scene_bytes_materialized_as_output": False}


def marker_support(raw):
    width, height = 3400, 1540
    header = struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0, width, height, 24, 0)
    require(raw[:18] == header and len(raw) == 18 + 3 * width * height, "Wrong region map frame")

    def pixel(x, y):
        offset = 18 + 3 * (y * width + x)
        return tuple(raw[offset:offset + 3][::-1])

    def supports(row):
        x, y = row["city_game_xy"]
        require(0 <= x < width and 0 <= y < height, "Marker outside the selected TGA")
        neighbors = {pixel(a, b) for a, b in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
                     if 0 <= a < width and 0 <= b < height}
        own = tuple(row["rgb"])
        return own not in {(0, 0, 0), (255, 255, 255), (41, 140, 233)} and pixel(x, y) == (0, 0, 0) and own in neighbors

    return supports


def placements(scene, code):
    faction_headers = list(FACTION.finditer(code))
    positions = [match.start() for match in faction_headers]
    result = {}
    for match in ACTOR.finditer(code):
        coordinate = re.search(rb"\bx[ \t]+(\d+),[ \t]*y[ \t]+(\d+)\b", match[1])
        if coordinate is None:
            continue
        faction_index = bisect_right(positions, match.start()) - 1
        require(faction_index >= 0, "Actor outside of faction block")
        faction = faction_headers[faction_index][1].decode()
        point = tuple(map(int, coordinate.groups()))
        fields = [part.strip() for part in match[1].decode("utf-8").split(",")]
        stack = []
        end = match.end()
        army = re.compile(rb"\r?\n[ \t]*army[ \t]*\r?\n").match(scene, end)
        if army is not None:
            end = army.end()
            while True:
                line_end = scene.find(b"\n", end)
                if line_end < 0:
                    break
                unit = UNIT.match(scene[end:line_end])
                if unit is None:
                    break
                stack.append(unit[1].decode())
                end = line_end + 1
        result.setdefault(point, []).append({
            "faction": faction, "name": fields[0], "kind": fields[1], "leader": "leader" in fields,
            "header_sha256": sha256(scene[match.start():match.end()]).hexdigest(),
            "scene_line": scene.count(b"\n", 0, match.start()) + 1, "army_types": stack,
            "header_and_army_span_sha256": sha256(scene[match.start():end]).hexdigest(),
        })
    return result


def unit_definitions(edu, names):
    wanted = {}
    for block in re.split(rb"(?m)^type[ \t]+", edu)[1:]:
        unit = block.splitlines()[0].strip().decode()
        if unit not in names:
            continue
        require(unit not in wanted, f"Duplicate unit definition: {unit}")
        ownership = re.search(rb"(?m)^ownership[ \t]+([^\r\n;]+)", block)[1]
        owners = [item.strip().decode() for item in ownership.split(b",")]
        count = int(re.search(rb"(?m)^soldier[ \t]+[^,]+,[ \t]*(\d+)", block)[1])
        costs = re.search(rb"(?m)^stat_cost[ \t]+\d+,[ \t]*(\d+),[ \t]*(\d+)", block)
        wanted[unit] = {"owners_in_review": sorted({"sweden", "scotland", "denmark", "england", "norway"} & set(owners)),
                        "nominal_men": count, "nominal_value": int(costs[1]), "nominal_upkeep": int(costs[2])}
    require(set(wanted) == names, "Missing exact unit definitions")
    return wanted


def audit(root, contract):
    bodies = read_inputs(root, contract)
    tools = runpy.run_path(str(root / PARSER))
    prior = json.loads(bodies[SWEEP])
    partition = set(prior["partition"]["active_stable_ids"])
    require(len(partition) == 41 and set(CASES) <= partition, "Wrong prior regional batch")
    require(prior["source_inputs"][SCENE] == pin(bodies[SCENE]) and
            prior["source_inputs"][EDITING] == pin(bodies[EDITING]) and
            prior["source_inputs"][CROSSWALK] == pin(bodies[CROSSWALK]), "Cycle 11 witness drift")
    rows = json.loads(bodies[CROSSWALK])
    by_region = {row["region"]: row for row in rows}
    require(len(by_region) == len({row["index"] for row in rows}) == len(rows), "Duplicate stable records")
    factions = {match[1].decode() for match in
                re.finditer(rb"(?m)^faction[ \t]+([a-z][a-z0-9_]*)(?=[\r\n \t,])", bodies[FACTIONS])}
    require({"sweden", "scotland", "denmark", "england", "norway"} <= factions, "Faction roster drift")
    supports = marker_support(bodies[MAP])
    ownership_factions = sorted({owner for owner, _ in CASES.values()})
    scene = bodies[SCENE]
    actors = placements(scene, tools["syntax_view"](scene))
    editing = bodies[EDITING]
    editing_actors = placements(editing, tools["syntax_view"](editing))
    imperial_rows = tools["parse_settlements"](scene)
    editing_rows = {row["region"]: row for row in tools["parse_settlements"](editing)}
    rosters = {owner: [] for owner in ownership_factions}
    for site in imperial_rows:
        owner = site["owner"]
        if owner not in rosters:
            continue
        row = by_region[site["region"]]
        point = tuple(row["city_game_xy"])
        require(row["active"] and not row["wasteland"] and row["owner"] == owner
                and editing_rows[site["region"]]["owner"] == owner, "Host owner or status drift")
        marker_actors = actors.get(point, [])
        require(len(marker_actors) == 1 and marker_actors[0]["faction"] == owner, "Expected one current local actor")
        require(supports(row), "Expected proven land marker")
        rosters[owner].append({
            "id": row["index"], "region": row["region"], "settlement": row["settlement"],
            "owner": owner, "point": list(point), "tier": site["level"],
            "settlement_block_sha256": sha256(site["raw"]).hexdigest(),
            "first_41": row["index"] in partition, "land_marker": True, "actors": marker_actors,
            "inline_settlement_companies": len(UNIT.findall(site["raw"])),
            "editing_marker_actor_count": len(editing_actors.get(point, [])),
        })
    require([len(rosters[k]) for k in ownership_factions] == [8, 8], "Unexpected source holding count")
    reviewed = {}
    for stable_id, (owner, token) in CASES.items():
        hosts = rosters[owner]
        source = next(item for item in hosts if item["id"] == stable_id)
        actor, = source["actors"]
        require(actor["name"] == token and bool(actor["army_types"]), "Named carrier or army drift")
        candidates = [item for item in hosts if item is not source]
        proposed_move_origin = {"remaining_companies_after_departure": source["inline_settlement_companies"]}
        dispositions = {str(item["id"]): placement_refusals(proposed_move_origin, item, actor)
                        for item in candidates}
        require(all(dispositions.values()), "Unexpected viable host needs review")
        reviewed[str(stable_id)] = {
            "actor": token, "faction": owner, "leader": actor["leader"],
            "local_inline_companies": source["inline_settlement_companies"], "held": True,
            "resolved_destination": None, "receiving_scene_edit": None,
            "alternative_host_dispositions": dispositions,
        }
    require(reviewed["1"]["leader"] and all(not reviewed[str(i)]["leader"] for i in (42, 40, 10)),
            "Leader qualification drift")
    names = {unit for hosts in rosters.values() for host in hosts
             for actor in host["actors"] for unit in actor["army_types"]}
    require(names == {"Peasants", "NE Bodyguard"}, "Unexpected starting troop types")
    units = unit_definitions(bodies[EDU], names)
    for faction in ownership_factions:
        require(all(faction in facts["owners_in_review"] for facts in units.values()), "Current actor unit ownership drift")
    return {"schema": "dlva-cycle12-actor-host-result/1", "base": contract["base"],
            "status": "HOLD_NO_DEFENSIBLE_SETTLEMENT_RELOCATION",
            "holdings": rosters, "cases": reviewed, "unit_definitions": units,
            "synthetic": synthetic_checks(), "native_test": "NOT_RUN", "runtime_operations": []}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    root = parser.parse_args().root
    try:
        contract = json.loads(Path(__file__).with_name("INPUTS.json").read_bytes())
        print(json.dumps(audit(root, contract), indent=2, sort_keys=True))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, StopIteration) as e:
        print(json.dumps({"status": "REFUSED_INPUT", "reason": str(e), "native_test": "NOT_RUN"}))
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

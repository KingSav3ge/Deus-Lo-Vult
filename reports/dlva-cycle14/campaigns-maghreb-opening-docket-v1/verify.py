"""Verify the held Maghreb docket from its exact Alpha 1.13 Git blobs."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
from types import ModuleType


COMMIT = "bc7246a7723b2ba4f66bd900deb4b0bc23b948e9"
TREE = "1d3cecc8bd3db01c509c3350668ded3a43140925"
IDS = (627, 628, 642, 645, 649, 650, 669)
ROOT = "authoring/current-source36/"
SCENES = {name: f"data/world/maps/campaign/{name}/descr_strat.txt"
          for name in ("imperial_campaign", "Ascendance_Editing")}
CAPTIONS = tuple(f"data/text/{lang}imperial_campaign_regions_and_settlement_names.txt"
                 for lang in ("", "english/"))
REGIONS = "data/world/maps/base/descr_regions.txt"
FACTIONS = "data/descr_sm_factions.txt"
EDU = "data/export_descr_unit.txt"
BASELINE = "CURRENT-SOURCE-BASELINE.json"
CW = "RUNTIME-REGION-CROSSWALK.json"
ROUTES = "reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json"
CALENDAR = "preview/systems/fixed-quarter-calendar-v1/CONTRACT.json"
PARSER = "tools/validate_settlement_cores.py"
PRIOR = (
    "reports/dlva-cycle11/factions-regional-sweep-v1/SWEEP.json",
    "reports/dlva-cycle12/campaigns-western-opening-sweep-v1/SOURCE.json",
    "reports/dlva-cycle13/campaigns-angouleme-bearn-opening-v1/EVIDENCE.json",
    "reports/dlva-cycle13/factions-low-countries-marches-v1/REVIEW.json",
)
GIT_PATHS = (BASELINE, CW, ROUTES, CALENDAR, PARSER, *PRIOR,
             *(ROOT + p for p in (*SCENES.values(), *CAPTIONS, REGIONS, FACTIONS, EDU)))


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def one(items, context):
    require(len(items) == 1, f"Expected one {context}, got {len(items)}")
    return items[0]


def pin(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], stderr=subprocess.PIPE)


def load(repo):
    require(git(repo, "rev-parse", f"{COMMIT}^{{tree}}").decode().strip() == TREE,
            "Wrong Alpha 1.13 Git tree")
    return {path: git(repo, "cat-file", "blob", f"{COMMIT}:{path}") for path in GIT_PATHS}


def faction_block(data, key):
    headers = list(re.finditer(rb"(?m)^faction[ \t]+([^\s,]+)[^\r\n]*", data))
    index = one([i for i, m in enumerate(headers) if m[1].decode() == key], key)
    start = headers[index].start()
    end = headers[index + 1].start() if index + 1 < len(headers) else len(data)
    return data[start:end]


def inspect_scene(data, name, parser):
    code = parser.syntax_view(data)
    for field, value in ((b"campaign", name.encode()), (b"start_date", b"1180 summer"),
                         (b"timescale", b"0.50")):
        seen = re.findall(rb"(?m)^" + field + rb"[ \t]+([^\r\n]+)", code)
        require(seen == [value], f"{name} has unexpected {field.decode()}")
    factions = list(re.finditer(rb"(?m)^faction[ \t]+([^\s,]+)[ \t]*,", code))
    require(sum(m[1] == b"almohads" for m in factions) == 1
            and sum(m[1] == b"slave" for m in factions) == 1, "Missing owner sections")
    settlements = parser.parse_settlements(data)
    by_region = {settlement["region"]: settlement for settlement in settlements}
    require(len(by_region) == len(settlements), f"Duplicate settlement in {name}")
    actors = {}
    for line in re.finditer(rb"(?m)^character[ \t]+[^\r\n]*", code):
        xy = one(re.findall(rb"\bx\s+(\d+),\s*y\s+(\d+)\b", line[0]),
                 "character coordinate")
        point = tuple(map(int, xy))
        actors.setdefault(point, []).append(line)
    return data, code, factions, by_region, actors


def seat_scene(scene, region, point, parser):
    data, code, factions, settlements, actors = scene
    residents = actors.get(point, [])
    holding = settlements.get(region)
    if holding is None:
        require(not residents, f"Actor without settlement at reviewed point: {region}")
        return {"settlement_status": "ABSENT", "owner_section": None, "residents": []}

    raw = holding["raw"]
    creator = one(re.findall(rb"(?m)^[ \t]*faction_creator[ \t]+(\w+)", raw), "creator")
    output = {"settlement_status": "PRESENT", "owner_section": holding["owner"],
              "creator": creator.decode(), "kind": holding["kind"], "tier": holding["level"],
              "population": holding["population"], "buildings": [list(entry) for entry in parser.buildings(raw)],
              "line": data.count(b"\n", 0, holding["start"]) + 1, "block": pin(raw), "residents": []}
    require(len(residents) <= 1, f"Multiple coordinate-bound residents at {region}")
    for line in residents:
        owner = [m[1].decode() for m in factions if m.start() < line.start()][-1]
        require(owner == holding["owner"], f"Resident owner differs at {region}")
        header = re.fullmatch(
            rb"character[ \t]+(?:sub_faction (\w+), )?(\w+), general, male, age (\d+), x \d+, y \d+",
            line[0].rstrip(),  # Current cohort consists of simple general records.
        )
        require(header is not None, f"Unexpected actor class or flags at {region}")
        suffix = re.match(rb"\r?\narmy[ \t]*\r?\n(?:unit[ \t]+[^\r\n]+\r?\n)+", code[line.end():])
        require(suffix is not None, f"Missing or unsupported coordinate-bound army: {region}")
        end = line.end() + suffix.end()
        require(re.match(rb"[ \t]*\r?\n", code[end:]) is not None,
                f"Unrecognized trailing actor/army fields at {region}")
        units = []
        for unit in re.finditer(rb"(?m)^unit[ \t]+(.+?)[ \t]+exp (\d+) armour (\d+) weapon_lvl (\d+)\r?$",
                                suffix[0]):
            units.append(dict(zip(("type", "experience", "armour", "weapon"),
                                  (unit[1].decode(), *map(int, unit.groups()[1:])))))
        require(len(units) == len(re.findall(rb"(?m)^unit\b", suffix[0])),
                f"Unexpected unit record at {region}")
        output["residents"].append({
            "name_token": header[2].decode(), "role": "general", "age": int(header[3]),
            "actor_flags": [], "owner_section": owner,
            "explicit_sub_faction": header[1].decode() if header[1] else None,
            "line": data.count(b"\n", 0, line.start()) + 1,
            "record": pin(data[line.start():end]), "companies": units,
        })
    return output


def derive(bodies):
    baseline = json.loads(bodies[BASELINE])
    require(baseline["active_native_authoring_root"] + "/" == ROOT, "Unexpected authoring root")
    for path in (*SCENES.values(), *CAPTIONS, REGIONS, FACTIONS, EDU):
        require(baseline["active_authoring_data"][path] == pin(bodies[ROOT + path]),
                f"Selected body mismatch: {path}")
    routes = json.loads(bodies[ROUTES])["targets"]
    for path in SCENES.values():
        route = one([r for r in routes if r["runtime_target_path"] == path], path)
        require(route["after"] == pin(bodies[ROOT + path]) and route["operation"] == "replace"
                and route["canonical_authoring_path"] == ROOT + path, f"Selected scene route mismatch: {path}")
    calendar = json.loads(bodies[CALENDAR])
    require(calendar["boundaries"]["0"] == "1180-04-14"
            and calendar["calendar"] == "historical_Julian_label_no_conversion"
            and calendar["native_effects"]["event_delivery"] is False, "April design drift")

    prior = [json.loads(bodies[path]) for path in PRIOR]
    first = prior[0]["partition"]
    reviewed = set(first["active_stable_ids"] + first["reviewed_findings_ids"])
    reviewed.update(row["stable_id"] for row in prior[1]["selected_rows"])
    reviewed.update(row["source_row"]["stable_id"] for row in prior[2]["rows"])
    reviewed.update(row["id"] for row in prior[3]["rows"])
    require(set(IDS).isdisjoint(reviewed | {620, 622}), "Overlaps previous cohorts or Tunis/Kairouan")
    crosswalk = json.loads(bodies[CW])
    require(len({r["index"] for r in crosswalk}) == len({r["region"] for r in crosswalk}) == len(crosswalk),
            "Duplicate crosswalk identity")
    defs = bodies[ROOT + REGIONS].decode("latin-1")
    for path in CAPTIONS:
        require(bodies[ROOT + path].startswith(b"\xff\xfe"), f"Unexpected caption encoding: {path}")
    texts = [bodies[ROOT + path].decode("utf-16") for path in CAPTIONS]
    declarations = bodies[ROOT + FACTIONS]
    require(b"special_faction_type" not in faction_block(declarations, "almohads")
            and re.search(rb"(?m)^special_faction_type[ \t]+slave_faction\b",
                          faction_block(declarations, "slave")) is not None, "Reserved faction mismatch")

    edu = bodies[ROOT + EDU]
    peasants = one(re.findall(rb"(?ms)^type[ \t]+ME Peasants\r?\n.*?(?=^type[ \t])", edu), "ME Peasants")
    own = one(re.findall(rb"(?m)^ownership[ \t]+([^\r\n]+)", peasants), "EDU ownership")
    require({"almohads", "slave"} <= set(own.decode().replace(",", " ").split()), "Unit owner ineligible")
    era0 = one(re.findall(rb"(?m)^era 0[ \t]+([^\r\n]+)", peasants), "EDU early roster")
    require("almohads" in era0.decode().replace(",", " ").split(), "Missing Almohad era 0 role")
    require(re.findall(rb"(?m)^category[ \t]+(\w+)", peasants) == [b"infantry"], "Unit role drift")
    men = int(one(re.findall(rb"(?m)^soldier[ \t]+ME_Peasants, (\d+),", peasants), "nominal men"))
    cost_line = one(re.findall(rb"(?m)^stat_cost[ \t]+([^\r\n]+)", peasants), "nominal costs")
    _, value, upkeep, *_ = map(int, cost_line.split(b","))
    parser = ModuleType("validate_settlement_cores")
    exec(compile(bodies[PARSER], PARSER, "exec"), vars(parser))
    scenes = {name: inspect_scene(bodies[ROOT + path], name, parser) for name, path in SCENES.items()}
    imperial_data = bodies[ROOT + SCENES["imperial_campaign"]]
    receiver = faction_block(parser.syntax_view(imperial_data), "almohads")
    receiver_names = {}
    for match in re.finditer(
            rb"(?m)^character[ \t]+(?:sub_faction \w+, )?(\w+),[^\r\n]*"
            rb"\bx (\d+), y (\d+)\b", receiver):
        receiver_names.setdefault(match[1].decode(), []).append([int(match[2]), int(match[3])])
    result = []
    for stable in IDS:
        row = one([r for r in crosswalk if r["index"] == stable], f"crosswalk ID {stable}")
        require(row["active"] and not row["wasteland"] and not row["geographic_frontiers_certified"],
                f"Unexpected coverage state for {stable}")
        region, seat = row["region"], row["settlement"]
        prefix = rf"(?m)^{re.escape(region)}\r?\n[ \t]+legion:[^\r\n]+\r?\n"
        creator = one(re.findall(prefix + rf"[ \t]+{re.escape(seat)}\r?\n[ \t]+(\w+)\r?$", defs),
                      f"definition and seat {stable}")
        captions = [tuple(one(re.findall(rf"(?m)^\{{{re.escape(key)}\}}([^\r\n]*)", text), key).strip()
                          for key in (region, seat)) for text in texts]
        require(captions[0] == captions[1] and all(captions[0]), f"Caption mismatch {stable}")
        joined = {name: seat_scene(scene, region, tuple(row["city_game_xy"]), parser)
                  for name, scene in scenes.items()}
        live = joined["imperial_campaign"]
        edit = joined["Ascendance_Editing"]
        owner = row["owner"]
        require(live["owner_section"] == (owner or "slave"), f"Imperial/crosswalk mismatch {stable}")
        require(edit["owner_section"] == (owner or None), f"Editing coverage differs {stable}")
        require(live["creator"] == creator and (not owner or edit["creator"] == creator),
                f"Settlement/base creator differs {stable}")
        require(len(live["residents"]) == 1 and edit["residents"] == [], f"Unexpected site residents {stable}")
        resident = live["residents"][0]
        require(resident["explicit_sub_faction"] == (None if owner else "almohads")
                and resident["companies"] == [{"type": "ME Peasants", "experience": 0, "armour": 0, "weapon": 0}],
                f"Starting status or single company drift at {stable}")
        result.append({
            "stable_id": stable, "region": region, "settlement": seat, "captions": list(captions[0]),
            "coordinates": row["city_game_xy"], "ports": row["ports_game_xy"],
            "crosswalk_owner": owner, "base_creator": creator, "scenes": joined,
            "same_name_in_almohads_if_transferred": receiver_names.get(resident["name_token"], [])
            if not owner else None,
        })
    return {"rows": result, "prior_distinct_excluded": len(reviewed),
            "unit": {"type": "ME Peasants", "definition": pin(peasants),
                     "ownership": own.decode(), "era_0": era0.decode(),
                     "nominal_men": men, "purchase_value": value, "nominal_upkeep": upkeep}}


def check(bodies, docket):
    require(docket["schema"] == "dlva-campaigns-cycle14-maghreb-opening-docket/1"
            and docket["status"] == "HELD_EVIDENCE_ONLY_HEIGHT_FIRST"
            and docket["design_opening"] == "1180-04-14 Julian"
            and docket["source_opening"] == "1180 summer, timescale 0.50 in both selected scenes",
            "Evidence scope or date drift")
    require(docket["baseline"] == {"commit": COMMIT, "tree": TREE}
            and docket["inputs"] == {path: pin(data) for path, data in bodies.items()}, "Exact input pin mismatch")
    require(docket["source"] == derive(bodies), "Docket source join differs")
    require([row["id"] for row in docket["historical_review"]] == list(IDS), "Historical cohort differs")
    require(all(row["sources"] and all(key in docket["source_references"] for key in row["sources"])
                for row in docket["historical_review"]), "Unbound historical source")
    require(docket["native_changes"] == [] and docket["native_tests"] == "NOT_RUN",
            "Unexpected native scope")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--repo", type=Path, default=Path.cwd())
    args = cli.parse_args()
    try:
        packet = json.loads(Path(__file__).with_name("DOCKET.json").read_bytes())
        check(load(args.repo), packet)
    except (KeyError, OSError, subprocess.SubprocessError, ValueError) as exc:
        cli.exit(2, f"HOLD: {exc}\n")
    print("PASS: seven exact two-scene site/army joins, selected inputs and April/Summer separation")

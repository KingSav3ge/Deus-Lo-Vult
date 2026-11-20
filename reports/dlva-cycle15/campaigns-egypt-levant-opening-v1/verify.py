"""Replay the Alpha 1.14 Egypt and Levant docket directly from pinned Git blobs."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
from types import ModuleType


BASE = {"commit": "a75606ad37b6bacf5382d691c06d0d5a9691d5fb",
        "tree": "2b2ea2e9473003699ca5ab83058390ebf110feec"}
IDS = (389, 391, 392, 393, 394, 397, 399, 401, 403, 565, 566, 569, 572, 730)
ROOT = "authoring/current-source36/"
SCENES = {key: f"data/world/maps/campaign/{key}/descr_strat.txt"
          for key in ("imperial_campaign", "Ascendance_Editing")}
CAPTIONS = tuple(f"data/text/{lang}imperial_campaign_regions_and_settlement_names.txt"
                 for lang in ("", "english/"))
REGIONS = "data/world/maps/base/descr_regions.txt"
EDU = "data/export_descr_unit.txt"
FACTIONS = "data/descr_sm_factions.txt"
MANIFEST = "CURRENT-SOURCE-BASELINE.json"
CROSSWALK = "RUNTIME-REGION-CROSSWALK.json"
ROUTES = "reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json"
PARSER = "tools/validate_settlement_cores.py"
CALENDAR = "preview/systems/fixed-quarter-calendar-v1/CONTRACT.json"
PRIOR = tuple("reports/dlva-cycle" + suffix for suffix in (
    "11/factions-regional-sweep-v1/SWEEP.json",
    "12/campaigns-western-opening-sweep-v1/SOURCE.json",
    "13/factions-low-countries-marches-v1/REVIEW.json",
    "13/campaigns-angouleme-bearn-opening-v1/EVIDENCE.json",
    "14/factions-iberian-frontiers-v1/REVIEW.json",
    "14/campaigns-maghreb-opening-docket-v1/DOCKET.json",
))
PATHS = (MANIFEST, CROSSWALK, ROUTES, PARSER, CALENDAR, *PRIOR,
         *(ROOT + key for key in (*SCENES.values(), *CAPTIONS, REGIONS, EDU, FACTIONS)))


def require(ok, label):
    if not ok:
        raise ValueError(label)


def one(items, label):
    require(len(items) == 1, f"Expected one {label}, found {len(items)}")
    return items[0]


def pin(body):
    return {"bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}


def load(repo):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args], stderr=subprocess.PIPE)
    commit = BASE["commit"]
    require(git("rev-parse", f"{commit}^{{tree}}").decode().strip() == BASE["tree"],
            "Wrong Alpha 1.14 tree")
    return {key: git("cat-file", "blob", f"{commit}:{key}") for key in PATHS}


def scene_index(data, name, parser):
    code = parser.syntax_view(data)
    for field, expected in ((b"campaign", name.encode()), (b"start_date", b"1180 summer"),
                            (b"timescale", b"0.50")):
        require(re.findall(rb"(?m)^" + field + rb"[ \t]+([^\r\n]+)", code) == [expected],
                f"{name} {field.decode()} mismatch")
    settlements = parser.parse_settlements(data)
    by_region = {row["region"]: row for row in settlements}
    require(len(by_region) == len(settlements), f"Duplicate settlement in {name}")
    owners = list(re.finditer(rb"(?m)^faction[ \t]+([^\s,]+)[ \t]*,", code))
    keys = [m[1].decode() for m in owners]
    require(len(keys) == len(set(keys)), f"Duplicate faction in {name}")
    actors = {}
    for line in re.finditer(rb"(?m)^character[ \t]+[^\r\n]*", code):
        xy = one(re.findall(rb"\bx\s+(\d+),\s*y\s+(\d+)\b", line[0]), "actor coordinate")
        actors.setdefault(tuple(map(int, xy)), []).append(line)
    return data, code, owners, by_region, actors


def owner_at(owners, index):
    return [row[1].decode() for row in owners if row.start() < index][-1]


def site_record(scene, region, point, parser):
    data, code, owners, holdings, actors = scene
    here = actors.get(point, [])
    site = holdings.get(region)
    if site is None:
        require(not here, f"Coordinate occupied without a settlement at {region}")
        return None
    raw = site["raw"]
    output = {field: site[field] for field in ("owner", "kind", "level", "population")}
    output.update(creator=one(re.findall(rb"(?m)^[ \t]*faction_creator[ \t]+(\w+)", raw),
                              f"creator at {region}").decode(),
                  buildings=[list(entry) for entry in parser.buildings(raw)],
                  line=data.count(b"\n", 0, site["start"]) + 1, block=pin(raw), residents=[])
    for match in here:
        owner = owner_at(owners, match.start())
        require(owner == site["owner"], f"Unexpected actor owning section at {region}")
        header = re.fullmatch(
            rb"character[ \t]+(?:sub_faction (\w+), )?([\w-]+), (named character|general), male,"
            rb"( leader,)? age (\d+), x \d+, y \d+", match[0].rstrip())
        require(header is not None, f"Unrecognized actor header at {region}")
        army = re.match(rb"\r?\narmy\r?\n(?:unit[ \t]+[^\r\n]+\r?\n)+", code[match.end():])
        require(army is not None, f"Missing or unsupported resident army at {region}")
        end = match.end() + army.end()
        require(re.match(rb"[ \t]*\r?\n", code[end:]), f"Extra actor fields at {region}")
        companies = [[unit[1].decode(), *map(int, unit.groups()[1:])] for unit in re.finditer(
            rb"(?m)^unit[ \t]+(.+?)[ \t]+exp (\d+) armour (\d+) weapon_lvl (\d+)\r?$", army[0])]
        require(companies and len(companies) == len(re.findall(rb"(?m)^unit\b", army[0])),
                f"Unrecognized company at {region}")
        output["residents"].append({
            "name": header[2].decode(), "type": header[3].decode(), "is_leader": bool(header[4]),
            "age": int(header[5]), "owning_section": owner,
            "explicit_sub_faction": header[1].decode() if header[1] else None,
            "line": data.count(b"\n", 0, match.start()) + 1, "record": pin(data[match.start():end]),
            "companies_type_exp_armour_weapon": companies,
        })
    return output


def derive(bodies):
    manifest = json.loads(bodies[MANIFEST])
    targets = json.loads(bodies[ROUTES])["targets"]
    require(manifest["active_native_authoring_root"] + "/" == ROOT, "Authoring root mismatch")
    for path in (*SCENES.values(), *CAPTIONS, REGIONS, EDU, FACTIONS):
        require(manifest["active_authoring_data"][path] == pin(bodies[ROOT + path]),
                f"Selected file pin mismatch: {path}")
    for path in SCENES.values():
        route = one([item for item in targets if item["runtime_target_path"] == path], path)
        require(route["operation"] == "replace" and route["canonical_authoring_path"] == ROOT + path
                and route["after"] == pin(bodies[ROOT + path]), f"Selected route mismatch: {path}")
    cal = json.loads(bodies[CALENDAR])
    require(cal["calendar"] == "historical_Julian_label_no_conversion"
            and cal["boundaries"]["0"] == "1180-04-14" and cal["native_effects"]["event_delivery"] is False,
            "Design date scope differs")
    first, western, low, inland, iberian, maghreb = [json.loads(bodies[key]) for key in PRIOR]
    partition = first["partition"]
    reviewed = set(partition["active_stable_ids"] + partition["reviewed_findings_ids"])
    reviewed.update(row["stable_id"] for row in western["selected_rows"])
    reviewed.update(row["id"] for row in low["rows"] + iberian["rows"])
    reviewed.update(row["source_row"]["stable_id"] for row in inland["rows"])
    reviewed.update(row["stable_id"] for row in maghreb["source"]["rows"])
    require(len(reviewed) == 80 and not reviewed.intersection(IDS), "Prior 80 cohort differs")
    parser = ModuleType("validate_settlement_cores")
    exec(compile(bodies[PARSER], PARSER, "exec"), vars(parser))
    crosswalk = json.loads(bodies[CROSSWALK])
    require(len(crosswalk) == len({r["index"] for r in crosswalk}) == len({r["region"] for r in crosswalk}),
            "Crosswalk identity collision")
    scenes = {name: scene_index(bodies[ROOT + path], name, parser) for name, path in SCENES.items()}
    defs = bodies[ROOT + REGIONS].decode("latin-1")
    texts = [bodies[ROOT + path].decode("utf-16") for path in CAPTIONS]
    declarations = set(re.findall(rb"(?m)^faction[ \t]+([^\s,]+)", bodies[ROOT + FACTIONS]))
    rows = []
    for stable_id in IDS:
        item = one([r for r in crosswalk if r["index"] == stable_id], str(stable_id))
        require(item["active"] is True and item["wasteland"] is False
                and item["geographic_frontiers_certified"] is False, f"Coverage drift at {stable_id}")
        region, seat = item["region"], item["settlement"]
        creator = one(re.findall(rf"(?m)^{re.escape(region)}\r?\n[ \t]+legion:[^\r\n]+\r?\n"
                                 rf"[ \t]+{re.escape(seat)}\r?\n[ \t]+(\w+)\r?$", defs),
                      f"native definition and seat at {stable_id}")
        mirrors = [[one(re.findall(rf"(?m)^\{{{re.escape(key)}\}}([^\r\n]*)", text), key).strip()
                    for key in (region, seat)] for text in texts]
        require(mirrors[0] == mirrors[1] and all(mirrors[0]), f"Caption mismatch at {stable_id}")
        point = tuple(item["city_game_xy"])
        records = {name: site_record(scene, region, point, parser) for name, scene in scenes.items()}
        live, edit = (records[name] for name in SCENES)
        require(live is not None and live["owner"] == (item["owner"] or "slave")
                and live["owner"].encode() in declarations, f"Imperial/crosswalk mismatch at {stable_id}")
        require((edit["owner"] if edit else None) == (item["owner"] or None),
                f"Editing/crosswalk mismatch at {stable_id}")
        creator_keys = {creator, live["creator"]} | ({edit["creator"]} if edit else set())
        require(all(key.encode() in declarations for key in creator_keys),
                f"Undeclared creator at {stable_id}")
        require(len(live["residents"]) == 1 and (not edit or not edit["residents"]),
                f"Resident count differs at {stable_id}")
        rows.append({"id": stable_id, "region": region, "seat": seat, "native_ordinal": item["native_definition_ordinal"],
                     "caption_mirrors": mirrors[0], "point": list(point), "ports": item["ports_game_xy"],
                     "crosswalk_owner": item["owner"], "base_creator": creator, "scenes": records})
    units = {}
    types = sorted({unit[0] for row in rows for loc in row["scenes"].values() if loc
                    for actor in loc["residents"] for unit in actor["companies_type_exp_armour_weapon"]})
    for unit in types:
        raw = one(re.findall(rb"(?ms)^type[ \t]+" + re.escape(unit.encode())
                             + rb"\r?\n.*?(?=^type[ \t])", bodies[ROOT + EDU]), f"EDU {unit}")
        def field(key):
            return one(re.findall(rb"(?m)^" + key.encode() + rb"[ \t]+([^\r\n]+)", raw), key)
        cost = list(map(int, field("stat_cost").split(b",")))
        units[unit] = {"definition": pin(raw), "category": field("category").decode(),
                       "nominal_men": int(field("soldier").split(b",")[1]),
                       "purchase_value": cost[1], "nominal_upkeep": cost[2],
                       "owners": field("ownership").decode().replace(",", " ").split()}
    latakia = one([row for row in rows if row["id"] == 391], "Latakia")["scenes"]["imperial_campaign"]
    resident = latakia["residents"][0]
    require(resident["explicit_sub_faction"] == "ayyubids" and "antioch" not in units["ME Peasants"]["owners"],
            "Latakia retention prerequisites changed")
    scene = scenes["imperial_campaign"]
    same_name = [
        {"point": list(point), "section": owner_at(scene[2], match.start())}
        for point, matches in scene[4].items() for match in matches
        if re.match(rb"^character[ \t]+(?:sub_faction \w+, )?A_ishah_Yunus,", match[0])
    ]
    return {"source_rows": rows, "unit_definitions": units, "prior_distinct": len(reviewed),
            "latakia_same_name_witnesses": sorted(same_name, key=lambda row: row["point"])}


def check(data, docket):
    require(docket["baseline"] == BASE and docket["inputs"] == {p: pin(b) for p, b in data.items()},
            "Baseline/readset differs")
    require(docket["source"] == derive(data), "Source witness differs")
    require([item["id"] for item in docket["historical_rows"]] == list(IDS)
            and all(item["references"] and set(item["references"]) <= docket["references"].keys()
                    for item in docket["historical_rows"]), "Historical docket coverage differs")
    require(docket["design_opening"] == "1180-04-14 Julian"
            and docket["native_operations"] == [] and docket["native_tests"] == "NOT_RUN", "Scope differs")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--repo", type=Path, default=Path.cwd())
    args = cli.parse_args()
    try:
        docket = json.loads(Path(__file__).with_name("DOCKET.json").read_bytes())
        check(load(args.repo), docket)
    except (KeyError, OSError, subprocess.SubprocessError, ValueError) as exc:
        cli.exit(2, f"HOLD: {exc}\n")
    print("PASS: 14 joined IDs, both scenes, 80 disjoint prior IDs, four EDU definitions and Latakia witnesses")

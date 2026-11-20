"""Replay the Caucasus and upper Mesopotamia docket from pinned Alpha 1.15 Git blobs."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
from types import ModuleType


BASE = {"commit": "cd7596b9970b496ceeccb1f8bb3002aa677b1b45",
        "tree": "9473ba810fa02cdfc4cc487f23bca285cb4ec74d"}
IDS = (368, 372, 375, 376, 377, 378, 381, 406, 407, 415)
C15 = "reports/dlva-cycle15/campaigns-egypt-levant-opening-v1/"
F15 = "reports/dlva-cycle15/factions-anatolia-cilicia-v1/REVIEW.json"
EXPECTED_OWNERS = {368: "georgia", 372: "georgia", 375: "georgia",
                   406: "zengids_mosul", 415: "zengids_mosul"}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def pin(body):
    return {"bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}


def load(repo, expected=None):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args], stderr=subprocess.PIPE)

    commit = BASE["commit"]
    require(git("rev-parse", f"{commit}^{{tree}}").decode().strip() == BASE["tree"],
            "Wrong Alpha 1.15 tree")
    checker_path = C15 + "verify.py"
    body = git("cat-file", "blob", f"{commit}:{checker_path}")
    if expected is not None:
        require(pin(body) == expected[checker_path], "Reviewed structural checker changed")
    prior = ModuleType("cycle15_checker")
    exec(compile(body, checker_path, "exec"), vars(prior))
    paths = (*prior.PATHS, "CURRENT-BUILD.json", C15 + "DOCKET.json", F15)
    bodies = {path: git("cat-file", "blob", f"{commit}:{path}") for path in paths}
    bodies[checker_path] = body
    return prior, bodies


def reviewed_ids(prior, bodies):
    first, western, low, inland, iberian, maghreb = [json.loads(bodies[key]) for key in prior.PRIOR]
    partition = first["partition"]
    reviewed = set(partition["active_stable_ids"] + partition["reviewed_findings_ids"])
    reviewed.update(row["stable_id"] for row in western["selected_rows"])
    reviewed.update(row["id"] for row in low["rows"] + iberian["rows"])
    reviewed.update(row["source_row"]["stable_id"] for row in inland["rows"])
    reviewed.update(row["stable_id"] for row in maghreb["source"]["rows"])
    require(len(reviewed) == 80, "Prior Cycle 11–14 coverage changed")
    egypt_levant = {r["id"] for r in json.loads(bodies[C15 + "DOCKET.json"])["historical_rows"]}
    anatolia_cilicia = {r["id"] for r in json.loads(bodies[F15])["rows"]}
    require(len(egypt_levant) == 14 and len(anatolia_cilicia) == 13, "Cycle 15 partition changed")
    reviewed.update(egypt_levant | anatolia_cilicia)
    require(len(reviewed) == 107 and reviewed.isdisjoint(IDS), "Cohort overlap or missing prior IDs")
    return sorted(reviewed)


def derive(prior, bodies):
    manifest = json.loads(bodies[prior.MANIFEST])
    build = json.loads(bodies["CURRENT-BUILD.json"])
    route_rows = json.loads(bodies[prior.ROUTES])["targets"]
    require(manifest["active_native_authoring_root"] + "/" == prior.ROOT, "Authoring root mismatch")
    for path in (*prior.SCENES.values(), *prior.CAPTIONS, prior.REGIONS, prior.EDU, prior.FACTIONS):
        require(manifest["active_authoring_data"][path] == build["active_authoring_data"][path]
                == pin(bodies[prior.ROOT + path]),
                f"Selected file pin mismatch: {path}")
    for path in prior.SCENES.values():
        route = prior.one([r for r in route_rows if r["runtime_target_path"] == path], path)
        require(route["operation"] == "replace" and route["canonical_authoring_path"] == prior.ROOT + path
                and route["after"] == pin(bodies[prior.ROOT + path]), f"Selected scene route mismatch: {path}")
    cal = json.loads(bodies[prior.CALENDAR])
    require(cal["calendar"] == "historical_Julian_label_no_conversion"
            and cal["boundaries"]["0"] == "1180-04-14" and cal["boundaries"]["1"] == "1180-07-01"
            and cal["native_effects"]["event_delivery"] is False, "Design calendar drift")
    parser = ModuleType("validate_settlement_cores")
    exec(compile(bodies[prior.PARSER], prior.PARSER, "exec"), vars(parser))
    scenes = {key: prior.scene_index(bodies[prior.ROOT + path], key, parser)
              for key, path in prior.SCENES.items()}
    crosswalk = json.loads(bodies[prior.CROSSWALK])
    by_id = {r["index"]: r for r in crosswalk}
    require(len(crosswalk) == len(by_id) == len({r["region"] for r in crosswalk}),
            "Crosswalk identity collision")
    definitions = bodies[prior.ROOT + prior.REGIONS].decode("latin-1")
    captions = [bodies[prior.ROOT + path].decode("utf-16") for path in prior.CAPTIONS]
    declarations = set(re.findall(r"(?m)^faction[ \t]+([^\s,]+)",
                                  bodies[prior.ROOT + prior.FACTIONS].decode("latin-1")))

    rows = []
    for stable_id in IDS:
        row = by_id[stable_id]
        region, seat, owner, point = (row[k] for k in ("region", "settlement", "owner", "city_game_xy"))
        require(row["active"] is True and row["wasteland"] is False
                and row["geographic_frontiers_certified"] is False, f"Scope drift at {stable_id}")
        require(owner == EXPECTED_OWNERS.get(stable_id, ""), f"Crosswalk owner drift at {stable_id}")
        native = prior.one(re.findall(rf"(?m)^{re.escape(region)}\r?\n[ \t]+legion:[^\r\n]+\r?\n"
                                     rf"[ \t]+{re.escape(seat)}\r?\n[ \t]+(\w+)\r?$", definitions),
                           f"native definition and seat at {stable_id}")
        mirrors = [[prior.one(re.findall(rf"(?m)^\{{{re.escape(key)}\}}([^\r\n]*)", text), key).strip()
                    for key in (region, seat)] for text in captions]
        require(mirrors[0] == mirrors[1] and all(mirrors[0]), f"Caption drift at {stable_id}")
        records = {name: prior.site_record(scene, region, tuple(point), parser)
                   for name, scene in scenes.items()}
        live, edit = (records[name] for name in prior.SCENES)
        require(live and live["owner"] == (owner or "slave") and len(live["residents"]) == 1,
                f"Imperial owner or resident drift at {stable_id}")
        require((edit["owner"] if edit else None) == (owner or None) and (not edit or not edit["residents"]),
                f"Editing owner or resident drift at {stable_id}")
        require({native, live["creator"], live["owner"]}.issubset(declarations),
                f"Undeclared native identities at {stable_id}")
        for loc in (loc for loc in records.values() if loc):
            require((loc["kind"], loc["level"], loc["population"]) == ("city", "village", 400)
                    and loc["creator"] in declarations, f"Tier or creator drift at {stable_id}")
        rows.append({"id": stable_id, "region": region, "seat": seat, "caption_mirrors": mirrors[0],
                     "point": point, "ports": row["ports_game_xy"], "crosswalk_owner": owner,
                     "base_creator": native, "scenes": records})

    units = {}
    used = {unit[0] for row in rows for actor in row["scenes"]["imperial_campaign"]["residents"]
            for unit in actor["companies_type_exp_armour_weapon"]}
    for unit in sorted(used):
        raw = prior.one(re.findall(rb"(?ms)^type[ \t]+" + re.escape(unit.encode())
                                   + rb"\r?\n.*?(?=^type[ \t])", bodies[prior.ROOT + prior.EDU]), unit)

        def field(key):
            return prior.one(re.findall(rb"(?m)^" + key.encode() + rb"[ \t]+([^\r\n]+)", raw), key)

        cost = list(map(int, field("stat_cost").split(b",")))
        units[unit] = {"definition": pin(raw), "category": field("category").decode().strip(),
                       "attributes": field("attributes").decode().strip(),
                       "men": int(field("soldier").split(b",")[1]), "purchase_value": cost[1],
                       "upkeep": cost[2], "owners": field("ownership").decode().replace(",", " ").split()}
    used_companies = []
    for row in rows:
        live = row["scenes"]["imperial_campaign"]
        for actor in live["residents"]:
            for unit, *_ in actor["companies_type_exp_armour_weapon"]:
                record = units[unit]
                require({actor["owning_section"], actor["explicit_sub_faction"] or live["owner"]}
                        .issubset(record["owners"]), f"Source roster mismatch at {row['id']}")
                used_companies.append(record)
    stock = {field: sum(company[field] for company in used_companies)
             for field in ("men", "purchase_value", "upkeep")}
    stock["ordinary_foot_companies"] = sum(company["category"] == "infantry" for company in used_companies)
    stock["general_unit_companies"] = sum("general_unit" in company["attributes"]
                                         for company in used_companies)
    carrier_tokens = sorted(token for token in declarations
                            if re.search("shirvan|ildeg|elden|begteg|erbil|derbent", token))
    return {"prior_ids": reviewed_ids(prior, bodies), "rows": rows, "unit_definitions": units,
            "stock_totals": stock, "literal_regional_carrier_key_matches": carrier_tokens}


def check(repo, docket):
    prior, bodies = load(repo, docket["inputs"])
    require(docket["baseline"] == BASE and docket["inputs"] == {p: pin(b) for p, b in bodies.items()},
            "Baseline or readset differs")
    require(docket["source"] == derive(prior, bodies), "Source witness changed")
    history = docket["historical_rows"]
    require([row["id"] for row in history] == list(IDS)
            and all(row["refs"] and set(row["refs"]) <= docket["references"].keys() for row in history),
            "Historical evidence coverage differs")
    require(docket["records_processed"] == {"this_docket": len(IDS), "prior_unique": 107}
            and docket["design_opening"] == "1180-04-14 Julian"
            and docket["opening_native"] == {"date": "1180 summer", "timescale": "0.50"}
            and docket["native_operations"] == [] and docket["native_tests"] == "NOT_RUN",
            "Evidence-only scope changed")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--repo", type=Path, default=Path.cwd())
    args = cli.parse_args()
    try:
        evidence = json.loads(Path(__file__).with_name("DOCKET.json").read_bytes())
        check(args.repo, evidence)
    except (KeyError, OSError, subprocess.SubprocessError, ValueError) as exc:
        cli.exit(2, f"HOLD: {exc}\n")
    print("PASS: 10 stable seats disjoint from 107 prior IDs, both scenes, resident and EDU joins")

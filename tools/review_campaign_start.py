#!/usr/bin/env python3
"""Build dated, non-installing campaign plans and explicit region-merge reviews."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import tempfile

NATIVE = "data/world/maps/campaign/Ascendance_Editing/descr_strat.txt"
OVERLAY = "runtime-overlay/files/data/world/maps/campaign/imperial_campaign/descr_strat.txt"
SELECTED_IMPERIAL = "authoring/current-source36/data/world/maps/campaign/imperial_campaign/descr_strat.txt"
SELECTED_CROSSWALK = "RUNTIME-REGION-CROSSWALK.json"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate JSON key: " + key)
            result[key] = value
        return result

    def constant(value):
        raise ValueError("nonfinite JSON value: " + value)

    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=pairs,
                      parse_constant=constant)


def unique(rows, key):
    if type(rows) is not list:
        raise ValueError("expected record list")
    result = {}
    for row in rows:
        if type(row) is not dict or type(row.get(key)) is not str or not row[key]:
            raise ValueError("missing record identity: " + key)
        if row[key] in result:
            raise ValueError("duplicate " + key + ": " + row[key])
        result[row[key]] = row
    return result


def date_label(value):
    if type(value) is not str or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("invalid Julian date label")
    year, month, day = map(int, value.split("-"))
    days = [31, 29 if year % 4 == 0 else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    if year < 1 or not 1 <= month <= 12 or not 1 <= day <= days[month - 1]:
        raise ValueError("invalid Julian date label")
    return value


def active_code(line):
    quote = None
    for n, char in enumerate(line):
        if char in ('"', "'"):
            quote = None if quote == char else char if quote is None else quote
        if char == ";" and quote is None:
            return line[:n].strip()
    return line.strip()


def attachment_fields(line):
    fields = [part.strip() for part in line.split(None, 1)[1].split(",")]
    if re.fullmatch(r"sub_faction\s+[a-z0-9_]+", fields[0]):
        fields = fields[1:]
    name = fields[0] if fields else None
    role = fields[1] if len(fields) >= 2 else None
    axes = [field for field in fields[2:] if re.match(r"^[xy](?:\s|$)", field)]
    if (len(axes) != 2 or not all(re.fullmatch(r"[xy]\s+[0-9]+", axis) for axis in axes)
            or {axis[0] for axis in axes} != {"x", "y"}):
        return name, role, None
    xy = {axis[0]: int(axis.split()[1]) for axis in axes}
    return name, role, [xy["x"], xy["y"]]


def native_inventory(path, *, include_attachment_fields=False):
    """Lexical inventory. A faction_creator is provenance, not the owning section."""
    result = {"factions": {}, "owners": {}, "calendar": {}, "settlements": 0,
              "characters": 0, "armies": 0, "unit_records": 0, "diplomacy_records": 0}
    faction = None
    settlement = None
    depth = 0
    opened = False
    for number, raw in enumerate(Path(path).read_text(encoding="utf-8-sig").splitlines(), 1):
        line = active_code(raw)
        if not line:
            continue
        if settlement is not None:
            depth += line.count("{") - line.count("}")
            opened |= "{" in line
            words = line.split()
            if words[0] in {"region", "population", "level", "faction_creator"}:
                if len(words) != 2 or words[0] in settlement:
                    raise ValueError("invalid or duplicate settlement field")
                settlement[words[0]] = words[1]
            if depth < 0:
                raise ValueError("unbalanced settlement")
            if opened and depth == 0:
                region = settlement.get("region")
                if not region or region in result["owners"]:
                    raise ValueError("missing or duplicate settlement region")
                result["owners"][region] = faction
                result["factions"][faction]["holdings"].append(dict(settlement))
                result["settlements"] += 1
                settlement = None
            continue
        match = re.fullmatch(r"faction\s+([A-Za-z0-9_]+),.*", line)
        if include_attachment_fields and not match and re.match(r"faction(?:\s|$)", line):
            raise ValueError(f"invalid native faction header at line {number}")
        if match:
            faction = match[1]
            if faction in result["factions"]:
                raise ValueError("duplicate native faction")
            result["factions"][faction] = {"holdings": [], "characters": 0, "armies": 0,
                                           "unit_records": 0, "leaders": 0, "character_records": []}
        elif line == "settlement" or line == "settlement castle":
            if faction is None:
                raise ValueError("settlement without faction")
            settlement, depth, opened = {}, 0, False
        else:
            words = line.split()
            command = words[0]
            if command in {"start_date", "end_date", "timescale"} or (include_attachment_fields and command == "campaign"):
                if command in result["calendar"]:
                    raise ValueError("duplicate calendar directive")
                result["calendar"][command] = " ".join(words[1:])
            elif command in {"character", "army", "unit"}:
                if faction is None:
                    raise ValueError("character/army/unit without faction")
                field = {"character": "characters", "army": "armies", "unit": "unit_records"}[command]
                result[field] += 1
                result["factions"][faction][field] += 1
                if command == "character":
                    header = line.partition(",")[0].split(None, 1)
                    if include_attachment_fields and len(header) != 2:
                        raise ValueError(f"invalid native character header at line {number}")
                    age = re.search(r"\bage\s+(\d+)\b", line)
                    character = {
                        "name": header[1],
                        "age": int(age[1]) if age else None,
                        "historical_identity_verified": False}
                    if include_attachment_fields:
                        name, role, xy = attachment_fields(line)
                        character.update(name=name, role=role, xy=xy, line=number)
                    result["factions"][faction]["character_records"].append(character)
                if command == "character" and re.search(r"(?:,\s*|\s)leader(?:,|\s|$)", line):
                    result["factions"][faction]["leaders"] += 1
            elif command in {"faction_relationships", "diplomacy"}:
                result["diplomacy_records"] += 1
    if settlement is not None:
        raise ValueError("unterminated settlement")
    return result


def crosswalk(path):
    rows = read(path)
    result = unique(rows, "region")
    indexes = set()
    for row in rows:
        if type(row.get("index")) is not int or row["index"] in indexes:
            raise ValueError("duplicate or invalid crosswalk index")
        indexes.add(row["index"])
        if type(row.get("active")) is not bool or type(row.get("wasteland")) is not bool:
            raise ValueError("invalid crosswalk flags")
    return {key: row for key, row in result.items() if row["active"] and not row["wasteland"]}


def check_start_attachments(scene, map_crosswalk):
    """Join only unique active city markers to scene ownership and start character records."""
    inventory = native_inventory(scene, include_attachment_fields=True)
    if (inventory["calendar"].get("campaign"), inventory["calendar"].get("start_date")) != ("imperial_campaign", "1180 summer"):
        raise ValueError("expected Imperial Summer 1180 scene")
    if not inventory["owners"] or not inventory["characters"]:
        raise ValueError("expected settlement and starting character records")
    markers = defaultdict(list)
    for region, row in crosswalk(map_crosswalk).items():
        xy = row.get("city_game_xy")
        if type(xy) is list and len(xy) == 2 and all(type(axis) is int and axis >= 0 for axis in xy):
            markers[tuple(xy)].append(region)
    owners = inventory["owners"]
    uniquely_marked = {group[0] for group in markers.values() if len(group) == 1}
    report = {"inputs": {"scene_sha256": sha(scene), "crosswalk_sha256": sha(map_crosswalk)},
              "characters": inventory["characters"], "same_owner": 0, "spy_exempt": 0,
              "off_city_markers": 0, "conflicts": [], "unresolved_characters": [],
              "settlements_without_exact_marker": sorted(owners.keys() - uniquely_marked)}
    for faction, block in inventory["factions"].items():
        for character in block["character_records"]:
            name, role, xy = (character[k] for k in ("name", "role", "xy"))
            record = {"faction": faction, "name": name, "role": role, "xy": xy, "line": character["line"]}
            sites = markers.get(tuple(xy), ()) if xy is not None else ()
            reason = None
            if xy is None:
                reason = "missing_or_ambiguous_character_coordinates"
            elif not sites:
                report["off_city_markers"] += 1
            elif len(sites) != 1:
                reason = "ambiguous_city_marker"
            elif sites[0] not in owners:
                reason = "city_marker_without_scene_settlement"
            elif role == "spy":
                report["spy_exempt"] += 1
            elif role not in {"general", "named character"} or not name:
                reason = "unverified_character_role_or_identity"
            elif owners[sites[0]] != faction:
                report["conflicts"].append(dict(record, region=sites[0], settlement_owner=owners[sites[0]]))
            else:
                report["same_owner"] += 1
            if reason:
                report["unresolved_characters"].append(dict(record, reason=reason, marker_regions=list(sites)))
    return report


def attachment_review(root, candidate_scene=None, candidate_crosswalk=None):
    baseline = check_start_attachments(root / SELECTED_IMPERIAL, root / SELECTED_CROSSWALK)
    report = {"scope": "static_opening_attachment_review", "canonical": baseline, "native_tested": False}
    checked = baseline
    if candidate_scene is not None:
        checked = check_start_attachments(candidate_scene, candidate_crosswalk)
        report["candidate"] = checked

        def identity(row):
            return (row["region"], row["settlement_owner"], row["faction"], row["name"], row["role"], tuple(row["xy"]))

        prior = Counter(identity(row) for row in baseline["conflicts"])
        new = []
        for row in checked["conflicts"]:
            key = identity(row)
            if prior[key]:
                prior[key] -= 1
            else:
                new.append(row)
        report["new_conflicts"] = new
    report["result"] = ("ATTACHMENT_CONFLICT" if checked["conflicts"] else
                        "ATTACHMENT_REVIEW_INCOMPLETE" if checked["unresolved_characters"]
                        or checked["settlements_without_exact_marker"] else "NO_ATTACHMENT_CONFLICT_FOUND")
    return report


def migration_groups(source, target, source_hash, target_hash, migration):
    if migration is None:
        if source_hash != target_hash:
            raise ValueError("changed target crosswalk requires an explicit migration")
        return [{"target_region": key, "members": [key]} for key in sorted(source)]
    if (type(migration) is not dict or type(migration.get("schema_version")) is not int
            or migration["schema_version"] != 1):
        raise ValueError("invalid migration schema")
    if (migration.get("source_crosswalk_sha256"), migration.get("target_crosswalk_sha256")) != (source_hash, target_hash):
        raise ValueError("stale migration fingerprints")
    groups = migration.get("groups")
    targets = unique(groups, "target_region")
    if set(targets) != set(target):
        raise ValueError("migration must cover every active target exactly once")
    members = []
    for group in groups:
        if (type(group.get("members")) is not list or not group["members"]
                or any(type(x) is not str for x in group["members"])):
            raise ValueError("invalid migration members")
        members.extend(group["members"])
    if len(members) != len(set(members)) or set(members) != set(source):
        raise ValueError("migration must partition every active source exactly once")
    return sorted(groups, key=lambda row: row["target_region"])


def merge_candidates(groups, holdings):
    results = []
    for group in groups:
        members = group["members"]
        evidence = [holdings[x] for x in members if x in holdings]
        entities = sorted({row["entity_id"] for row in evidence})
        owner = None
        if len(entities) > 1:
            status = "conflicting_owner_candidates"
        elif len(evidence) < len(members):
            status = "incomplete_member_evidence" if evidence else "unresearched"
        else:
            owner = entities[0]
            status = "unanimous_candidate_pending_geography_review"
        results.append({"target_region": group["target_region"], "source_regions": members,
                        "evidenced_members": len(evidence), "entity_candidates": entities,
                        "candidate_owner_entity_id": owner, "status": status,
                        "native_assignment": False})
    return results


def validate_plan(plan, source, registry, selected, source_hash, review_date):
    if (type(plan.get("schema_version")) is not int or plan["schema_version"] != 1
            or plan.get("native_ready") is not False
            or "official_start_date" not in plan or plan["official_start_date"] is not None
            or plan.get("status") != "dated_research_candidate"):
        raise ValueError("plan cannot claim native or official-date readiness")
    if plan.get("bookmark_id") not in selected:
        raise ValueError("plan bookmark is not selected")
    year = selected[plan["bookmark_id"]]["year"]
    if int(date_label(review_date)[:4]) != year:
        raise ValueError("review date is outside selected year")
    if plan.get("source_crosswalk_sha256") != source_hash:
        raise ValueError("stale plan source crosswalk")
    for key in ["diplomacy", "armies", "institutions", "religion", "native_actor_allocation"]:
        if plan.get(key, "missing") is not None:
            raise ValueError("unresearched plan field must remain null: " + key)
    sources = unique(plan.get("sources"), "id")
    for row in sources.values():
        if (type(row.get("url")) is not str or not row["url"].startswith("https://")
                or not all(type(row.get(k)) is str and row[k].strip() for k in ["access", "locator", "limits"])):
            raise ValueError("incomplete source provenance")
    holdings = unique(plan.get("holdings"), "source_region")
    valid = {}
    for region, row in holdings.items():
        if region not in source:
            raise ValueError("holding references missing/inactive source region")
        if (row.get("source_index"), row.get("source_settlement")) != (source[region]["index"], source[region]["settlement"]):
            raise ValueError("source place identity changed: " + region)
        if row.get("entity_id") not in registry:
            raise ValueError("unknown historical entity")
        if registry[row["entity_id"]].get("record_scope") != "political_entity":
            raise ValueError("a framework or aggregate cannot silently become an independent owner")
        if (row.get("evidence_scope") != "principal_place_crown_jurisdiction"
                or row.get("geographic_frontiers_certified") is not False
                or row.get("native_assignment") is not False
                or row.get("confidence") not in {"high", "moderate", "low"}
                or not row.get("inference") or not row.get("limits")):
            raise ValueError("missing evidence scope, inference, limits or confidence")
        ids = row.get("source_ids")
        if type(ids) is not list or not ids or len(ids) != len(set(ids)) or set(ids) - sources.keys():
            raise ValueError("holding source join")
        span = row.get("review_window")
        if type(span) is not dict or span.get("basis") != "analyst_review_window_not_sourced_tenure":
            raise ValueError("review window must not masquerade as sourced tenure")
        lo, hi = date_label(span.get("earliest")), date_label(span.get("latest"))
        if lo > hi or lo[:4] != str(year) or hi[:4] != str(year):
            raise ValueError("invalid holding review window")
        if lo <= review_date <= hi:
            valid[region] = row
    return valid


def actor_year_rows(registry, bookmarks):
    """Bounds only triage research. No approximate interval certifies a faction."""
    rows = []
    for bookmark in bookmarks:
        year = bookmark["year"]
        for entity in sorted(registry.values(), key=lambda row: row["id"]):
            start, end = entity.get("start_year"), entity.get("end_year")
            outside = (start is not None and year < start) or (end is not None and year > end)
            boundary = year in {start, end}
            screen = "outside_approximate_bounds" if outside else "boundary_year_requires_review" if boundary else "within_or_unknown_approximate_bounds"
            rows.append({"bookmark_id": bookmark["id"], "year": year, "exact_start_date": bookmark["exact_start_date"],
                         "entity_id": entity["id"], "canonical_name": entity["canonical_name"],
                         "record_scope": entity.get("record_scope"), "research_screen": screen,
                         "exact_date_validity": "unverified", "selected_native_actor": None,
                         "editor_actor_links": "|".join(entity.get("editor_integration", {}).get("editor_faction_ids", [])),
                         "identity_relation": entity.get("editor_integration", {}).get("identity_relation"),
                         "automatic_assignment": False})
    return rows


def load_builder(root):
    spec = importlib.util.spec_from_file_location("dlva_inert_campaign_builder", root / "tools/build_campaign_candidates.py")
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    return builder


def review(root, plan_path, review_date=None, target_path=None, migration_path=None):
    root, plan_path = Path(root).resolve(), Path(plan_path).resolve()
    plan = read(plan_path)
    review_date = date_label(review_date or plan["proposed_review_date"])
    builder = load_builder(root)
    scenarios, events, calendar = builder.load_validate(root)
    bookmarks = read(root / "config/campaign-bookmarks.json")["selected_bookmarks"]
    selected = unique(bookmarks, "id")
    references=builder.reference_scenarios(root)
    is_reference=plan["bookmark_id"] in references
    selected.update(references)
    registry = unique(read(root / "historical-registry/faction-registry.json")["records"], "id")
    source_path = root / "CURRENT-REGION-CROSSWALK.json"
    target_path = Path(target_path).resolve() if target_path else source_path
    source_hash, target_hash = sha(source_path), sha(target_path)
    source, target = crosswalk(source_path), crosswalk(target_path)
    holdings = validate_plan(plan, source, registry, selected, source_hash, review_date)
    groups = migration_groups(source, target, source_hash, target_hash,
                              read(migration_path) if migration_path else None)
    merged = merge_candidates(groups, holdings)
    editor, overlay = native_inventory(root / NATIVE), native_inventory(root / OVERLAY)
    for label, inv in [("editor", editor), ("overlay", overlay)]:
        if set(inv["owners"]) - set(source):
            raise ValueError(label + " references inactive/missing source regions")
    ruler = plan.get("ruler")
    if type(ruler) is not dict:
        raise ValueError("missing ruler evidence")
    packet_path = root / "campaigns/research" / ruler.get("packet_file", "")
    if packet_path.resolve().parent != (root / "campaigns/research").resolve():
        raise ValueError("ruler packet path escapes research")
    packet = read(packet_path)
    claims = unique(packet["claims"], "id")
    claim = claims.get(ruler.get("claim_id"))
    if (not claim or claim["person_id"] != ruler.get("person_id") or claim["entity_id"] != ruler.get("entity_id")
            or claim["role"] != "crowned_king" or claim["date_mode"] != "continuous_role"
            or plan["bookmark_id"] not in packet["bookmark_ids"]):
        raise ValueError("ruler must join the existing crowned-role research exactly")
    ruler_status = builder.research_status(claim, review_date)
    ruler_review = {"person_id": claim["person_id"], "entity_id": claim["entity_id"],
                    "claim_id": claim["id"], "date_review": ruler_status,
                    "candidate": ruler_status == "supported_role_interval", "native_assignment": False,
                    "character_age": None, "spawn_coordinates": None}
    territory = []
    by_target = {row["target_region"]: row for row in merged}
    for bookmark in bookmarks:
        for region, row in sorted(target.items()):
            proposal = by_target[region] if bookmark["id"] == plan["bookmark_id"] else None
            territory.append({"bookmark_id": bookmark["id"], "year": bookmark["year"], "target_region": region,
                              "target_settlement": row["settlement"],
                              "review_date": review_date if proposal else None,
                              "official_start_date": bookmark["exact_start_date"],
                              "candidate_owner_entity_id": proposal["candidate_owner_entity_id"] if proposal else None,
                              "status": proposal["status"] if proposal else "unresearched",
                              "native_assignment": False})
    scenarios_review = []
    for scenario in scenarios:
        when = review_date if scenario["id"] == plan["bookmark_id"] else None
        scenarios_review.append({"id": scenario["id"], "year": scenario["year"],
                                 "official_start_date": scenario["exact_start_date"], "analyst_review_date": when,
                                 "engine_season": scenario["engine_start_season"],
                                 "starting_state_null_fields": sum(x is None for x in scenario["starting_state"].values()),
                                 "events": [{"id": eid, "temporal_class": builder.temporal_class(events[eid], when),
                                             "executable": False} for eid in scenario["event_ids"]], "native_ready": False})
    fixed = ["tools/build_campaign_candidates.py", "config/campaign-bookmarks.json",
             "historical-registry/faction-registry.json", "CURRENT-REGION-CROSSWALK.json", NATIVE, OVERLAY,
             "runtime-overlay/files/data/world/maps/campaign/imperial_campaign/descr_events.txt"]
    if "calendar_contract" in calendar:
        fixed += ["config/campaign-calendar.json", "tools/campaign_calendar.py"]
    inputs = fixed + [p.relative_to(root).as_posix() for folder in ["campaigns/scenarios", "campaigns/events", "campaigns/research"]
                      for p in sorted((root / folder).glob("*.json"))]
    report = {"schema_version": 1, "status": "superseded_bookmark_review_only" if is_reference else "offline_starting_state_review_only",
              "candidate_scope": "superseded_bookmark_only" if is_reference else "selected_bookmark",
              "source_baseline": plan["source_baseline"], "source_identity_note": "supplied plan identity; input hashes are fresh, no remote-HEAD attestation",
              "plan_id": plan["id"], "plan_sha256": sha(plan_path), "tool_sha256": sha(Path(__file__)),
              "input_sha256": {p: sha(root / p) for p in sorted(inputs)},
              "target_crosswalk_sha256": target_hash,
              "migration_sha256": sha(migration_path) if migration_path else None,
              "official_start_date": None, "analyst_review_date": review_date, "calendar_audit": calendar,
              "native_files_generated": 0, "runtime_tested": False, "native_ready": False,
              "ruler_review": ruler_review, "source_holdings_in_review_window": list(holdings.values()),
              "region_merge_review": merged, "scenarios": scenarios_review,
              "coordination_holds": plan.get("coordination_holds", []),
              "unresearched_state": {k: plan[k] for k in ["diplomacy", "armies", "institutions", "religion", "native_actor_allocation"]},
              "coverage": {"source_regions": len(source), "target_regions": len(target), "selected_scenarios": len(scenarios),
                           "official_starting_fields_null": sum(x["starting_state_null_fields"] for x in scenarios_review),
                           "evidenced_place_candidates_at_review_date": len(holdings),
                           "unanimous_target_candidates": sum(x["candidate_owner_entity_id"] is not None for x in merged),
                           "native_owner_assignments": 0},
              "fixtures": {}}
    for label, inv in [("editor", editor), ("runtime_overlay", overlay)]:
        report["fixtures"][label] = {key: inv[key] for key in ["calendar", "settlements", "characters", "armies", "unit_records", "diplomacy_records"]}
        report["fixtures"][label].update(faction_count=len(inv["factions"]),
            faction_starting_summary=[{"actor_id": key, "settlements": len(row["holdings"]),
                                      "characters": row["character_records"], "armies": row["armies"],
                                      "unit_records": row["unit_records"], "leaders": row["leaders"]}
                                     for key, row in inv["factions"].items()],
            factions_without_holdings=[key for key, row in inv["factions"].items() if not row["holdings"]],
            populated_factions_without_characters=[key for key, row in inv["factions"].items() if row["holdings"] and not row["characters"]],
            crosswalk_owner_disagreements=[{"region": key, "crosswalk_owner": source[key].get("owner"), "section_owner": owner}
                                           for key, owner in inv["owners"].items() if source[key].get("owner") != owner],
            editor_unassigned_places_filled_by_rebels=sum(source[key].get("owner") in (None, "") and owner == "slave"
                                                        for key, owner in inv["owners"].items()),
            faction_creator_differs_from_owner=[{"region": place["region"], "owner": key, "creator": place.get("faction_creator")}
                                                for key, row in inv["factions"].items() for place in row["holdings"]
                                                if place.get("faction_creator") != key])
    return report, actor_year_rows(registry, bookmarks), territory


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def build(root, plan_path, output, review_date=None, target_path=None, migration_path=None):
    output = Path(output).resolve()
    for protected in [Path(root).resolve(), Path(plan_path).resolve().parent, Path(__file__).resolve().parents[1]]:
        if output == protected or protected in output.parents or output in protected.parents:
            raise ValueError("protected output path")
    if output.exists():
        raise ValueError("output must not exist")
    report, actors, territory = review(root, plan_path, review_date, target_path, migration_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "review"
        stage.mkdir()
        (stage / "START-PLAN-REVIEW.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        write_csv(stage / "entity-year-crosswalk.csv", actors)
        write_csv(stage / "territory-year-crosswalk.csv", territory)
        manifest = {"schema_version": 1, "native_files_generated": 0, "runtime_tested": False,
                    "entity_year_rows": len(actors), "territory_year_rows": len(territory),
                    "outputs": {p.name: sha(p) for p in sorted(stage.iterdir())}}
        (stage / "REVIEW-MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
        stage.rename(output)
    return report["coverage"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--plan", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--review-date")
    parser.add_argument("--target-crosswalk", type=Path)
    parser.add_argument("--migration", type=Path)
    parser.add_argument("--check-attachments", action="store_true")
    parser.add_argument("--candidate-scene", type=Path)
    parser.add_argument("--candidate-crosswalk", type=Path)
    args = parser.parse_args()
    if args.check_attachments:
        if any((args.plan, args.output, args.review_date, args.target_crosswalk, args.migration)):
            parser.error("attachment review is separate from dated plan generation")
        if bool(args.candidate_scene) != bool(args.candidate_crosswalk):
            parser.error("candidate scene and its exact map crosswalk are required together")
        try:
            report = attachment_review(args.root, args.candidate_scene, args.candidate_crosswalk)
        except (OSError, ValueError, TypeError, KeyError) as error:
            parser.exit(2, f"Attachment inputs could not be checked: {error}\n")
        print(json.dumps(report, sort_keys=True))
        return {"NO_ATTACHMENT_CONFLICT_FOUND": 0, "ATTACHMENT_CONFLICT": 1,
                "ATTACHMENT_REVIEW_INCOMPLETE": 2}[report["result"]]
    if not args.plan or not args.output or args.candidate_scene or args.candidate_crosswalk:
        parser.error("dated plan generation requires --plan and --output")
    print(json.dumps(build(args.root, args.plan, args.output, args.review_date, args.target_crosswalk, args.migration), sort_keys=True))


if __name__ == "__main__":
    raise SystemExit(main())

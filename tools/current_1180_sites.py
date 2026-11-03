"""Inert Pecs239 source component; no runtime or native entry point.

Frozen geography producers still prove their unchanged-marker envelopes first.
This adapter then proves one explicit marker exception against a pinned complete
pre-site pair. The exact finite emitted-profile reference readset is qualified for inert source
construction only. Portable/native activation remains held in the full builder.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import re
import struct

CONTRACT_PATH = "profiles/1180-observed/components/pecs-east-v2.json"
CONTRACT_SHA256 = "17608526180b027050a37203691855125ecc796887dbb5da1597953c02daecb2"
SUPPORTED = ("pecs-east",)
HOLD = "HELD_PORTABLE_NATIVE_ACTIVATION: Pecs output requires inert observed controls; no portable/native activation"
REFERENCE_PATH = "profiles/1180-observed/components/pecs-reference-scope-v1.json"
REFERENCE_SHA256 = "9d6904973e4bc31a8db25301f139079b2547d22ca67ae1ee5dc49880611732a2"
BASE = "data/world/maps/base/"
CW = "RUNTIME-REGION-CROSSWALK.json"
MAP, HGT, HEIGHT, ROUGH, GROUND, CLIMATE, FEATURE, REGIONS = (
    BASE + name for name in ("map_regions.tga", "map_heights.hgt", "map_heights.tga", "map_roughness.tga",
                             "map_ground_types.tga", "map_climates.tga", "map_features.tga", "descr_regions.txt"))
TERRAIN = BASE + "descr_terrain.txt"
EVENTS = "data/world/maps/campaign/imperial_campaign/descr_events.txt"
CFG, LAUNCHER = "dlva.cfg", "Launch-DLVA.cmd"
IMPERIAL = "data/world/maps/campaign/imperial_campaign/descr_strat.txt"
EDITING = "data/world/maps/campaign/Ascendance_Editing/descr_strat.txt"
PHYSICAL = (HGT, HEIGHT, ROUGH, GROUND, CLIMATE)
INPUTS = frozenset((MAP, CW, *PHYSICAL, FEATURE, REGIONS, IMPERIAL, EDITING, TERRAIN, EVENTS, CFG, LAUNCHER))
NAMED_READSET = frozenset((CW, REGIONS, TERRAIN, IMPERIAL, EDITING, EVENTS, CFG, LAUNCHER, "saved:" + EDITING))
OUTPUTS = frozenset((MAP, CW))
LABELS = ("ometepe-rincon", "host5", "etna", "eryri")
OLD, NEW = (2615, 1033), (2616, 1033)
TRICCIANA = (2613, 1033)
MARKER_COUNTS = (1677, 570)
MAP_EDITS = ({"offset": 10544463, "before": "000000", "after": "6b284d"},
             {"offset": 10544466, "before": "6b284d", "after": "000000"})
W, H, HW, HH, RW, RH = 3400, 1540, 6801, 3081, 6800, 3080
LEVEL = 186.4955291748047


def need(value, message):
    if not value:
        raise ValueError(message)


def metadata(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def _unique(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, "Duplicate site metadata key: " + key)
        result[key] = value
    return result


def decode(raw):
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=_unique,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError("Nonfinite site metadata")))


def selections(names):
    need(type(names) in (list, tuple) and all(type(n) is str and n in SUPPORTED for n in names), "Unsupported site repair")
    need(len(set(names)) == len(names), "Duplicate --site-repair selection")
    return list(names)


def validate_references(contract, references):
    need(references.get("schema") == "dlva-private-finite-pecs-reference-assessment/1"
         and references.get("observed_profile") == contract["baseline"], "Wrong named reference profile/schema")
    readset = references.get("named_payload_reads")
    need(type(readset) is dict and set(readset) == NAMED_READSET, "Incomplete/extra named Pecs readset")
    for name, record in readset.items():
        need(type(record) is dict and set(record) == {"actual", "source"}, "Malformed named Pecs readset entry")
        binding = contract["saved_editing_binding"] if name.startswith("saved:") else contract["input_bindings"][name]
        need(binding.get("operation") == "copy" and "recipe" not in binding
             and record["actual"] == {k: binding[k] for k in ("bytes", "sha256")}
             and record["source"] == binding["source"], "Named Pecs readset binding differs: " + name)
        actual = record["actual"]
        need(type(actual["bytes"]) is int and actual["bytes"] > 0 and type(actual["sha256"]) is str
             and re.fullmatch("[a-f0-9]{64}", actual["sha256"]) is not None, "Malformed named reference identity")
    queries = references.get("membership_queries")
    need(type(queries) is dict and queries and all(type(name) is str and type(q) is dict
         and set(q) == {"declared", "entry"} and type(q["declared"]) is bool
         and ((type(q["entry"]) is dict) if q["declared"] else q["entry"] is None)
         for name, q in queries.items()), "Malformed named reference membership queries")


def load(root, names, adapter):
    selected = selections(names)
    need(selected, "Empty site repair selection")
    _, raw = adapter._bound_bytes(Path(root).resolve(strict=True), CONTRACT_PATH, CONTRACT_SHA256)
    contract = decode(raw)
    need(contract["schema"] == "dlva-inert-pecs-site-repair/2" and contract["activation"] == "INERT_OBSERVED_CONTROLS_ONLY",
         "Wrong site contract/activation status")
    need(contract["site"] == {"index": 239, "region": "Pecs_Province", "settlement": "Pecs", "rgb": [77, 40, 107],
                              "old_game_xy": list(OLD), "new_game_xy": list(NEW)}
         and contract["map_edits"] == list(MAP_EDITS), "Site contract permits a different marker move")
    need(set(contract["input_bindings"]) == INPUTS and set(contract["outputs"]) == OUTPUTS,
         "Incomplete site input/output contract")
    rows = {}
    for row in contract["compositions"]:
        key = tuple(row["selected"])
        need(key == tuple(n for n in LABELS if n in key) and len(set(key)) == len(key) and key not in rows,
             "Duplicate/invalid site composition")
        need(set(row["before"]) == OUTPUTS and set(row["after"]) == OUTPUTS, "Incomplete site map/CW pair")
        rows[key] = row
    need(len(rows) == 16, "Incomplete site composition set")
    need(contract["named_reference"] == {"path": REFERENCE_PATH, "sha256": REFERENCE_SHA256}, "Wrong site reference binding")
    _, ref_raw = adapter._bound_bytes(Path(root).resolve(strict=True), REFERENCE_PATH, REFERENCE_SHA256)
    references = decode(ref_raw)
    validate_references(contract, references)
    return {"selected": selected, "contract": contract, "compositions": rows, "references": references}


def validate_bindings(plan, context, saved_names=()):
    files, contract = plan["files"], context["contract"]
    for key, value in contract["baseline"].items():
        need(plan.get(key) == value, "Site requires immutable observed47 " + key)
    folded = [name.replace("\\", "/").casefold() for name in files]
    need(len(set(folded)) == len(folded), "Site target case collision")
    need(not any(name.split("/")[-1] == "map.rwm" for name in folded), "Site geography cannot retain map.rwm; fresh cache required")
    protected = {name.casefold() for name in INPUTS - {EDITING}}
    need(not protected & {name.replace("\\", "/").casefold() for name in saved_names}, "Saved edit overlaps protected site input")
    for name, binding in contract["input_bindings"].items():
        entry = files.get(name)
        need(entry is not None and all(entry.get(key) == binding.get(key) for key in ("bytes", "sha256", "source", "operation", "recipe")),
             "Site original source/recipe binding differs: " + name)
    # The qualified nine-source readset includes saved Editing even when that layer is off.
    entry = plan.get("saved_user_edits", {}).get("files", {}).get(EDITING)
    binding = contract["saved_editing_binding"]
    need(entry is not None and all(entry.get(k) == binding.get(k) for k in ("bytes", "sha256", "source", "operation", "recipe")),
         "Saved Editing site binding differs")
    references = context["references"]
    validate_references(contract, references)
    need(plan.get("engine") == references["external_engine_declared_by_plan"], "Pecs reference engine declaration differs")
    for name, query in references["membership_queries"].items():
        need((name in files) is query["declared"] and files.get(name) == query["entry"],
             "Pecs named reference target membership differs: " + name)


def apply(raw, edits):
    end, result = 0, bytearray(raw)
    for edit in sorted(edits, key=lambda item: item["offset"]):
        offset = edit["offset"]
        before, after = bytes.fromhex(edit["before"]), bytes.fromhex(edit["after"])
        need(type(offset) is int and offset >= end and before and len(before) == len(after)
             and offset + len(before) <= len(raw), "Overlapping/out-of-bounds site spans")
        need(raw[offset:offset + len(before)] == before, "Stale site preimage")
        result[offset:offset + len(before)] = after
        end = offset + len(before)
    inverse = bytearray(result)
    for edit in edits:
        before = bytes.fromhex(edit["before"])
        inverse[edit["offset"]:edit["offset"] + len(before)] = before
    need(bytes(inverse) == raw, "Site exact inverse differs")
    return bytes(result)


def _rows(raw):
    rows = decode(raw)
    need(type(rows) is list, "Site crosswalk must be a list")
    ids = [row.get("index") for row in rows]
    need(all(type(n) is int for n in ids) and len(set(ids)) == len(ids), "Duplicate/invalid site CW identity")
    return rows


def crosswalk_check(before, after, row_binding):
    rows, final = _rows(before), _rows(after)
    indexed = {r["index"]: r for r in rows}
    need(indexed.get(239) == row_binding and indexed[239]["city_game_xy"] == list(OLD), "Pecs239 row differs")
    need(indexed.get(833, {}).get("city_game_xy") == list(TRICCIANA), "Tricciana833 marker differs")
    expected = copy.deepcopy(rows)
    next(r for r in expected if r["index"] == 239)["city_game_xy"] = list(NEW)
    need(final == expected, "Site CW changed a field other than239.city_game_xy")
    return rows, final


def _pixel(raw, width, height, x, y):
    need(0 <= x < width and 0 <= y < height, "Site pixel outside frame")
    start = 18 + 3 * ((height - 1 - y) * width + x)
    return raw[start:start + 3]


def _tga(raw, width, height):
    need(len(raw) == 18 + width * height * 3 and raw[:12] == bytes([0, 0, 2]) + bytes(9)
         and struct.unpack_from("<HHBB", raw, 12) == (width, height, 24, 0), "Unsupported site TGA frame")


def marker_check(before, after, rows, final):
    _tga(before, W, H)
    _tga(after, W, H)
    # Exact two-span equality proves that unrelated marker/region cells cannot change.
    need(after == apply(before, MAP_EDITS), "Site map changed outside the exact Pecs two-pixel swap")
    towns, ports, nearest = 0, 0, []
    for a, b in zip(rows, final):
        if not a["active"]:
            continue
        for kind, points, new_points in (("town", [a["city_game_xy"]] if a.get("city_game_xy") else [],
                                         [b["city_game_xy"]] if b.get("city_game_xy") else []),
                                        ("port", a.get("ports_game_xy", []), b.get("ports_game_xy", []))):
            towns += len(points) if kind == "town" else 0
            ports += len(points) if kind == "port" else 0
            wanted = bytes(3) if kind == "town" else bytes([255] * 3)
            for old, new in zip(points, new_points):
                need(type(old) is list and type(new) is list and len(old) == len(new) == 2
                     and all(type(x) is int for x in old + new), "Invalid site marker coordinate")
                need(_pixel(before, W, H, old[0], H - 1 - old[1]) == wanted
                     and _pixel(after, W, H, new[0], H - 1 - new[1]) == wanted, "Site town/port pixel binding differs")
                if not (a["index"] == 239 and kind == "town"):
                    need(old == new, "Unrelated town/port moved")
                    nearest.append(max(abs(new[0] - NEW[0]), abs(new[1] - NEW[1])))
    need((towns, ports) == MARKER_COUNTS, "Site marker counts differ")
    need(nearest and min(nearest) == 3, "Pecs marker separation differs")
    colour = bytes.fromhex("6b284d")
    need(all(_pixel(after, W, H, NEW[0] + dx, H - 1 - (NEW[1] + dy)) == colour
             for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx, dy) != (0, 0)), "New Pecs ring is not wholly Pecs")
    return {"town_markers": towns, "port_markers": ports, "nearest_marker_chebyshev": min(nearest),
            "owned_body_unchanged": True, "marker_exception": "only239.city_game_xy:2615,1033->2616,1033"}


def pad_samples(raw, name):
    width, height, unit, header = (HW, HH, 4, 8) if name == HGT else ((RW, RH, 3, 18) if name == ROUGH else (HW, HH, 3, 18))
    if name == HGT:
        need(len(raw) == 8 + 4 * HW * HH and struct.unpack_from("<II", raw) == (HW, HH), "Wrong site HGT frame")
    else:
        _tga(raw, width, height)
    guard = {(2*x+1+dx, 2*(H-1-y)+1+dy) for x, y in (OLD, NEW) for dx in range(-2, 3) for dy in range(-2, 3)}
    need(len(guard) == 35, "Wrong Pecs combined pad")
    return b"".join(raw[header + unit*((height-1-y)*width+x):header + unit*((height-1-y)*width+x)+unit]
                    for x, y in sorted(guard))


def physical_check(original, current, contract):
    for name in PHYSICAL:
        sample = pad_samples(original[name], name)
        need(metadata(sample) == contract["protected_pad_samples"][name] and pad_samples(current[name], name) == sample,
             "Pecs old/new protected pad changed: " + name)
    for x in range(2*NEW[0], 2*NEW[0]+3):
        for y in range(2*NEW[1], 2*NEW[1]+3):
            offset = y*HW+x
            need(struct.unpack_from("<f", current[HGT], 8+4*offset)[0] == LEVEL
                 and current[HEIGHT][18+3*offset:21+3*offset] == bytes([5, 5, 5]), "New Pecs platform/pair differs")
    _tga(original[FEATURE], W, H)
    need(all(_pixel(original[FEATURE], W, H, x, H-1-y) == bytes(3)
             for x in range(OLD[0]-1, NEW[0]+2) for y in range(OLD[1]-1, OLD[1]+2)), "Pecs feature footprint is not empty")
    return {"protected_union_pad_nodes": 35, "new_platform_nodes": 9, "new_platform_level": LEVEL,
            "physical_outputs_changed_by_site": 0}


def named_scenario_check(raw, expected_regions):
    text = raw.decode("utf-8-sig")
    # Deliberately bounded observation, not an attempted general script parser.
    need(not re.search(r"(?<![0-9])261[56](?![0-9])", text), "Named scenario contains old/new Pecs x literal")
    regions = len(re.findall(r"^\s*region\s+Pecs_Province\s*(?:;[^\n]*)?$", text, re.M))
    need(regions == expected_regions, "Named scenario Pecs region-key binding differs")
    return {"character_declarations": len(re.findall(r"^\s*character\s+", text, re.M)),
            "Pecs_region_key_bindings": regions, "old_new_x_literals": 0,
            "scope": "this exact named descr_strat only; overlays/scripts unclosed"}


def prepare(plan, specs, context, repairs, terrain, geography, reconstruct, saved_specs=(), reference_specs=()):
    validate_bindings(plan, context, [s["name"] for s in saved_specs])
    indexed = {spec["name"]: spec for spec in specs}
    need(len(indexed) == len(specs) and INPUTS <= set(indexed), "Incomplete/duplicate resolved site inputs")
    contract = context["contract"]
    original = {}
    for name in sorted(INPUTS):
        original[name] = reconstruct(indexed[name])
        need(metadata(original[name]) == {k: contract["input_bindings"][name][k] for k in ("bytes", "sha256")},
             "Observed site payload differs: " + name)
    labels = tuple(n for n in LABELS if n in geography["selected"] or n in repairs["selected"] or n in terrain["selected"])
    row = context["compositions"][labels]
    need(set(repairs["outputs"]) >= ({MAP, CW} if "host5" in repairs["selected"] else set()), "Incomplete host5 site guard pair")
    need(set(terrain["outputs"]) == ({HGT, HEIGHT, ROUGH} if terrain["selected"] else set()), "Incomplete terrain site guard set")
    need(set(geography["outputs"]) == ({MAP, CW, *PHYSICAL} if geography["selected"] else set()), "Incomplete map-component site guard set")
    current = dict(original)
    for prepared in (repairs, terrain, geography):
        for name, raw in prepared["outputs"].items():
            if name in current:
                current[name] = raw
    for name, expected in row["pre_site_seven_files"].items():
        need(metadata(current[name]) == expected, "Wrong selected pre-site composition: " + name)
    outputs = {MAP: apply(current[MAP], contract["map_edits"]), CW: apply(current[CW], contract["crosswalk_edits"])}
    for name, expected in row["after"].items():
        need(metadata(outputs[name]) == expected, "Pecs composition postimage differs: " + name)
    rows, final = crosswalk_check(current[CW], outputs[CW], contract["row239"])
    markers = marker_check(current[MAP], outputs[MAP], rows, final)
    physical = physical_check(original, current, contract)
    need(re.search(rb"(?m)^Pecs_Province\r?$", original[REGIONS]) is not None, "Pecs native region key absent")
    scenarios = {IMPERIAL: named_scenario_check(original[IMPERIAL], 1), EDITING: named_scenario_check(original[EDITING], 0)}
    need(len(reference_specs) == 1 and reference_specs[0]["name"] == EDITING, "Incomplete/extra named saved reference input")
    saved_reference = reconstruct(reference_specs[0])
    expected = contract["saved_editing_binding"]
    need(metadata(saved_reference) == {k: expected[k] for k in ("bytes", "sha256")}, "Saved Editing payload differs")
    scenarios["saved:" + EDITING] = named_scenario_check(saved_reference, 0)
    for spec in saved_specs:
        if spec["name"] == EDITING:
            need(metadata(reconstruct(spec)) == metadata(saved_reference), "Selected saved Editing differs from qualified reference")
    refs = context["references"]
    for name in NAMED_READSET:
        value = saved_reference if name.startswith("saved:") else original[name]
        need(metadata(value) == refs["named_payload_reads"][name]["actual"], "Named Pecs reference payload differs: " + name)
    need(original[CFG] == refs["cfg_declaration"].encode("utf-8")
         and original[LAUNCHER] == refs["observed_launcher_declaration"].encode("utf-8")
         and original[LAUNCHER].endswith(b"exit /b 3\r\n"), "Pecs inert observed control bytes differ")
    return {"selected": context["selected"], "outputs": outputs, "report": {
        "status": "STATIC_SOURCE_CANDIDATE", "activation": "INERT_OBSERVED_CONTROLS_ONLY", "portable_native_activation": "HELD", "hold": HOLD,
        "selected_pre_site_components": list(labels), "before_manifest": row["before"], "candidate_manifest": row["after"],
        "exact_map_and_crosswalk_inverses": True, "markers": markers, "physical": physical,
        "named_scenarios": scenarios, "finite_current_profile_references": "QUALIFIED_EXACT_NAMED_READSET",
        "named_reference_binding": {"path": REFERENCE_PATH, "sha256": REFERENCE_SHA256},
        "global_library_archive_consumers": "NOT_IN_SCOPE", "implicit_M2EX_runtime_loading": "UNCLAIMED", "native_tests": "UNRUN",
        "history_precision": "UNQUALIFIED", "payload_writes": 0}}

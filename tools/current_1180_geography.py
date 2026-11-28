"""Baseline-anchored geography coalescer for the one full current1180 builder.

No filesystem output/launch entry point. Frozen standalone producers retain
their whole-file guards. Final geography is composed from disjoint byte ledgers
against observed inputs, never by chaining whole-file postimages.
"""
from __future__ import annotations

import copy
import hashlib
import io
import itertools
import json
import math
from pathlib import Path
import struct
from types import ModuleType

CONTRACT_PATH = "profiles/1180-observed/components/ometepe-full-build-v2.json"
CONTRACT_SHA256 = "77e94d73ecdd9a6d40480c4533ed8da201013ac6c0928793cdfde3307f647be6"
SUPPORTED = ("ometepe-rincon",)
LABELS = ("ometepe-rincon", "host5", "etna", "eryri")
BASE = "data/world/maps/base/"
CW = "RUNTIME-REGION-CROSSWALK.json"
MAP, HGT, HEIGHT, ROUGH, GROUND, CLIMATE, FEATURE, TERRAIN = (
    BASE + name for name in ("map_regions.tga", "map_heights.hgt", "map_heights.tga", "map_roughness.tga",
                             "map_ground_types.tga", "map_climates.tga", "map_features.tga", "descr_terrain.txt"))
MAP_FILES = frozenset((MAP, HGT, HEIGHT, ROUGH, GROUND, CLIMATE))
OUTPUTS = MAP_FILES | {CW}
INPUTS = OUTPUTS | {FEATURE, TERRAIN}
W, H, HW, HH, RW, RH = 3400, 1540, 6801, 3081, 6800, 3080
OM_CODE = "tools/build_ometepe_rincon_component.py"
OM_RECIPE = "development/map-85pct/components/ometepe-rincon-v1.json"
TERRAIN_CODE = "tools/build_current_1180_terrain_component.py"
TERRAIN_RECIPE = "profiles/1180-observed/components/terrain-details-v1.json"


def need(value, message):
    if not value:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def metadata(raw):
    return {"bytes": len(raw), "sha256": sha(raw)}


def _unique(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, "Duplicate geography metadata key: " + key)
        result[key] = value
    return result


def decode(raw):
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=_unique,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError("Nonfinite geography metadata: " + value)))


def selected_names(names):
    need(type(names) in (list, tuple) and all(type(name) is str and name in SUPPORTED for name in names),
         "Unsupported map-component selection")
    need(len(set(names)) == len(names), "Duplicate --map-component selection")
    return list(names)


def _module(root, name, expected, adapter):
    path, raw = adapter._bound_bytes(root, name, expected["sha256"])
    need(len(raw) == expected["bytes"], "Pinned producer source length differs: " + name)
    module = ModuleType("_dlva_geo_" + Path(name).stem)
    module.__file__ = str(path)
    # Execute the same verified source buffer; never import a name/cached pyc.
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module


def load(root, names, repair_names, terrain_names, adapter):
    selected = selected_names(names)
    need(selected, "Map-component selection is empty")
    root = Path(root).resolve(strict=True)
    _, raw = adapter._bound_bytes(root, CONTRACT_PATH, CONTRACT_SHA256)
    contract = decode(raw)
    need(contract.get("schema") == "dlva-ometepe-next-full-build-contract/1"
         and set(contract["input_bindings"]) == INPUTS and set(contract["outputs"]) == OUTPUTS,
         "Wrong geography contract/input/output set")
    identities = contract["source_code_recipe_metadata"]
    om = _module(root, OM_CODE, identities[OM_CODE], adapter)
    _, om_raw = adapter._bound_bytes(root, OM_RECIPE, identities[OM_RECIPE]["sha256"])
    om_recipe = om._json(om_raw)
    om._validate_contract(om_recipe)
    terrain = _module(root, TERRAIN_CODE, identities[TERRAIN_CODE], adapter)
    _, terr_raw = adapter._bound_bytes(root, TERRAIN_RECIPE, identities[TERRAIN_RECIPE]["sha256"])
    terr_recipe = terrain.decode(terr_raw)
    terrain.validate_recipe(terr_recipe)
    repair_components = adapter.load_components(root, repair_names)
    if "host5" in repair_components:
        binding = repair_components["host5"]["binding"]
        need(binding["code_sha256"] == identities[binding["code"]]["sha256"]
             and binding["recipe_sha256"] == identities[binding["recipe"]]["sha256"],
             "Host5 producer/recipe differs from reviewed geography contract")
    if "ireland-model-case" in repair_components:
        binding = repair_components["ireland-model-case"]["binding"]
        need(binding["recipe_sha256"] == identities[binding["recipe"]]["sha256"],
             "Ireland metadata differs from reviewed independent layer")
    terrain_selected = adapter.selected_terrain_names(terrain_names)
    labels = [name for name in LABELS if name == "ometepe-rincon" or name in repair_components or name in terrain_selected]
    compositions = {}
    for row in contract["compositions"]:
        key = tuple(row["selected_map_components"])
        need(key == tuple(name for name in LABELS if name in key) and len(set(key)) == len(key)
             and key not in compositions and set(row["output_manifest"]) == OUTPUTS,
             "Duplicate/invalid geography composition or final target set")
        need(all(entry["bytes"] == contract["input_bindings"][name]["actual"]["bytes"]
                 and type(entry["sha256"]) is str and len(entry["sha256"]) == 64
                 for name, entry in row["output_manifest"].items()), "Invalid geography postimage identity")
        compositions[key] = row
    expected_keys = {tuple(name for name, chosen in zip(LABELS, flags) if chosen)
                     for flags in itertools.product((False, True), repeat=4)}
    need(set(compositions) == expected_keys, "Incomplete sixteen-composition geography contract")
    return {"adapter": adapter, "contract": contract, "om": om, "om_recipe": om_recipe,
            "terrain_tool": terrain, "terrain_recipe": terr_recipe, "repairs": repair_components,
            "terrain_selected": terrain_selected, "selected": selected, "labels": labels,
            "inputs": {name: row["actual"] for name, row in contract["input_bindings"].items()},
            "outputs": compositions[tuple(labels)]["output_manifest"],
            "binding": {"path": CONTRACT_PATH, "sha256": CONTRACT_SHA256,
                        "producer_identities": {name: identities[name] for name in (OM_CODE, OM_RECIPE, TERRAIN_CODE, TERRAIN_RECIPE)}}}


def validate_bindings(plan, context, saved_names=()):
    adapter = context["adapter"]
    for field, value in adapter.BASELINE.items():
        need(plan.get(field) == value, "Map component requires immutable observed47 " + field)
    files = plan["files"]
    folded = [name.replace("\\", "/").casefold() for name in files]
    need(len(set(folded)) == len(folded), "Geography target case collision")
    need(not any(name.split("/")[-1] == "map.rwm" for name in folded), "Geography cannot retain an observed map.rwm; fresh cache required")
    need(set(context["inputs"]) == INPUTS and set(context["outputs"]) == OUTPUTS, "Incomplete geography inputs/outputs")
    protected = {name.casefold() for name in INPUTS}
    need(not protected & {name.replace("\\", "/").casefold() for name in saved_names}, "Saved edit overlaps protected geography input")
    for name, expected in context["inputs"].items():
        need(name in files, "Geography observed input missing or case differs: " + name)
        entry = files[name]
        need({"bytes": entry["bytes"], "sha256": entry["sha256"]} == expected, "Geography observed input identity differs: " + name)
        pinned = context["contract"]["input_bindings"][name]["observed_plan_binding"]
        need(entry["source"] == pinned["source"] and entry.get("operation") == pinned.get("operation")
             and entry.get("recipe") == pinned.get("recipe"), "Geography original provider/recipe binding differs: " + name)
    if context["repairs"]:
        adapter.validate_bindings(plan, context["repairs"], saved_names)
    for repair, component in context["repairs"].items():
        targets = {name.replace("\\", "/").casefold() for name in component["outputs"]}
        if repair == "host5":
            need(set(component["outputs"]) == {MAP, CW}, "Host5 geography substitution must be the complete exact pair")
        else:
            need(not protected & targets, "Repair overlaps geography input/target: " + repair)
        need(not {name.casefold() for name in OUTPUTS} & {name.replace("\\", "/").casefold() for name in component["dependencies"]},
             "Geography output overlaps a preserved repair dependency")
    return context["inputs"]


def apply(raw, edits):
    """Equal-width disjoint byte union and whole-file inverse, from v2 proof."""
    if not edits:
        return raw
    end, out = 0, bytearray(raw)
    for edit in sorted(edits, key=lambda row: row["offset"]):
        offset = edit["offset"]
        before, after = bytes.fromhex(edit["before"]), bytes.fromhex(edit["after"])
        need(type(offset) is int and before and len(before) == len(after) and offset >= end
             and offset+len(before) <= len(raw), "Overlapping/out-of-bounds geography byte spans")
        need(raw[offset:offset+len(before)] == before, "Stale geography ledger preimage")
        out[offset:offset+len(before)] = after
        end = offset+len(before)
    inverse = bytearray(out)
    for edit in edits:
        before = bytes.fromhex(edit["before"])
        inverse[edit["offset"]:edit["offset"]+len(before)] = before
    need(bytes(inverse) == raw, "Geography whole-file inverse differs")
    return bytes(out)


def _delta(before, after):
    need(len(before) == len(after), "Crosswalk token width changed")
    edits, start = [], None
    for index, (old, new) in enumerate(zip(before, after)):
        if old != new and start is None:
            start = index
        if old == new and start is not None:
            edits.append({"offset": start, "before": before[start:index].hex(), "after": after[start:index].hex()})
            start = None
    if start is not None:
        edits.append({"offset": start, "before": before[start:].hex(), "after": after[start:].hex()})
    return edits


def _image_xy(edit, name):
    width, height, unit, header = (HW, HH, 4, 8) if name == HGT else ((RW, RH, 3, 18) if name == ROUGH else (HW, HH, 3, 18))
    point = (edit["offset"]-header)//unit
    return point % width, height-1-point//width


def _pixel(raw, width, height, x, y):
    offset = 18+3*((height-1-y)*width+x)
    return raw[offset:offset+3]


def _union_checks(original, outputs, all_edits, context):
    """Pure semantic checks copied/adapted from the frozen v2 proof functions."""
    tool, recipe = context["terrain_tool"], context["terrain_recipe"]
    pairs = tool.full_pair_check(original[HGT], original[HEIGHT])
    rows = context["om"]._json(original[CW])
    guard, markers = tool.marker_guard(rows)
    for name in (HGT, HEIGHT, ROUGH, GROUND, CLIMATE):
        width, height, unit, header = (HW, HH, 4, 8) if name == HGT else ((RW, RH, 3, 18) if name == ROUGH else (HW, HH, 3, 18))
        for x, y in guard:
            if 0 <= x < width and 0 <= y < height:
                offset = header+unit*((height-1-y)*width+x)
                need(outputs[name][offset:offset+unit] == original[name][offset:offset+unit], "Current marker pad changed: " + name)
    for row in rows:
        if not row["active"]:
            continue
        for kind, points in (("town", [row["city_game_xy"]] if row.get("city_game_xy") else []), ("port", row.get("ports_game_xy", []))):
            for x, y in points:
                offset = 18+3*(y*W+x)
                expected = bytes(3) if kind == "town" else bytes([255]*3)
                need(original[MAP][offset:offset+3] == expected == outputs[MAP][offset:offset+3], "Town/port marker binding changed")
    need({_image_xy(edit, HGT) for edit in all_edits[HGT]} == {_image_xy(edit, HEIGHT) for edit in all_edits[HEIGHT]},
         "Union HGT/height coordinate sets differ")
    for edit in all_edits[HGT]:
        x, y = _image_xy(edit, HGT)
        value = struct.unpack_from("<f", outputs[HGT], edit["offset"])[0]
        b, g, r = _pixel(outputs[HEIGHT], HW, HH, x, y)
        expected = struct.unpack("<f", struct.pack("<f", r*9511.272/255 if r else -3122.256*(255-b)/255))[0]
        need(value == expected, "Changed union height pair differs")
    selected = context["terrain_selected"]
    semantics = None
    if selected:
        changed = {label: {tuple(edit["image_xy"]) for edit in recipe["components"][label]["edits"][HGT]} for label in selected}
        listed = {tuple(edit["image_xy"]): bytes.fromhex(edit["after_hex"])
                  for label in selected for edit in recipe["components"][label]["edits"][ROUGH]}
        need(tool.recompute_roughness(original[HGT], outputs[HGT], original[ROUGH], changed, guard) == listed,
             "Union terrain roughness semantics differ")
        for (x, y), wanted in listed.items():
            need(_pixel(outputs[ROUGH], RW, RH, x, y) == wanted, "Union terrain roughness sample differs")
        slopes = []
        for label in selected:
            allowed = {bytes(3), bytes([0, 0, 255])} if label == "etna" else {bytes(3)}
            for x, y in changed[label]:
                need(tool.hval(outputs[HGT], x, y) > 0 and all(tool.hval(outputs[HGT], xx, yy) > 0
                     for xx in range(x-2, x+3) for yy in range(y-2, y+3)), "Union terrain water neighborhood differs")
                need(all(tool.pixel(original[FEATURE], W, H, xx, yy) in allowed
                     for xx in range(x//2-1, x//2+2) for yy in range(y//2-1, y//2+2)), "Union terrain feature guard differs")
                slopes.extend(math.degrees(math.atan(abs(tool.hval(outputs[HGT], x, y)-tool.hval(outputs[HGT], xx, yy))/(recipe["frame"]["cell_spacing_m"]/2)))
                              for xx, yy in ((x-1, y), (x+1, y), (x, y-1), (x, y+1)))
        need(max(slopes) < 35, "Union terrain slope guard failed")
        semantics = {"terrain_height_nodes": len(set().union(*changed.values())), "roughness_recomputed": len(listed),
                     "water_and_feature_guards": True, "max_changed_terrain_edge_slope_degrees": max(slopes), "native_test": "UNRUN"}
    return {"baseline_height_pairs_checked": pairs, "current_marker_pads_preserved": markers,
            "changed_height_pairs_exact": len(all_edits[HGT]), "union_terrain_semantics": semantics}


def prepare(plan, specs, context, prepared_repairs, prepared_terrain, reconstruct, saved_names=()):
    required = validate_bindings(plan, context, saved_names)
    specs_by_name = {spec["name"]: spec for spec in specs}
    need(len(specs_by_name) == len(specs), "Duplicate geography input specification")
    adapter, om, recipe = context["adapter"], context["om"], context["om_recipe"]
    original = {}
    for name, expected in required.items():
        need(name in specs_by_name, "Geography reconstructed input missing: " + name)
        raw = reconstruct(specs_by_name[name])
        adapter._check(raw, expected, "Geography observed input " + name)
        original[name] = raw
    need(prepared_repairs["selected"] == list(context["repairs"]), "Geography repair selection differs")
    expected_repairs = {name: value for component in context["repairs"].values() for name, value in component["outputs"].items()}
    need(set(prepared_repairs["outputs"]) == set(expected_repairs), "Incomplete/extra geography repair preflight outputs")
    for name, expected in expected_repairs.items():
        adapter._check(prepared_repairs["outputs"][name], expected, "Geography repair preflight " + name)
    need(prepared_terrain["selected"] == context["terrain_selected"], "Geography terrain selection differs")
    expected_terrain = context["terrain_recipe"]["postimages"]["+".join(context["terrain_selected"])] if context["terrain_selected"] else {}
    need(set(prepared_terrain["outputs"]) == set(expected_terrain), "Incomplete/extra terrain preflight outputs")
    for name, expected in expected_terrain.items():
        adapter._check(prepared_terrain["outputs"][name], expected, "Geography terrain preflight " + name)
    if context["terrain_selected"]:
        need(prepared_terrain["report"]["guard_pair"] == ("host5" if "host5" in context["repairs"] else "observed47")
             and prepared_terrain["report"]["native_test"] == "UNRUN", "Terrain preflight guard/native scope differs")
    runtime = recipe["profiles"]["runtime47"]
    om_ledgers = {name: recipe["files"][name]["edits"] for name in MAP_FILES}
    for name in MAP_FILES:
        om._native_header(io.BytesIO(original[name]), recipe["files"][name])
        expected = runtime["files"][name]
        adapter._check(original[name], {"bytes": expected["bytes"], "sha256": expected["source_sha256"]}, "Original runtime47 " + name)
        adapter._check(apply(original[name], om_ledgers[name]), {"bytes": expected["bytes"], "sha256": expected["postimage_sha256"]}, "Standalone Ometepe " + name)
    cw_expected = runtime["crosswalk"]
    adapter._check(original[CW], {"bytes": cw_expected["bytes"], "sha256": cw_expected["source_sha256"]}, "Original Ometepe crosswalk")
    om_cw = om._patch_crosswalk(original[CW], recipe["crosswalk_patch"])
    adapter._check(om_cw, {"bytes": cw_expected["bytes"], "sha256": cw_expected["postimage_sha256"]}, "Standalone Ometepe crosswalk")
    cw_ledgers = {"ometepe-rincon": _delta(original[CW], om_cw)}
    need(bool(cw_ledgers["ometepe-rincon"]), "Ometepe crosswalk operation is empty")
    ledgers = {"ometepe-rincon": om_ledgers}
    rows = om._json(original[CW])
    wanted = copy.deepcopy(rows)
    changed_rows = {recipe["crosswalk_patch"]["stable_id"]}
    for row in wanted:
        if row["index"] == recipe["crosswalk_patch"]["stable_id"]:
            row["candidate_tiles"] = recipe["crosswalk_patch"]["after"]
    if "host5" in context["repairs"]:
        host = context["repairs"]["host5"]
        host_rows = {row["id"] for row in host["contract"]["crosswalk"]["changes"]}
        need(not changed_rows & host_rows, "Host5/Ometepe crosswalk carrier overlap")
        _, _, host_cw_edits, _ = host["module"]._crosswalk(original[CW], host["contract"]["crosswalk"])
        cw_ledgers["host5"] = host_cw_edits
        ledgers["host5"] = {MAP: [{key: edit[key] for key in ("offset", "before", "after")} for edit in host["contract"]["map"]["edits"]]}
        for row in wanted:
            for change in host["contract"]["crosswalk"]["changes"]:
                if row["index"] == change["id"]:
                    row["candidate_tiles"] = change["after"]
        changed_rows |= host_rows
    for label in context["terrain_selected"]:
        ledgers[label] = {name: [{"offset": edit["offset"], "before": edit["before_hex"], "after": edit["after_hex"]} for edit in edits]
                          for name, edits in context["terrain_recipe"]["components"][label]["edits"].items()}
    outputs, all_edits = {}, {}
    for name in MAP_FILES:
        edits = [edit for label in context["labels"] for edit in ledgers[label].get(name, [])]
        outputs[name], all_edits[name] = apply(original[name], edits), edits
        reverse = original[name]
        for label in reversed(context["labels"]):
            reverse = apply(reverse, ledgers[label].get(name, []))
        need(reverse == outputs[name], "Geography component order differs")
    cw_edits = [edit for label in context["labels"] for edit in cw_ledgers.get(label, [])]
    outputs[CW] = apply(original[CW], cw_edits)
    reverse_cw = original[CW]
    for label in reversed(context["labels"]):
        reverse_cw = apply(reverse_cw, cw_ledgers.get(label, []))
    need(reverse_cw == outputs[CW] and om._json(outputs[CW]) == wanted, "Crosswalk union changed unrelated fields/order")
    need(set(outputs) == set(context["outputs"]) == OUTPUTS, "Geography final target set differs")
    for name, expected in context["outputs"].items():
        adapter._check(outputs[name], expected, "Final geography union " + name)
    checks = _union_checks(original, outputs, all_edits, context)
    report = {"schema": "dlva-full-build-geography-union/1", "status": "STATIC_PASS_NATIVE_UNRUN",
              "selected_map_components": context["labels"], "component_binding": context["binding"],
              "observed_input_files": required, "final_output_files": context["outputs"],
              "map_edits": {name: len(edits) for name, edits in all_edits.items() if edits},
              "crosswalk_count_rows": sorted(changed_rows), "exact_inverses": True, "reverse_order_identical": True,
              "inverse_restores_observed_sha256": {name: required[name]["sha256"] for name in OUTPUTS},
              "retained_preflight_scope": "Host5/terrain/Ireland reports are standalone baseline-anchored preflights, not final union identities.",
              "native_test": "UNRUN", "cache_test": "UNRUN", "fresh_cache_required_after_explicit_integration": True,
              "technical_geography_only": True,
              "holds": ["Native island/lake access, movement, rendering, ports, economy and campaign/cache gates remain UNRUN.",
                        "Carrier1254 is a technical identity; dated island affiliation remains unqualified."], **checks}
    return {"selected": list(context["selected"]), "outputs": outputs, "report": report}

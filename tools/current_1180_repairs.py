"""Pinned, optional bytes adapters for the unified current-1180 builder.

This helper has no output/emission entry point. The builder alone owns output.
Frozen component implementations and JSON are loaded from explicit project
paths; provider inputs are reconstructed through the builder's checked transfer.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from types import ModuleType

SUPPORTED = ("host5", "ireland-model-case")
SUPPORTED_TERRAIN = ("etna", "eryri")
TERRAIN_BINDING = {
    "code": "tools/build_current_1180_terrain_component.py",
    "code_sha256": "09c803bd467f3755137fbb68da16db8f727fdd5c52dd21ed09d63b1128574d37",
    "recipe": "profiles/1180-observed/components/terrain-details-v1.json",
    "recipe_sha256": "bdf11b0ef201fd395122da29e0fd2ebd4bdbb743f0db7056924e616d55c698ca"}
BINDINGS = {
    "host5": {
        "code": "tools/build_host5_component.py",
        "code_sha256": "e80a2db6b31ce8a932de301dd191be4dc0da6e3d3c92bc4f164e92bf276bd502",
        "recipe": "profiles/1180-observed/components/host5-v1.json",
        "recipe_sha256": "e7c362329466caeb1a66cbb643ce86da530252e27667d1f804834390d058b938"},
    "ireland-model-case": {
        "code": "tools/ireland_model_case_component.py",
        "code_sha256": "9635f0f44453ea853f6a9492e89268ed46042f3bca0d852244260c68a07dce69",
        "recipe": "profiles/1180-observed/components/ireland-model-case-v1.json",
        "recipe_sha256": "5719014527535587da09a26e1b86323b1197c3c666fc97f8bbc52c3f4c62cf3c"}}
BASELINE = {"observed_manifest_sha256": "47dbd282efcd2c62ec917c427b9d37cc37c41f339f73286c02a427efdf5db080",
            "observed_file_map_sha256": "58331d83898bbee3483235a9ec574d7cffbf1a6f2ee523f6a54bb5fc695d0fe7",
            "observed_target_token": "2c7131193e1c450f9291f5b8f8d9f2d0"}
CONTROL_TARGETS = {"dlva.cfg", "verify-dlva.ps1", "launch-dlva.cmd"}


def need(value, message):
    if not value:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def selected_names(names):
    need(isinstance(names, (list, tuple)), "Repair selection must be a list")
    need(all(type(name) is str and name in SUPPORTED for name in names), "Unsupported repair selection")
    need(len(set(names)) == len(names), "Duplicate --repair selection")
    return [name for name in SUPPORTED if name in names]


def _bound_bytes(root, relative, expected_sha):
    path = (root / relative).resolve(strict=True)
    need(path.is_relative_to(root) and path.is_file(), "Component path escapes tool root: " + relative)
    raw = path.read_bytes()
    need(digest(raw) == expected_sha, "Pinned component hash differs: " + relative)
    return path, raw


def load_components(component_root, names):
    """Load code/recipe metadata only; never resolve/open native payloads."""
    selected = selected_names(names)
    root = Path(component_root).resolve(strict=True)
    result = {}
    for name in selected:
        binding = BINDINGS[name]
        code_path, raw_code = _bound_bytes(root, binding["code"], binding["code_sha256"])
        recipe_path, raw_recipe = _bound_bytes(root, binding["recipe"], binding["recipe_sha256"])
        module = ModuleType("_dlva_repair_" + name.replace("-", "_"))
        module.__file__ = str(code_path)
        # Direct compilation avoids creating local __pycache__ during verification.
        exec(compile(raw_code, str(code_path), "exec"), module.__dict__)
        if name == "host5":
            contract = module._json(raw_recipe)
            module._validate_contract(contract)
            inputs = {contract["map"]["path"]: {"bytes": contract["map"]["bytes"], "sha256": contract["map"]["source_sha256"]},
                      contract["crosswalk"]["path"]: {"bytes": contract["crosswalk"]["bytes"], "sha256": contract["crosswalk"]["source_sha256"]}}
            outputs = {contract["map"]["path"]: {"bytes": contract["map"]["bytes"], "sha256": contract["map"]["postimage_sha256"]},
                       contract["crosswalk"]["path"]: {"bytes": contract["crosswalk"]["bytes"], "sha256": contract["crosswalk"]["postimage_sha256"]}}
            dependencies = {}
        else:
            contract = module.load_component(recipe_path)
            inputs = {contract["target"]: contract["input"]}
            outputs = {contract["target"]: contract["output"]}
            dependencies = {entry["profile_payload_path"]: {"bytes": entry["bytes"], "sha256": entry["sha256"]}
                            for entry in contract["preserved_textures"].values()}
            need(len(dependencies) == len(contract["preserved_textures"]), "Duplicate Ireland texture dependency")
        result[name] = {"module": module, "contract": contract, "binding": dict(binding),
                        "inputs": inputs, "outputs": outputs, "dependencies": dependencies}
    return result


def validate_bindings(plan, components, saved_names=()):
    """Pure metadata gate: observed preimages, finite dependencies, no overlap."""
    for field, expected in BASELINE.items():
        need(plan.get(field) == expected, "Selected repairs require exact observed47 " + field)
    files = plan["files"]
    by_case = {}
    for name in files:
        folded = name.replace("\\", "/").casefold()
        need(folded not in by_case, "Repair observed target case collision")
        by_case[folded] = name
    if "host5" in components:
        need(not any(name.replace("\\", "/").split("/")[-1].casefold() == "map.rwm" for name in files),
             "Host5 repair cannot retain an observed map.rwm; a fresh cache is required")
    occupied = {name.replace("\\", "/").casefold() for name in saved_names} | CONTROL_TARGETS
    targets, required = set(), {}
    for repair, component in components.items():
        need(set(component["inputs"]) == set(component["outputs"]), "Repair must replace exactly its existing targets: " + repair)
        for path, expected in component["inputs"].items():
            folded = path.casefold()
            need(folded not in targets and folded not in occupied, "Repair target collision with another derived layer: " + path)
            targets.add(folded)
            need(path in files, "Repair observed target missing or case differs: " + path)
            entry = files[path]
            need(entry["bytes"] == expected["bytes"] and entry["sha256"] == expected["sha256"], "Repair observed target preimage differs: " + path)
            required[path] = expected
        for path, expected in component["dependencies"].items():
            actual = by_case.get(path.casefold())
            need(actual is not None, "Repair dependency missing: " + path)
            entry = files[actual]
            need(entry["bytes"] == expected["bytes"] and entry["sha256"] == expected["sha256"], "Repair dependency profile identity differs: " + path)
            need(actual not in required or required[actual] == expected, "Repair dependency identity collision")
            required[actual] = expected
    # A repair cannot silently invalidate another repair's preserved dependency.
    dependencies = {path.casefold() for c in components.values() for path in c["dependencies"]}
    need(not targets & dependencies, "Repair target overlaps a preserved component dependency")
    need(not dependencies & {name.replace("\\", "/").casefold() for name in saved_names}, "Saved user edit overlaps a preserved repair dependency")
    return required


def _check(raw, expected, label):
    need(len(raw) == expected["bytes"] and digest(raw) == expected["sha256"], label + " byte/hash identity differs")


def prepare(plan, specs, components, reconstruct, saved_names=()):
    """Validate selected repairs in memory over exact reconstructed targets."""
    required = validate_bindings(plan, components, saved_names)
    by_name = {spec["name"]: spec for spec in specs}
    need(len(by_name) == len(specs), "Duplicate reconstructed target specification")
    observed = {}
    for name, expected in required.items():
        need(name in by_name, "Repair reconstructed target missing: " + name)
        raw = reconstruct(by_name[name])
        _check(raw, expected, "Repair observed input " + name)
        observed[name] = raw
    postimages, reports = {}, []
    for name, component in components.items():
        tool, contract = component["module"], component["contract"]
        if name == "host5":
            before = observed[tool.MAP]
            edits = [{key: edit[key] for key in ("offset", "before", "after")} for edit in contract["map"]["edits"]]
            after, inverse = tool._patch(before, edits)
            restored, _ = tool._patch(after, inverse)
            need(restored == before, "Host5 exact map inverse differs")
            cw_after, rows, _, _ = tool._crosswalk(observed[tool.CW], contract["crosswalk"])
            checks = tool._static_checks(before, after, rows, contract)
            outputs = {tool.MAP: after, tool.CW: cw_after}
            proof = {"inverse_exact": True, "checks": checks,
                     "fresh_cache_required_after_explicit_integration": True, "cache_test": "UNRUN"}
        else:
            target = contract["target"]
            outputs = {target: tool.transform_bytes(observed[target], contract)}
            for path, expected in component["dependencies"].items():
                actual = next(key for key in observed if key.casefold() == path.casefold())
                tool.check_bytes(observed[actual], expected, "Preserved referenced texture " + path)
            proof = {"inverse_exact": True, "texture_choices_unchanged": True,
                     "verified_texture_files": len(component["dependencies"]),
                     "changed_offsets": [edit["offset"] for edit in contract["edits"]]}
        need(set(outputs) == set(component["outputs"]), "Repair returned unexpected targets")
        for path, raw in outputs.items():
            _check(raw, component["outputs"][path], "Repair postimage " + path)
            need(path not in postimages, "Duplicate repair postimage")
            postimages[path] = raw
        reports.append({"repair": name, "status": "experimental_unplayed", "native_tests": "UNRUN",
                        "component_binding": component["binding"], "input_files": component["inputs"],
                        "output_files": component["outputs"], "preserved_dependencies": component["dependencies"], **proof})
    return {"selected": list(components), "outputs": postimages, "reports": reports}


def selected_terrain_names(names):
    need(isinstance(names, (list, tuple)), "Terrain selection must be a list")
    need(all(type(name) is str and name in SUPPORTED_TERRAIN for name in names), "Unsupported terrain selection")
    need(len(set(names)) == len(names), "Duplicate --terrain selection")
    return [name for name in SUPPORTED_TERRAIN if name in names]


def load_terrain(component_root, names):
    """Read only pinned code/JSON; execute exactly the verified source bytes."""
    selected = selected_terrain_names(names)
    need(selected, "Terrain selection is empty")
    root = Path(component_root).resolve(strict=True)
    code_path, raw_code = _bound_bytes(root, TERRAIN_BINDING["code"], TERRAIN_BINDING["code_sha256"])
    _, raw_recipe = _bound_bytes(root, TERRAIN_BINDING["recipe"], TERRAIN_BINDING["recipe_sha256"])
    module = ModuleType("_dlva_terrain_component")
    module.__file__ = str(code_path)
    exec(compile(raw_code, str(code_path), "exec"), module.__dict__)
    recipe = module.decode(raw_recipe)
    module.validate_recipe(recipe)
    observed = [pair for pair in recipe["map_crosswalk_guard_pairs"] if pair["name"] == "observed47"]
    need(len(observed) == 1, "Terrain observed guard pair missing or duplicate")
    inputs = dict(recipe["inputs"])
    inputs[module.REGIONS] = {"bytes": 18+3*module.LW*module.LH, "sha256": observed[0]["map_sha256"]}
    inputs[module.CROSSWALK] = {"bytes": 1096290, "sha256": observed[0]["crosswalk_sha256"]}
    outputs = recipe["postimages"]["+".join(selected)]
    need(set(outputs) == set(module.OUTPUTS), "Terrain must replace exactly three physical files")
    return {"module": module, "recipe": recipe, "binding": dict(TERRAIN_BINDING),
            "selected": selected, "inputs": inputs, "outputs": outputs, "repair_components": {}}


def validate_terrain_bindings(plan, terrain, saved_names=()):
    """Protect all seven observed inputs; allow only the exact paired host5 guard."""
    for field, expected in BASELINE.items():
        need(plan.get(field) == expected, "Selected terrain requires exact observed47 " + field)
    files = plan["files"]
    normalized = [name.replace("\\", "/").casefold() for name in files]
    need(len(set(normalized)) == len(normalized), "Terrain observed target case collision")
    need(not any(name.split("/")[-1] == "map.rwm" for name in normalized),
         "Terrain cannot retain an observed map.rwm; a fresh cache is required")
    tool, recipe = terrain["module"], terrain["recipe"]
    targets, dependencies = set(terrain["outputs"]), set(terrain["inputs"])
    need(targets == set(tool.OUTPUTS) and targets <= dependencies,
         "Terrain output/dependency set differs")
    need(dependencies == set(recipe["inputs"]) | {tool.REGIONS, tool.CROSSWALK},
         "Terrain requires exactly the complete physical inputs and map/crosswalk guard pair")
    protected = {name.casefold() for name in dependencies}
    saved = {name.replace("\\", "/").casefold() for name in saved_names}
    need(not protected & saved, "Saved user edit overlaps a terrain input or protected guard")
    need(not {name.casefold() for name in targets} & CONTROL_TARGETS, "Terrain control target collision")
    for name, expected in terrain["inputs"].items():
        need(name in files, "Terrain observed input missing or case differs: " + name)
        actual = files[name]
        need(actual["bytes"] == expected["bytes"] and actual["sha256"] == expected["sha256"],
             "Terrain observed input preimage differs: " + name)
    repairs = terrain["repair_components"]
    for repair, component in repairs.items():
        repair_targets = {name.replace("\\", "/").casefold() for name in component["outputs"]}
        overlap = protected & repair_targets
        if repair == "host5":
            need(set(component["outputs"]) == {tool.REGIONS, tool.CROSSWALK}
                 and overlap == {tool.REGIONS.casefold(), tool.CROSSWALK.casefold()}, "Host5 terrain guard substitution must be the complete pair")
            paired = [pair for pair in recipe["map_crosswalk_guard_pairs"] if pair["name"] == "host5"]
            need(len(paired) == 1 and component["outputs"][tool.REGIONS]["sha256"] == paired[0]["map_sha256"]
                 and component["outputs"][tool.CROSSWALK]["sha256"] == paired[0]["crosswalk_sha256"],
                 "Host5 terrain guard identity differs")
        else:
            need(not overlap, "Repair overlaps a protected terrain input: " + repair)
        need(not {name.casefold() for name in targets} & repair_targets, "Terrain and repair output collision")
        need(not {name.casefold() for name in targets} & {name.casefold() for name in component["dependencies"]},
             "Terrain output overlaps a preserved repair dependency")
    return terrain["inputs"]


def prepare_terrain(plan, specs, terrain, prepared_repairs, reconstruct, saved_names=()):
    """Compose the whole selected ledger set once, entirely in memory."""
    required = validate_terrain_bindings(plan, terrain, saved_names)
    by_name = {spec["name"]: spec for spec in specs}
    need(len(by_name) == len(specs), "Duplicate reconstructed terrain input specification")
    inputs = {}
    for name, expected in required.items():
        need(name in by_name, "Terrain reconstructed input missing: " + name)
        raw = reconstruct(by_name[name])
        _check(raw, expected, "Terrain observed input " + name)
        inputs[name] = raw
    repairs = terrain["repair_components"]
    need(prepared_repairs["selected"] == list(repairs), "Terrain prepared repair selection differs")
    expected_repair_outputs = {name: expected for component in repairs.values() for name, expected in component["outputs"].items()}
    need(set(prepared_repairs["outputs"]) == set(expected_repair_outputs), "Incomplete or extra prepared repair output")
    for name, expected in expected_repair_outputs.items():
        _check(prepared_repairs["outputs"][name], expected, "Terrain prepared repair " + name)
    tool = terrain["module"]
    if "host5" in repairs:
        for name in (tool.REGIONS, tool.CROSSWALK):
            inputs[name] = prepared_repairs["outputs"][name]
    report, outputs = tool.transform(inputs, terrain["recipe"], terrain["selected"])
    need(set(outputs) == set(terrain["outputs"]), "Unexpected terrain postimage set")
    for name, expected in terrain["outputs"].items():
        _check(outputs[name], expected, "Terrain postimage " + name)
    need(report.get("native_test") == "UNRUN", "Terrain native result must remain UNRUN")
    report = dict(report, component_binding=terrain["binding"], input_files=required,
                  effective_guard_inputs={name: {"bytes": len(inputs[name]), "sha256": digest(inputs[name])}
                                          for name in (tool.REGIONS, tool.CROSSWALK)},
                  fresh_cache_required_after_explicit_integration=True, cache_test="UNRUN")
    return {"selected": list(terrain["selected"]), "outputs": outputs, "report": report}

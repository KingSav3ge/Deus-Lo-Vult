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

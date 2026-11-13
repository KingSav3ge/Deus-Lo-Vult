#!/usr/bin/env python3
"""Verify or reconstruct the frozen current-1180 profile, entirely offline.

The default is read-only verification. A build always requires --output-new and
never replaces, resumes, removes, launches, or installs anything. Inputs are a
reviewed plan plus finite files rooted in explicitly selected source providers.
The baseline uses only the standard library. Optional Americas validation uses NumPy/Pillow.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys
from types import ModuleType
from typing import BinaryIO

PLAN_SCHEMA = "dlva-observed-build-input-plan/1"
RECEIPT_SCHEMA = "dlva-current-1180-build-receipt/1"
OBSERVED_MANIFEST_SHA256 = "47dbd282efcd2c62ec917c427b9d37cc37c41f339f73286c02a427efdf5db080"
OBSERVED_FILE_MAP_SHA256 = "58331d83898bbee3483235a9ec574d7cffbf1a6f2ee523f6a54bb5fc695d0fe7"
OBSERVED_TARGET_TOKEN = "2c7131193e1c450f9291f5b8f8d9f2d0"
OBSERVED_TARGET_COUNT = 18694
OBSERVED_TARGET_BYTES = 5994305442
RECEIPT_NAME = "BUILD-RECEIPT.json"
CONTROL_NAMES = ("dlva.cfg", "Verify-DLVA.ps1", "Launch-DLVA.cmd")
CHUNK_SIZE = 1024 * 1024
SHA256_RE = re.compile(r"[0-9a-fA-F]{64}\Z")
MOD_NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,99}\Z")
RESERVED_NAMES = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))}
PROVIDER_FLAGS = {"original_donor_backup": "--donor-backup", "reviewed_recovery": "--reviewed-recovery"}
SUPPORTED_REPAIRS = ("host5", "ireland-model-case")
SUPPORTED_TERRAIN = ("etna", "eryri")
SUPPORTED_MAP_COMPONENTS = ("ometepe-rincon",)
SUPPORTED_SITE_REPAIRS = ("pecs-east",)
SUPPORTED_REGION_OPTIMIZATION = ("americas",)
REGION_PLAN_PATH = "profiles/1180-observed/components/americas-aggregate-v1.json"
REGION_CONSUMER_PATH = "profiles/1180-observed/components/americas-consumers-v1.json"
REGION_PLAN_SHA256 = "ad661e1ea55e3cdffd71fc904d95aaec0f53a4b1ccc11a6474a34aa020fbcb15"
REGION_CONSUMER_SHA256 = "7da9492634d61bd5d973dd40b30306eb7a45c6e449b03ff59b8153a2903c948e"
REGION_ADAPTER_SHA256 = "959598ab68f0aeadb6bcc74bdbfff52a0d98f556f923170fbfb2d523d0b4b5d9"
REGION_REPLAY_SHA256 = "d363e777041f2f544449c5cd305daca6818c8e7e20761b46a72768f2f1f9947d"
SITES_ADAPTER_SHA256 = "abc1bde47545adae879d81e0a7e8398dc0e4fab9812ad899170f32598e469771"
SITE_ACTIVATION_HOLD = "HELD_PORTABLE_NATIVE_ACTIVATION: Pecs output requires inert observed controls; no portable/native activation"
REPAIRS_ADAPTER_SHA256 = "978d96bf76f773bc86faabd7a3810c71320d7f770067c3bc46bad8e83e43ce89"
GEOGRAPHY_ADAPTER_SHA256 = "476a022f4c89b3a255081cef2a811b97dab223bbc246072c323e22684ff7663d"
# Stage1 NATIVE-GENERATED-OUTPUTS.json: exact engine/user outputs and exact
# editor-preview filenames. These are runtime-presence exceptions, never source
# inputs, managed-payload hash exceptions, or build-time output exceptions.
RUNTIME_GENERATED_EXACT_PATHS = (
    "custom/previous battle.cbx", "preferences/advice", "preferences/keys.dat", "preferences/player.txt",
    "data/animations/aninterp.cache", "data/world/maps/base/map.rwm",
) + tuple("terrain/aerial_map/ground_types/" + name for name in (
    "arctic.dds", "beach.dds", "cultivated_high.dds", "desert_hills.dds", "desert_impassable.dds",
    "desert_mountains.dds", "desert_rocky_medium_fertility.dds", "desert_sandy_medium_fertility.dds",
    "fertility_10.dds", "fertility_2.dds", "fertility_3.dds", "fertility_4.dds", "fertility_5.dds",
    "fertility_6.dds", "fertility_7.dds", "fertility_8.dds", "fertility_9.dds", "impassable_land.dds",
    "impassable_sea.dds", "impassable_shrouded.dds", "middle_east_farm.dds", "mountains_low.dds",
    "scorched.dds", "snow_mountain.dds", "snow_thick.dds", "swamp.dds", "temperate_grassland_farm.dds",
    "temperate_hills_small.dds", "temperate_mountain.dds", "temperate_mountain_small.dds",
    "texture1_hilly.dds", "texture1_hilly_d.dds", "texture1_hilly_g.dds", "texture1_hilly_h.dds",
    "texture1_hilly_j.dds", "texture1_hilly_k.dds", "texture1_hilly_l.dds", "texture3.dds", "texture4.dds",
    "texture5.dds", "texture6.dds",
))
RUNTIME_SAVE_PATH_PATTERN = r"^saves/([^/]+)\.sav$"


class BuildError(Exception):
    """A validation or reconstruction failure; any new output is retained."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise BuildError(message)


def relative_name(value: object, context: str) -> str:
    require(isinstance(value, str) and bool(value), f"{context}: expected a nonempty relative path")
    value = value.replace("\\", "/")
    parts = value.split("/")
    require(all(part and part not in (".", "..") for part in parts), f"{context}: unsafe relative path {value!r}")
    for part in parts:
        require(not any(ord(ch) < 32 or ch in '<>:"|?*' for ch in part), f"{context}: unsafe path component {part!r}")
        require(not part.endswith((" ", ".")), f"{context}: trailing dot or space")
        require(part.split(".")[0].casefold() not in RESERVED_NAMES, f"{context}: reserved Windows path")
    return "/".join(parts)


def runtime_generated_path(value: object) -> bool:
    """Pure path semantics for source tests, without any runtime-check entrypoint."""
    try:
        name = relative_name(value, "generated runtime path")
    except BuildError:
        return False
    if name.casefold() in {path.casefold() for path in RUNTIME_GENERATED_EXACT_PATHS}:
        return True
    match = re.fullmatch(RUNTIME_SAVE_PATH_PATTERN, name, re.IGNORECASE)
    return match is not None and bool(match[1].strip(" ."))


def runtime_generated_policy_source() -> str:
    """Render the same finite policy into source; never execute PowerShell."""
    names = ",\n".join("    '" + path.replace("'", "''") + "'" for path in sorted(RUNTIME_GENERATED_EXACT_PATHS))
    return r'''# dlva-runtime-generated-path-policy/1; stage1 presence evidence only.
# Managed receipt entries are always hashed before these extra-file exceptions.
$generatedExact = @{}
foreach ($generatedName in @(
__EXACT_PATHS__
)) { $generatedExact[$generatedName] = $true }
function Test-DLVAGeneratedPath {
    param([object]$RelativePath)
    if ($RelativePath -isnot [string] -or [string]::IsNullOrEmpty($RelativePath)) { return $false }
    $normalized = $RelativePath.Replace('\', '/')
    if ($normalized -match '(^/|:|[\x00-\x1f<>"|?*]|(^|/)\.\.?(/|$)|//|[ .](/|$))') { return $false }
    foreach ($part in $normalized.Split('/')) {
        if ([string]::IsNullOrEmpty($part) -or $part -match '^(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\.|$)') { return $false }
    }
    if ($generatedExact.ContainsKey($normalized)) { return $true }
    if ($normalized -match '__SAVE_PATTERN__') {
        return $Matches[1].Trim([char[]]' .').Length -gt 0
    }
    return $false
}
'''.replace("__EXACT_PATHS__", names).replace("__SAVE_PATTERN__", RUNTIME_SAVE_PATH_PATTERN)


def size_value(value: object, context: str) -> int:
    require(isinstance(value, int) and not isinstance(value, bool) and value >= 0, f"{context}: expected a nonnegative integer")
    return value


def sha_value(value: object, context: str) -> str:
    require(isinstance(value, str) and SHA256_RE.fullmatch(value) is not None, f"{context}: invalid SHA-256")
    return value.lower()


def within(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def existing_root(value: Path | str, context: str) -> Path:
    try:
        root = Path(value).resolve(strict=True)
    except OSError as exc:
        raise BuildError(f"{context}: root unavailable: {exc}") from exc
    require(root.is_dir(), f"{context}: root must be a directory")
    return root


def parse_edits(recipe: object, context: str) -> list[tuple[int, bytes, bytes]]:
    require(isinstance(recipe, dict) and recipe.get("kind") == "byte_edits", f"{context}: unsupported recipe")
    edits = recipe.get("edits")
    require(isinstance(edits, list) and bool(edits), f"{context}: byte_edits requires a nonempty edits list")
    parsed = []
    end = 0
    for index, edit in enumerate(edits):
        label = f"{context} edit {index}"
        require(isinstance(edit, dict), f"{label}: expected an object")
        offset = size_value(edit.get("offset"), f"{label} offset")
        decoded = []
        for key in ("before_hex", "after_hex"):
            value = edit.get(key)
            require(isinstance(value, str) and len(value) % 2 == 0 and re.fullmatch(r"[0-9a-fA-F]*", value) is not None, f"{label}: invalid {key}")
            decoded.append(bytes.fromhex(value))
        before, after = decoded
        require(bool(before), f"{label}: before_hex must not be empty")
        require(offset >= end, f"{label}: edits must be ordered and must not overlap")
        parsed.append((offset, before, after))
        end = offset + len(before)
    return parsed


def _expected_observed_targets() -> dict:
    """Immutable production anchor; small unit fixtures mock this function only.

    No CLI, environment or plan field can replace this expected target binding.
    """
    return {"files": OBSERVED_TARGET_COUNT, "bytes": OBSERVED_TARGET_BYTES, "sha256": OBSERVED_FILE_MAP_SHA256}


def _canonical_target_metadata(items, context: str) -> tuple[dict, dict]:
    result, folded = {}, set()
    for raw_name, entry in items:
        name = relative_name(raw_name, context)
        require(name.casefold() not in folded, f"{context} case collision: {name}")
        require(isinstance(entry, dict), f"{context} {name}: expected an object")
        folded.add(name.casefold())
        result[name] = {"bytes": size_value(entry.get("bytes"), f"{context} {name} bytes"),
                        "sha256": sha_value(entry.get("sha256"), f"{context} {name} sha256")}
    require(bool(result), f"{context}: empty target set")
    encoded = json.dumps(result, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    binding = {"files": len(result), "bytes": sum(entry["bytes"] for entry in result.values()),
               "sha256": hashlib.sha256(encoded).hexdigest()}
    return result, binding


def target_map_binding(files: dict) -> tuple[dict, dict]:
    require(isinstance(files, dict), "Observed files must be an object")
    return _canonical_target_metadata(files.items(), "Observed target")


def observed_profile_binding(plan: dict) -> tuple[dict, dict]:
    """Bind complete semantic target metadata, independently of JSON encoding."""
    require(isinstance(plan, dict) and plan.get("schema") == PLAN_SCHEMA, f"Expected plan schema {PLAN_SCHEMA}")
    require(sha_value(plan.get("observed_manifest_sha256"), "declared observed manifest sha256") == OBSERVED_MANIFEST_SHA256,
            "Plan does not identify the frozen current-1180 observed manifest")
    require(sha_value(plan.get("observed_file_map_sha256"), "declared observed file-map sha256") == OBSERVED_FILE_MAP_SHA256,
            "Declared observed file-map identity differs")
    require(plan.get("observed_target_token") == OBSERVED_TARGET_TOKEN,
            "Declared observed target token differs; exact observed47 is required")
    targets, binding = target_map_binding(plan.get("files"))
    require(binding == _expected_observed_targets(),
            f"Observed target-map binding differs: files={binding['files']}, bytes={binding['bytes']}, sha256={binding['sha256']}")
    return targets, binding


def bind_resolved_specs(plan: dict, specs: list[dict]) -> tuple[dict, dict]:
    targets, binding = observed_profile_binding(plan)
    require(isinstance(specs, list), "Resolved specs must be a list")
    actual, actual_binding = _canonical_target_metadata(((spec["name"], spec) for spec in specs), "Resolved specs")
    require(actual == targets and actual_binding == binding, "Resolved specs differ from the complete observed target map")
    return targets, binding


def read_plan(plan_path: Path) -> tuple[dict, str]:
    try:
        raw = plan_path.read_bytes()
        plan = json.loads(raw, object_pairs_hook=unique_json_object)
    except (OSError, ValueError) as exc:
        raise BuildError(f"Cannot read input plan: {exc}") from exc
    require(isinstance(plan, dict) and plan.get("schema") == PLAN_SCHEMA, f"Expected plan schema {PLAN_SCHEMA}")
    require(sha_value(plan.get("observed_manifest_sha256"), "declared observed manifest sha256") == OBSERVED_MANIFEST_SHA256,
            "Plan does not identify the frozen current-1180 observed manifest")
    files = plan.get("files")
    require(isinstance(files, dict) and bool(files), "Plan files must be a nonempty object")
    targets, _ = observed_profile_binding(plan)
    # Normalize semantic target spelling/hash encoding before resolving providers.
    plan["observed_manifest_sha256"] = OBSERVED_MANIFEST_SHA256
    plan["observed_file_map_sha256"] = OBSERVED_FILE_MAP_SHA256
    plan["files"] = {relative_name(name, "Observed target"): {**entry, **targets[relative_name(name, "Observed target")]}
                     for name, entry in files.items()}
    return plan, hashlib.sha256(raw).hexdigest()


def schema_check(plan: dict, include_saved: bool = False) -> None:
    """Validate the plan contract without opening or resolving any payload."""
    files = plan["files"]
    names = {}
    def check_entry(name: str, entry: object, copy_only: bool = False) -> None:
        require(isinstance(entry, dict), f"{name}: expected an object")
        require("sourcefile" not in entry, f"{name}: unsupported sourcefile key; use source")
        expected_size = size_value(entry.get("bytes"), f"{name} bytes")
        expected_sha = sha_value(entry.get("sha256"), f"{name} sha256")
        source = entry.get("source")
        require(isinstance(source, dict), f"{name}: missing source object")
        require(set(source) == {"provider", "path", "bytes", "sha256"}, f"{name}: source must contain exactly provider/path/bytes/sha256")
        require(isinstance(source["provider"], str) and source["provider"] in ("repository", "original_donor_backup", "reviewed_recovery"), f"{name}: unsupported source provider")
        relative_name(source["path"], f"{name} source")
        source_size = size_value(source["bytes"], f"{name} source bytes")
        source_sha = sha_value(source["sha256"], f"{name} source sha256")
        if "recipe" in entry:
            require(not copy_only and entry.get("operation") in (None, "byte_edits"), f"{name}: recipe conflicts with operation or saved copy layer")
            edits = parse_edits(entry["recipe"], name)
            require(all(offset + len(before) <= source_size for offset, before, _ in edits), f"{name}: edit extends past source")
            require(source_size + sum(len(after) - len(before) for _, before, after in edits) == expected_size, f"{name}: recipe size does not match expected output")
        else:
            require(entry.get("operation") == "copy", f"{name}: expected operation copy or a byte_edits recipe")
            require(source_size == expected_size and source_sha == expected_sha, f"{name}: copy source and output metadata differ")
    for raw_name, entry in files.items():
        name = relative_name(raw_name, "output")
        require(name.casefold() not in names, f"Output case collision: {name}")
        require(name.casefold() != RECEIPT_NAME.casefold(), f"{RECEIPT_NAME} is reserved for the generated receipt")
        names[name.casefold()] = name
        check_entry(name, entry)
    for name in names:
        parts = name.split("/")
        require(not any("/".join(parts[:i]) in names for i in range(1, len(parts))), f"Output file/directory collision: {names[name]}")
    if include_saved:
        layer = plan.get("saved_user_edits")
        require(isinstance(layer, dict) and layer.get("status") == "experimental_unplayed", "--saved-user-edits requires an experimental_unplayed saved_user_edits layer")
        saved = layer.get("files")
        require(isinstance(saved, dict) and bool(saved), "Saved user edits files must be a nonempty object")
        seen = set()
        for raw_name, entry in saved.items():
            name = relative_name(raw_name, "saved user edit")
            require(name in names.values(), f"{name}: saved user edit must replace an exact observed target")
            require(name.casefold() not in seen and name not in CONTROL_NAMES, f"{name}: invalid or duplicate saved user edit target")
            seen.add(name.casefold())
            check_entry(name, entry, copy_only=True)


def load_plan(plan_path: Path, provider_arguments: dict[str, Path | None]) -> tuple[dict, list[dict], dict[str, Path], str]:
    plan, plan_sha = read_plan(plan_path)
    schema_check(plan)
    files = plan["files"]
    roots = {"repository": existing_root(provider_arguments["repository"], "repository")}
    specs = []
    output_names = {}
    for raw_name, entry in files.items():
        name = relative_name(raw_name, "output")
        folded = name.casefold()
        require(folded not in output_names, f"Output case collision: {name}")
        require(folded != RECEIPT_NAME.casefold(), f"{RECEIPT_NAME} is reserved for the generated receipt")
        output_names[folded] = name
        require(isinstance(entry, dict), f"{name}: expected an object")
        expected_size = size_value(entry.get("bytes"), f"{name} bytes")
        expected_sha = sha_value(entry.get("sha256"), f"{name} sha256")
        source = entry.get("source")
        require(isinstance(source, dict), f"{name}: missing source object")
        provider = source.get("provider")
        require(isinstance(provider, str) and provider in provider_arguments, f"{name}: unsupported source provider {provider!r}")
        if provider not in roots:
            argument = provider_arguments[provider]
            require(argument is not None, f"{name}: provider {provider} requires {PROVIDER_FLAGS[provider]}")
            roots[provider] = existing_root(argument, provider)
        source_name = relative_name(source.get("path"), f"{name} source")
        try:
            source_path = (roots[provider] / Path(source_name)).resolve(strict=True)
        except OSError as exc:
            raise BuildError(f"{name}: source unavailable: {exc}") from exc
        require(within(source_path, roots[provider]) and source_path.is_file(), f"{name}: source escapes provider root or is not a file")
        source_size = size_value(source.get("bytes"), f"{name} source bytes")
        source_sha = sha_value(source.get("sha256"), f"{name} source sha256")
        if "recipe" in entry:
            require(entry.get("operation") in (None, "byte_edits"), f"{name}: recipe conflicts with operation")
            edits = parse_edits(entry["recipe"], name)
            require(all(offset + len(before) <= source_size for offset, before, _ in edits), f"{name}: edit extends past source")
            require(source_size + sum(len(after) - len(before) for _, before, after in edits) == expected_size, f"{name}: recipe size does not match expected output")
        else:
            require(entry.get("operation") == "copy", f"{name}: expected operation copy or a byte_edits recipe")
            require(source_size == expected_size and source_sha == expected_sha, f"{name}: copy source and output metadata differ")
            edits = []
        specs.append({"name": name, "path": source_path, "source_size": source_size, "source_sha": source_sha, "bytes": expected_size, "sha256": expected_sha, "edits": edits})
    for name in output_names:
        parts = name.split("/")
        require(not any("/".join(parts[:i]) in output_names for i in range(1, len(parts))), f"Output file/directory collision: {output_names[name]}")
    specs.sort(key=lambda item: (item["name"].casefold(), item["name"]))
    bind_resolved_specs(plan, specs)
    return plan, specs, roots, plan_sha


def unique_json_object(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def saved_user_specs(plan: dict, provider_arguments: dict[str, Path | None], roots: dict[str, Path], observed: list[dict]) -> list[dict]:
    schema_check(plan, include_saved=True)
    layer = plan.get("saved_user_edits")
    require(isinstance(layer, dict) and layer.get("status") == "experimental_unplayed", "--saved-user-edits requires an experimental_unplayed saved_user_edits layer")
    files = layer.get("files")
    require(isinstance(files, dict) and bool(files), "Saved user edits files must be a nonempty object")
    baseline = {item["name"] for item in observed}
    result, seen = [], set()
    for raw_name, entry in files.items():
        name = relative_name(raw_name, "saved user edit")
        require(name in baseline, f"{name}: saved user edit must replace an exact observed target")
        require(name.casefold() not in seen, f"{name}: saved user edit case collision")
        require(name not in CONTROL_NAMES, f"{name}: saved user edit must not replace a generated control")
        seen.add(name.casefold())
        require(isinstance(entry, dict) and entry.get("operation") == "copy" and "recipe" not in entry, f"{name}: saved user edit requires a copy specification")
        source = entry.get("source")
        require(isinstance(source, dict), f"{name}: saved user edit requires source metadata")
        provider = source.get("provider")
        require(isinstance(provider, str) and provider in provider_arguments, f"{name}: unsupported saved user edit provider")
        if provider not in roots:
            argument = provider_arguments[provider]
            require(argument is not None, f"{name}: provider {provider} requires {PROVIDER_FLAGS[provider]}")
            roots[provider] = existing_root(argument, provider)
        source_name = relative_name(source.get("path"), f"{name} saved source")
        source_path = (roots[provider] / source_name).resolve(strict=True)
        require(within(source_path, roots[provider]) and source_path.is_file(), f"{name}: saved source escapes provider root or is not a file")
        source_size = size_value(source.get("bytes"), f"{name} saved source bytes")
        source_sha = sha_value(source.get("sha256"), f"{name} saved source sha256")
        expected_size = size_value(entry.get("bytes"), f"{name} saved bytes")
        expected_sha = sha_value(entry.get("sha256"), f"{name} saved sha256")
        require(source_size == expected_size and source_sha == expected_sha, f"{name}: saved copy source and output metadata differ")
        result.append({"name": name, "path": source_path, "source_size": source_size, "source_sha": source_sha, "bytes": expected_size, "sha256": expected_sha, "edits": []})
    return sorted(result, key=lambda item: (item["name"].casefold(), item["name"]))


def transfer(spec: dict, destination: BinaryIO | None = None) -> None:
    """Hash every original byte and every emitted byte, with bounded I/O."""
    source_hash, output_hash = hashlib.sha256(), hashlib.sha256()
    source_size = output_size = 0

    def emit(data: bytes) -> None:
        nonlocal output_size
        if destination is not None:
            destination.write(data)
        output_hash.update(data)
        output_size += len(data)

    with spec["path"].open("rb") as stream:
        def read(count: int) -> bytes:
            nonlocal source_size
            data = stream.read(count)
            source_hash.update(data)
            source_size += len(data)
            return data

        for offset, before, after in spec["edits"]:
            remaining = offset - source_size
            while remaining:
                data = read(min(CHUNK_SIZE, remaining))
                require(bool(data), f"{spec['name']}: source ended before edit offset")
                emit(data)
                remaining -= len(data)
            for index in range(0, len(before), CHUNK_SIZE):
                expected = before[index:index + CHUNK_SIZE]
                require(read(len(expected)) == expected, f"{spec['name']}: recipe before bytes mismatch at offset {offset + index}")
            for index in range(0, len(after), CHUNK_SIZE):
                emit(after[index:index + CHUNK_SIZE])
        while True:
            data = read(CHUNK_SIZE)
            if not data:
                break
            emit(data)
    require(source_size == spec["source_size"] and source_hash.hexdigest() == spec["source_sha"], f"{spec['name']}: source size/SHA-256 mismatch")
    require(output_size == spec["bytes"] and output_hash.hexdigest() == spec["sha256"], f"{spec['name']}: output size/SHA-256 mismatch")


def hash_file(path: Path) -> tuple[int, str]:
    digest, total = hashlib.sha256(), 0
    with path.open("rb") as stream:
        while True:
            chunk = stream.read(CHUNK_SIZE)
            if not chunk:
                break
            total += len(chunk)
            digest.update(chunk)
    return total, digest.hexdigest()


def verify_file_set(output: Path, expected: dict[str, dict], receipt_present: bool = False) -> dict[str, Path]:
    actual = {}
    for path in output.rglob("*"):
        require(not path.is_symlink(), f"Output contains a symbolic link: {path}")
        if path.is_file():
            name = path.relative_to(output).as_posix()
            if receipt_present and name == RECEIPT_NAME:
                continue
            actual[name] = path
    require(set(actual) == set(expected), f"Output file set mismatch: missing={sorted(set(expected) - set(actual))[:5]}, extra={sorted(set(actual) - set(expected))[:5]}")
    return actual


def verify_output(output: Path, expected: dict[str, dict], receipt_present: bool = False) -> dict[str, dict]:
    actual = verify_file_set(output, expected, receipt_present)
    manifest = {}
    for name in sorted(actual, key=lambda value: (value.casefold(), value)):
        size, digest = hash_file(actual[name])
        require(size == expected[name]["bytes"] and digest == expected[name]["sha256"], f"{name}: readback size/SHA-256 mismatch")
        manifest[name] = {"bytes": size, "sha256": digest}
    return manifest


def portable_configuration(observed_cfg: bytes, mod_name: str) -> bytes:
    """Replace only two value spans; retain every other observed config byte."""
    section = b""
    offset = 0
    edits = {b"mod": [], b"auto_save": []}
    for line in observed_cfg.splitlines(keepends=True):
        header = re.fullmatch(rb"[ \t]*\[([^\]\r\n]+)\][ \t]*(?:[;#][^\r\n]*)?(?:\r\n|\n|\r)?", line)
        if header:
            section = header[1].strip().lower()
        assignment = re.fullmatch(rb"([ \t]*)([A-Za-z_][A-Za-z0-9_]*)([ \t]*=[ \t]*)([^;#\r\n]*?)([ \t]*(?:[;#][^\r\n]*)?)(\r\n|\n|\r)?", line)
        if assignment:
            key = assignment[2].lower()
            if key in edits:
                required_section = b"features" if key == b"mod" else b"game"
                require(section == required_section, f"Observed cfg {key.decode()} must appear in [{required_section.decode()}]")
                value = assignment[4]
                require(bool(value), f"Observed cfg {key.decode()} value is empty")
                if key == b"auto_save":
                    require(value.lower() == b"false", "Observed cfg auto_save must be false before portable derivation")
                replacement = ("mods/" + mod_name).encode("ascii") if key == b"mod" else b"true"
                edits[key].append((offset + assignment.start(4), offset + assignment.end(4), replacement))
        offset += len(line)
    require(len(edits[b"mod"]) == 1, "Observed cfg requires exactly one [features] mod key")
    require(len(edits[b"auto_save"]) == 1, "Observed cfg requires exactly one [game] auto_save key")
    result, cursor = [], 0
    for start, end, replacement in sorted(edits[b"mod"] + edits[b"auto_save"]):
        result.extend((observed_cfg[cursor:start], replacement))
        cursor = end
    result.append(observed_cfg[cursor:])
    return b"".join(result)


def portable_controls(plan: dict, mod_name: str, specs: list[dict]) -> dict[str, bytes]:
    require(MOD_NAME_RE.fullmatch(mod_name) is not None and mod_name.casefold() not in RESERVED_NAMES, "Invalid --mod-name; use letters, numbers, underscores or hyphens")
    require(set(CONTROL_NAMES).issubset({item["name"] for item in specs}), "Portable mode requires the three observed control files")
    engine = plan.get("engine")
    require(isinstance(engine, dict), "Portable mode requires plan engine metadata")
    require(isinstance(engine.get("path"), str) and engine["path"].casefold() == "m2ex.exe", "Portable controls require engine.path M2EX.exe")
    sha_value(engine.get("sha256"), "engine sha256")
    size_value(engine.get("bytes"), "engine bytes")
    cfg_spec = next(item for item in specs if item["name"] == "dlva.cfg")
    observed_cfg = io.BytesIO()
    transfer(cfg_spec, observed_cfg)
    cfg = portable_configuration(observed_cfg.getvalue(), mod_name)
    verifier = r'''# Standalone offline payload and pinned-engine verification. No installation or policy changes.
param([switch]$PayloadOnly)
$ErrorActionPreference = 'Stop'
__RUNTIME_GENERATED_POLICY__
try {
    $root = [IO.Path]::GetFullPath($PSScriptRoot)
    $receiptPath = Join-Path $root 'BUILD-RECEIPT.json'
    $receipt = Get-Content -LiteralPath $receiptPath -Raw | ConvertFrom-Json
    if ($receipt.schema -ne 'dlva-current-1180-build-receipt/1' -or $receipt.controls -ne 'portable') { throw 'Unsupported build receipt.' }
    $expected = @{}
    foreach ($entry in $receipt.final_manifest.PSObject.Properties) {
        $name = $entry.Name.Replace('\', '/')
        if ($name -match '(^/|:|(^|/)\.\.?(/|$))' -or $expected.ContainsKey($name)) { throw 'Unsafe or duplicate manifest path.' }
        $expected[$name] = $entry.Value
        $path = Join-Path $root $name
        $item = Get-Item -LiteralPath $path -Force
        if ($item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw "Invalid payload file: $name" }
        if ($item.Length -ne $entry.Value.bytes -or (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $entry.Value.sha256) { throw "Payload hash mismatch: $name" }
    }
    $seen = 0
    $generated = 0
    $actualNames = @{}
    foreach ($item in Get-ChildItem -LiteralPath $root -Recurse -Force) {
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Payload contains a reparse point.' }
        $name = $item.FullName.Substring($root.Length + 1).Replace('\', '/')
        if ($actualNames.ContainsKey($name)) { throw "Duplicate case-insensitive runtime path: $name" }
        $actualNames[$name] = $true
        if ($item.PSIsContainer) {
            if (Test-DLVAGeneratedPath $name) { throw "Generated file path is a directory: $name" }
            continue
        }
        if ($name -eq 'BUILD-RECEIPT.json') { continue }
        if ($expected.ContainsKey($name)) { $seen++; continue }
        if (Test-DLVAGeneratedPath $name) { $generated++; continue }
        throw "Unexpected payload file: $name"
    }
    if ($seen -ne $expected.Count) { throw 'Payload file set mismatch.' }
    if (-not $PayloadOnly) {
        $modDir = Get-Item -LiteralPath $root
        if ($modDir.Name -ne $receipt.mod_name -or $modDir.Parent.Name -ne 'mods') { throw 'Install this folder as Game\mods\<mod_name> before launching.' }
        $enginePath = Join-Path $modDir.Parent.Parent.FullName 'M2EX.exe'
        $engine = Get-Item -LiteralPath $enginePath
        if ($engine.Length -ne $receipt.engine.bytes -or (Get-FileHash -LiteralPath $enginePath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $receipt.engine.sha256) { throw 'Pinned M2EX.exe size/SHA-256 mismatch.' }
    }
    Write-Host "DLVA payload verification passed ($generated documented generated files allowed). Native/game tests remain UNRUN by this offline builder."
    exit 0
} catch {
    Write-Error $_ -ErrorAction Continue
    exit 1
}
'''
    verifier = verifier.replace("__RUNTIME_GENERATED_POLICY__", runtime_generated_policy_source())
    launcher = f'''@echo off
setlocal
powershell.exe -NoProfile -File "%~dp0Verify-DLVA.ps1"
if errorlevel 1 exit /b 1
for %%I in ("%~dp0..\\..") do set "DLVA_GAME_ROOT=%%~fI"
pushd "%DLVA_GAME_ROOT%"
if errorlevel 1 exit /b 1
start "" /wait "%DLVA_GAME_ROOT%\\M2EX.exe" "@mods\\{mod_name}\\dlva.cfg"
set "DLVA_EXIT=%ERRORLEVEL%"
popd
exit /b %DLVA_EXIT%
'''
    return {"dlva.cfg": cfg, "Verify-DLVA.ps1": verifier.replace("\n", "\r\n").encode("ascii"), "Launch-DLVA.cmd": launcher.replace("\n", "\r\n").encode("ascii")}


def output_destination(value: str, roots: dict[str, Path], controls: str, mod_name: str) -> Path:
    candidate = Path(value).absolute()
    require(not os.path.lexists(candidate), f"--output-new already exists; refusing reuse: {candidate}")
    output = candidate.resolve(strict=False)
    require(not os.path.lexists(output), f"--output-new already exists; refusing reuse: {output}")
    require(output.parent.is_dir(), "--output-new parent directory must already exist")
    for label, root in roots.items():
        require(not within(output, root) and not within(root, output), f"--output-new must be disjoint from {label} root")
    if controls == "portable":
        require(output.name.casefold() == mod_name.casefold(), "Portable --output-new basename must match --mod-name")
    return output


def _load_reviewed_adapter(filename: str, expected_sha256: str, module_name: str):
    tool_root = Path(__file__).resolve().parent
    path = (tool_root / filename).resolve(strict=True)
    require(within(path, tool_root) and path.is_file(), "Build adapter escapes tools root: " + filename)
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == expected_sha256, "Reviewed build adapter hash differs: " + filename)
    module = ModuleType(module_name)
    module.__file__ = str(path)
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module


def repair_components(plan: dict, names: list[str], saved_names=()):
    """Load pinned component metadata without resolving or opening payloads."""
    if not names:
        return None, {}
    try:
        helper = _load_reviewed_adapter("current_1180_repairs.py", REPAIRS_ADAPTER_SHA256, "_current_1180_repairs")
        components = helper.load_components(Path(__file__).resolve().parents[1], names)
        helper.validate_bindings(plan, components, saved_names)
    except ValueError as exc:
        raise BuildError(f"Repair metadata validation failed: {exc}") from exc
    return helper, components


def preflight_repairs(plan: dict, specs: list[dict], names: list[str], saved_names=()) -> dict:
    helper, components = repair_components(plan, names, saved_names)
    if helper is None:
        return {"selected": [], "outputs": {}, "reports": []}
    def reconstruct(spec):
        target = io.BytesIO()
        transfer(spec, target)
        return target.getvalue()
    try:
        return helper.prepare(plan, specs, components, reconstruct, saved_names)
    except ValueError as exc:
        raise BuildError(f"Repair payload validation failed: {exc}") from exc


def terrain_components(plan: dict, names: list[str], repair_names=(), saved_names=()):
    """Load pinned terrain metadata/code only; no provider payload access."""
    if not names:
        return None, None
    try:
        helper = _load_reviewed_adapter("current_1180_repairs.py", REPAIRS_ADAPTER_SHA256, "_current_1180_terrain_adapter")
        root = Path(__file__).resolve().parents[1]
        terrain = helper.load_terrain(root, names)
        terrain["repair_components"] = helper.load_components(root, repair_names)
        if terrain["repair_components"]:
            helper.validate_bindings(plan, terrain["repair_components"], saved_names)
        helper.validate_terrain_bindings(plan, terrain, saved_names)
    except ValueError as exc:
        raise BuildError(f"Terrain metadata validation failed: {exc}") from exc
    return helper, terrain


def preflight_terrain(plan: dict, specs: list[dict], names: list[str], repairs: dict, saved_names=()) -> dict:
    helper, terrain = terrain_components(plan, names, repairs["selected"], saved_names)
    if helper is None:
        return {"selected": [], "outputs": {}, "report": None}
    def reconstruct(spec):
        target = io.BytesIO()
        transfer(spec, target)
        return target.getvalue()
    try:
        return helper.prepare_terrain(plan, specs, terrain, repairs, reconstruct, saved_names)
    except ValueError as exc:
        raise BuildError(f"Terrain payload validation failed: {exc}") from exc


def map_components(plan: dict, names: list[str], repair_names=(), terrain_names=(), saved_names=()):
    """Pinned map/union metadata only; no native provider opens."""
    if not names:
        return None, None
    root = Path(__file__).resolve().parents[1]
    try:
        helper = _load_reviewed_adapter("current_1180_geography.py", GEOGRAPHY_ADAPTER_SHA256, "_current_1180_geography")
        adapter = _load_reviewed_adapter("current_1180_repairs.py", REPAIRS_ADAPTER_SHA256, "_current_1180_map_adapter")
        context = helper.load(root, names, repair_names, terrain_names, adapter)
        helper.validate_bindings(plan, context, saved_names)
    except ValueError as exc:
        raise BuildError(f"Map-component metadata validation failed: {exc}") from exc
    return helper, context


def preflight_map_components(plan: dict, specs: list[dict], names: list[str], repairs: dict, terrain: dict, saved_names=()) -> dict:
    helper, context = map_components(plan, names, repairs["selected"], terrain["selected"], saved_names)
    if helper is None:
        return {"selected": [], "outputs": {}, "report": None}
    def reconstruct(spec):
        target = io.BytesIO()
        transfer(spec, target)
        return target.getvalue()
    try:
        result = helper.prepare(plan, specs, context, repairs, terrain, reconstruct, saved_names)
        for report in repairs["reports"]:
            report["proof_scope"] = "standalone_baseline_preflight; final union identities are in map_components/final_manifest"
        if terrain["report"] is not None:
            terrain["report"]["proof_scope"] = "standalone_baseline_preflight; final union identities are in map_components/final_manifest"
        return result
    except ValueError as exc:
        raise BuildError(f"Map-component payload validation failed: {exc}") from exc


def site_output_policy(names, controls, output_new, roots):
    """Finite inert-source gate. Inspect only known executable names in ancestors."""
    require(type(names) in (list, tuple) and all(type(n) is str and n in SUPPORTED_SITE_REPAIRS for n in names), "Unsupported site repair")
    require(len(set(names)) == len(names), "Duplicate --site-repair selection")
    if not names:
        return
    require(controls == "observed", SITE_ACTIVATION_HOLD)
    require(isinstance(output_new, (str, Path)) and bool(str(output_new)), "Inert Pecs output requires a new destination")
    output = Path(output_new).expanduser().absolute()
    require(not output.exists() and not output.is_symlink(), "Output must be nonexistent; no reuse or overwrite")
    parent = output.parent.resolve(strict=True)
    require(parent.is_dir(), "Output parent must be an existing directory")
    output = parent / output.name
    for ancestor in (parent, *parent.parents):
        require(not any((ancestor / engine).exists() for engine in ("M2EX.exe", "medieval2.exe")),
                "Inert Pecs source output cannot be inside an existing game installation")
    source_roots = [Path(__file__).resolve().parents[1]] + [Path(root).resolve() for root in roots.values() if root is not None]
    require(not any(within(output, root) or within(root, output) for root in source_roots),
            "Inert Pecs source output must be disjoint from live source/provider roots")


def site_components(plan: dict, names: list[str], saved_names=()):
    if not names:
        return None, None
    try:
        helper = _load_reviewed_adapter("current_1180_sites.py", SITES_ADAPTER_SHA256, "_current_1180_sites")
        adapter = _load_reviewed_adapter("current_1180_repairs.py", REPAIRS_ADAPTER_SHA256, "_current_1180_site_adapter")
        context = helper.load(Path(__file__).resolve().parents[1], names, adapter)
        helper.validate_bindings(plan, context, saved_names)
    except ValueError as exc:
        raise BuildError(f"Site-repair metadata validation failed: {exc}") from exc
    return helper, context


def preflight_site_repairs(plan, specs, names, repairs, terrain, geography, saved=(), roots=None):
    helper, context = site_components(plan, names, [s["name"] for s in saved])
    if helper is None:
        return {"selected": [], "outputs": {}, "report": None}
    require(isinstance(roots, dict) and "repository" in roots, "Pecs named reference requires resolved repository provider")
    entry = context["contract"]["saved_editing_binding"]
    source = entry["source"]
    require(source["provider"] == "repository", "Pecs named saved reference must use repository provider")
    source_name = relative_name(source["path"], "Pecs saved reference source")
    source_path = (roots["repository"] / source_name).resolve(strict=True)
    require(within(source_path, roots["repository"]) and source_path.is_file(), "Pecs saved reference escapes repository provider")
    reference = {"name": helper.EDITING, "path": source_path, "source_size": source["bytes"], "source_sha": source["sha256"],
                 "bytes": entry["bytes"], "sha256": entry["sha256"], "edits": []}
    def reconstruct(spec):
        target = io.BytesIO()
        transfer(spec, target)
        return target.getvalue()
    try:
        result = helper.prepare(plan, specs, context, repairs, terrain, geography, reconstruct, saved, [reference])
        result["report"]["component_binding"] = {
            "adapter": {"path": "tools/current_1180_sites.py", "sha256": SITES_ADAPTER_SHA256},
            "recipe": {"path": helper.CONTRACT_PATH, "sha256": helper.CONTRACT_SHA256},
            "reviewed_source_commit": context["contract"].get("reviewed_source_commit")}
        if geography["report"] is not None:
            geography["report"]["proof_scope"] = "pre_site_union; final Pecs map/CW identities are in site_repairs/final_manifest"
        return result
    except ValueError as exc:
        raise BuildError(f"Site-repair payload validation failed: {exc}") from exc


def region_policy(args, roots=None):
    selected = getattr(args, "region_optimization", None)
    require(selected is None or selected in SUPPORTED_REGION_OPTIMIZATION, "Unsupported region optimization")
    if selected is None:
        return
    require(sorted(getattr(args, "repair", [])) == sorted(SUPPORTED_REPAIRS), "Americas requires exact host5 + ireland-model-case repairs")
    require(sorted(getattr(args, "terrain", [])) == sorted(SUPPORTED_TERRAIN), "Americas requires exact Etna + Eryri terrain")
    require(getattr(args, "map_component", []) == ["ometepe-rincon"], "Americas requires exactly Ometepe/Rincon")
    require(not getattr(args, "saved_user_edits", False) and not getattr(args, "site_repair", []), "Americas saved/Pecs crossproducts are unreviewed")
    if getattr(args, "output_new", None):
        require(args.controls == "observed", "Americas native activation held; output requires observed controls")
        candidate = Path(args.output_new).absolute()
        require(not os.path.lexists(candidate), "Americas output must be new")
        parent = candidate.parent.resolve(strict=True)
        for ancestor in (parent, *parent.parents):
            require(not any((ancestor / engine).exists() for engine in ("M2EX.exe", "medieval2.exe")), "Americas inert output cannot be inside a game installation")
        known_roots = [Path(__file__).resolve().parents[1]] + [Path(v).resolve() for v in (roots or {}).values() if v is not None]
        require(not any(within(parent / candidate.name, r) or within(r, parent / candidate.name) for r in known_roots), "Americas output overlaps source/provider root")


def region_metadata(plan, args):
    """Metadata-only path: no adapter import or provider file resolution."""
    region_policy(args)
    if getattr(args, "region_optimization", None) is None:
        return None
    root = Path(__file__).resolve().parents[1]
    raw = (root / REGION_PLAN_PATH).read_bytes()
    consumer_raw = (root / REGION_CONSUMER_PATH).read_bytes()
    require(hashlib.sha256(raw).hexdigest() == REGION_PLAN_SHA256, "Americas plan hash differs")
    require(hashlib.sha256(consumer_raw).hexdigest() == REGION_CONSUMER_SHA256, "Americas consumer hash differs")
    component = json.loads(raw, object_pairs_hook=unique_json_object)
    consumers = json.loads(consumer_raw, object_pairs_hook=unique_json_object)
    require(component["selection"] == "americas" and not component["native_runtime_tested"], "Invalid Americas component metadata")
    require(set(component["files"]).isdisjoint(component["guard_files"]), "Americas source/guard overlap")
    for name in set(component["files"]) | set(component["guard_files"]):
        relative_name(name, "Americas component input")
        require(name in plan["files"], "Americas input absent from observed provider plan: " + name)
    for name, pin in consumers["files"].items():
        relative_name(name, "Americas finite consumer")
        if pin.get("absent"):
            require(name not in plan["files"], "Previously absent Americas consumer now present: " + name)
        else:
            require(name in plan["files"] and plan["files"][name]["bytes"] == pin["bytes"] and plan["files"][name]["sha256"] == pin["sha256"], "Americas consumer metadata drift: " + name)
    return {"raw": raw, "consumer_raw": consumer_raw, "plan": component, "consumers": consumers}


def _region_adapter():
    # Import dependency only from reviewed bytes; do not trust a same-name cached module.
    had_previous = 'current_map_composite' in sys.modules
    previous = sys.modules.get("current_map_composite")
    replay = _load_reviewed_adapter("current_map_composite.py", REGION_REPLAY_SHA256, "_reviewed_americas_replay")
    sys.modules["current_map_composite"] = replay
    try:
        return _load_reviewed_adapter("export_americas_admission.py", REGION_ADAPTER_SHA256, "_reviewed_americas_admission")
    finally:
        if not had_previous:
            sys.modules.pop("current_map_composite", None)
        else:
            sys.modules["current_map_composite"] = previous


def preflight_region_optimization(plan, specs, args, repairs, terrain, geography, saved=()):
    context = region_metadata(plan, args)
    if context is None:
        return {"selected": [], "outputs": {}, "report": None}
    require(not saved, "Americas cannot compose saved user edits")
    require(sorted(repairs["selected"]) == sorted(SUPPORTED_REPAIRS) and sorted(terrain["selected"]) == sorted(SUPPORTED_TERRAIN) and geography["selected"] == ["ometepe-rincon"], "Americas preflight receiver selections differ")
    byname = {spec["name"]: spec for spec in specs}
    require(len(byname) == len(specs), "Duplicate resolved spec")
    composed = {**repairs["outputs"], **terrain["outputs"], **geography["outputs"]}
    def reconstruct(name):
        require(name in byname, "Americas finite input missing from specs: " + name)
        if name in composed:
            return composed[name]
        stream = io.BytesIO()
        transfer(byname[name], stream)
        return stream.getvalue()
    source = {name: reconstruct(name) for name in set(context["plan"]["files"]) | set(context["plan"]["guard_files"])}
    consumers = {}
    for name, pin in context["consumers"]["files"].items():
        if pin.get("absent"):
            require(name not in byname and name not in composed, "Unexpected Americas consumer in resolved composition")
            consumers[name] = None
        else:
            consumers[name] = reconstruct(name)
    try:
        outputs, report = _region_adapter().build_from_bytes(context["raw"], source, context["consumer_raw"], consumers)
    except (ValueError, ImportError) as exc:
        raise BuildError("Americas admission failed: " + str(exc)) from exc
    require(set(outputs) <= set(byname), "Americas output extends frozen target set")
    report["component_binding"] = {"plan": REGION_PLAN_SHA256, "consumers": REGION_CONSUMER_SHA256, "adapter": REGION_ADAPTER_SHA256, "replay": REGION_REPLAY_SHA256}
    for prior in [*repairs["reports"], terrain["report"], geography["report"]]:
        if prior is not None:
            prior["proof_scope"] = "pre_region_optimization_union; final identities are in region_optimization/final_manifest"
    return {"selected": ["americas"], "outputs": outputs, "report": report}


def build(plan: dict, specs: list[dict], roots: dict[str, Path], plan_sha: str, args: argparse.Namespace, saved: list[dict] | None = None) -> dict:
    region_policy(args, roots)
    site_output_policy(getattr(args, "site_repair", []), args.controls, args.output_new, roots)
    saved = saved or []
    observed_targets, target_binding = bind_resolved_specs(plan, specs)
    output = output_destination(args.output_new, roots, args.controls, args.mod_name)
    # All inputs and byte recipes are proven before the first output directory.
    preflight(specs + saved)
    repairs = preflight_repairs(plan, specs, getattr(args, "repair", []), [spec["name"] for spec in saved])
    terrain = preflight_terrain(plan, specs, getattr(args, "terrain", []), repairs, [spec["name"] for spec in saved])
    geography = preflight_map_components(plan, specs, getattr(args, "map_component", []), repairs, terrain, [spec["name"] for spec in saved])
    sites = preflight_site_repairs(plan, specs, getattr(args, "site_repair", []), repairs, terrain, geography, saved, roots)
    regions = preflight_region_optimization(plan, specs, args, repairs, terrain, geography, saved)
    generated = portable_controls(plan, args.mod_name, specs) if args.controls == "portable" else {}
    output.mkdir()
    try:
        for spec in specs:
            destination = output / Path(spec["name"])
            destination.parent.mkdir(parents=True, exist_ok=True)
            with destination.open("xb") as stream:
                transfer(spec, stream)
        expected = {item["name"]: {"bytes": item["bytes"], "sha256": item["sha256"]} for item in specs}
        observed_manifest = verify_output(output, expected)
        actual_observed, actual_binding = target_map_binding(observed_manifest)
        require(actual_observed == observed_targets and actual_binding == target_binding,
                "Observed readback differs from the complete immutable target map")
        observed_pass = {"passed": True, "files": len(observed_manifest), "bytes": sum(item["bytes"] for item in observed_manifest.values()), "observed_manifest_sha256": OBSERVED_MANIFEST_SHA256,
                         "observed_file_map_sha256": OBSERVED_FILE_MAP_SHA256, "observed_target_token": OBSERVED_TARGET_TOKEN,
                         "verified_target_map_sha256": actual_binding["sha256"]}
        saved_manifest = {}
        for spec in saved:
            with (output / spec["name"]).open("wb") as stream:
                transfer(spec, stream)
            metadata = {"bytes": spec["bytes"], "sha256": spec["sha256"]}
            require(hash_file(output / spec["name"]) == (metadata["bytes"], metadata["sha256"]), f"{spec['name']}: saved user edit readback mismatch")
            saved_manifest[spec["name"]] = metadata
            expected[spec["name"]] = metadata
        for name, data in repairs["outputs"].items():
            if name in geography["outputs"] or name in sites["outputs"] or name in regions["outputs"]:
                continue
            # Only baseline files owned by this new output are replaced.
            original = observed_manifest[name]
            require(hash_file(output / name) == (original["bytes"], original["sha256"]), f"{name}: repair output preimage changed")
            (output / name).write_bytes(data)
            metadata = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
            require(hash_file(output / name) == (metadata["bytes"], metadata["sha256"]), f"{name}: repaired payload readback mismatch")
            expected[name] = metadata
        for name, data in terrain["outputs"].items():
            if name in geography["outputs"] or name in sites["outputs"] or name in regions["outputs"]:
                continue
            original = observed_manifest[name]
            require(hash_file(output / name) == (original["bytes"], original["sha256"]), f"{name}: terrain output preimage changed")
            (output / name).write_bytes(data)
            metadata = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
            require(hash_file(output / name) == (metadata["bytes"], metadata["sha256"]), f"{name}: terrain payload readback mismatch")
            expected[name] = metadata
        # Coalesced geography owns each shared target once after observed proof.
        for name, data in geography["outputs"].items():
            if name in sites["outputs"] or name in regions["outputs"]:
                continue
            original = observed_manifest[name]
            require(hash_file(output / name) == (original["bytes"], original["sha256"]), f"{name}: geography output preimage changed")
            (output / name).write_bytes(data)
            metadata = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
            require(hash_file(output / name) == (metadata["bytes"], metadata["sha256"]), f"{name}: geography payload readback mismatch")
            expected[name] = metadata
        # Site outputs already compose all selected map/CW edits in memory.
        for name, data in sites["outputs"].items():
            if name in regions["outputs"]:
                continue
            original = observed_manifest[name]
            require(hash_file(output / name) == (original["bytes"], original["sha256"]), f"{name}: site output preimage changed")
            (output / name).write_bytes(data)
            metadata = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
            require(hash_file(output / name) == (metadata["bytes"], metadata["sha256"]), f"{name}: site payload readback mismatch")
            expected[name] = metadata
        # Final region union owns each of its targets exactly once after observed proof.
        for name, data in regions["outputs"].items():
            original = observed_manifest[name]
            require(hash_file(output / name) == (original["bytes"], original["sha256"]), f"{name}: region output preimage changed")
            (output / name).write_bytes(data)
            metadata = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
            require(hash_file(output / name) == (metadata["bytes"], metadata["sha256"]), f"{name}: region readback mismatch")
            expected[name] = metadata
        derived = {}
        # These three replacements occur only after the exact observed replay passes.
        for name, data in generated.items():
            (output / name).write_bytes(data)
            metadata = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
            require(hash_file(output / name) == (metadata["bytes"], metadata["sha256"]), f"{name}: generated control readback mismatch")
            expected[name] = metadata
            derived[name] = metadata
        verify_file_set(output, expected)
        final_manifest = {name: expected[name] for name in observed_manifest}
        derived_profile = bool(generated or saved or repairs["selected"] or terrain["selected"] or geography["selected"] or sites["selected"] or regions["selected"])
        receipt = {"schema": RECEIPT_SCHEMA, "input_plan_sha256": plan_sha, "profile_id": plan.get("profile_id", "current-1180"), "source_repository_commit": plan.get("source_repository_commit"), "source_providers": sorted(roots), "controls": args.controls, "mod_name": args.mod_name, "engine": plan.get("engine"), "exact_observed_replay": observed_pass, "derived_controls": derived, "saved_user_edits": {"selected": bool(saved), "status": "experimental_unplayed" if saved else "not_selected", "files": saved_manifest}, "repairs": {"selected": repairs["selected"], "status": "experimental_unplayed" if repairs["selected"] else "not_selected", "components": repairs["reports"]}, "terrain": {"selected": terrain["selected"], "status": "experimental_unplayed" if terrain["selected"] else "not_selected", "component": terrain["report"]}, "map_components": {"selected": geography["selected"], "status": "experimental_unplayed" if geography["selected"] else "not_selected", "component": geography["report"]}, "site_repairs": {"selected": sites["selected"], "status": "STATIC_SOURCE_CANDIDATE" if sites["selected"] else "not_selected", "component": sites["report"]}, "derived_profile": derived_profile, "final_manifest": final_manifest, "receipt_excluded_from_manifest": RECEIPT_NAME, "native_tests": "UNRUN", "profile_note": "Final payload is derived from the exact observed replay and is not the all-byte played profile; native tests UNRUN." if derived_profile else "Historical controls retained for audit-only cold replay; native tests UNRUN."}
        if regions["selected"]:
            receipt["region_optimization"] = {"selected": regions["selected"], "status": "STATIC_SOURCE_CANDIDATE", "component": regions["report"], "source_builder": {"path": "tools/build_current_1180.py", "sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "identity_note": "Exact executed builder bytes. Top-level source_repository_commit is historical observed-profile provenance, not the current integration commit."}}
            receipt.update(candidate_class="STATIC_SOURCE_CANDIDATE", native_activation="HELD", history_precision="UNQUALIFIED", global_library_archive_consumers="NOT_IN_SCOPE")
        if sites["selected"]:
            receipt.update(candidate_class="STATIC_SOURCE_CANDIDATE", native_activation="HELD", history_precision="UNQUALIFIED",
                           global_library_archive_consumers="NOT_IN_SCOPE", implicit_M2EX_runtime_loading="UNCLAIMED")
        with (output / RECEIPT_NAME).open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(receipt, stream, indent=2, sort_keys=True)
            stream.write("\n")
        # Detect unexpected files introduced even during receipt creation.
        verify_file_set(output, expected, receipt_present=True)
        return {"status": "built", "output": str(output), "controls": args.controls, "saved_user_edits": bool(saved), "repairs": repairs["selected"], "terrain": terrain["selected"], "map_components": geography["selected"], "site_repairs": sites["selected"], "site_class": "STATIC_SOURCE_CANDIDATE" if sites["selected"] else "not_selected", **({"region_optimization": regions["selected"], "native_activation": "HELD"} if regions["selected"] else {}), "observed_files": len(specs), "final_payload_files": len(final_manifest), "receipt": RECEIPT_NAME, "native_tests": "UNRUN"}
    except Exception as exc:
        raise BuildError(f"Build failed; partial output retained at {output}: {exc}") from exc


def preflight(specs: list[dict]) -> None:
    for spec in specs:
        require(spec["path"].stat().st_size == spec["source_size"], f"{spec['name']}: source size mismatch")
        transfer(spec)


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[1])
    result.add_argument("--plan", type=Path, help="Default: <repo-root>/profiles/1180-observed/BUILD-INPUTS.json")
    result.add_argument("--donor-backup", type=Path, help="Read-only original donor backup root, only when used by the plan")
    result.add_argument("--reviewed-recovery", type=Path, help="Read-only reviewed recovery root, only when used by the plan")
    result.add_argument("--output-new", help="Explicit nonexistent output folder disjoint from all source roots; omit to verify only")
    result.add_argument("--controls", choices=("portable", "observed"), default="portable", help="Portable derives three controls after exact replay; observed retains historical controls for audit only")
    result.add_argument("--mod-name", default="Deus_Lo_Vult_Ascendance")
    result.add_argument("--saved-user-edits", action="store_true", help="Explicitly select the saved experimental/unplayed copy layer after the exact observed replay")
    result.add_argument("--schema-only", action="store_true", help="Validate only JSON schema/paths/metadata, without opening or resolving any payload")
    result.add_argument("--repair", action="append", choices=SUPPORTED_REPAIRS, default=[], help="Explicit optional repair after exact observed replay; repeat for both repairs. Default selects none; native tests remain UNRUN")
    result.add_argument("--terrain", action="append", choices=SUPPORTED_TERRAIN, default=[], help="Explicit optional Etna/Eryri terrain after observed replay; repeat to compose both once. Default selects none; native tests remain UNRUN")
    result.add_argument("--map-component", action="append", choices=SUPPORTED_MAP_COMPONENTS, default=[], help="Explicit optional Ometepe/Rincon geography, coalesced with host5/terrain from observed bytes. Default off; native/access/history holds remain")
    result.add_argument("--site-repair", action="append", choices=SUPPORTED_SITE_REPAIRS, default=[], help="Optional Pecs239 inert source amendment; output requires observed controls. Portable/native activation held")
    result.add_argument("--region-optimization", choices=SUPPORTED_REGION_OPTIMIZATION, help="Optional Americas-only aggregate; exact repaired terrain/geography receiver required; inert observed output only")
    return result


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    current_meta = args.repo_root / "CURRENT-SOURCE-BASELINE.json"
    if args.plan is None and current_meta.is_file():
        metadata = json.loads(current_meta.read_text(encoding="utf-8"))
        if metadata.get("schema") == "dlva-canonical-authoring-source/1":
            print(json.dumps({"status": "REFUSED_LEGACY_DEFAULT_FOR_CURRENT_AUTHORING",
                "reason": "Use tools/export_current_authoring_source.py for the selected current authoring profile; an explicit historical --plan is required for this legacy replay builder.",
                "writes": 0, "native_activation": False}))
            return 2
    plan_path = args.plan or args.repo_root / "profiles" / "1180-observed" / "BUILD-INPUTS.json"
    try:
        region_policy(args, {"repository": args.repo_root, "original_donor_backup": args.donor_backup, "reviewed_recovery": args.reviewed_recovery})
        if args.output_new:
            site_output_policy(args.site_repair, args.controls, args.output_new, {"repository": args.repo_root, "original_donor_backup": args.donor_backup, "reviewed_recovery": args.reviewed_recovery})
        if args.schema_only:
            require(not args.output_new, "--schema-only cannot be combined with --output-new")
            plan, plan_sha = read_plan(plan_path)
            schema_check(plan, include_saved=args.saved_user_edits)
            _, binding = observed_profile_binding(plan)
            saved_names = list(plan["saved_user_edits"]["files"]) if args.saved_user_edits else []
            _, components = repair_components(plan, args.repair, saved_names)
            _, terrain = terrain_components(plan, args.terrain, args.repair, saved_names)
            _, geography = map_components(plan, args.map_component, args.repair, args.terrain, saved_names)
            _, sites = site_components(plan, args.site_repair, saved_names)
            region_context = region_metadata(plan, args)
            print(json.dumps({"status": "schema-only", **({"region_optimization": ["americas"], "native_activation": "HELD"} if region_context else {}), "files": len(plan["files"]), "observed_target_binding": binding, "repairs": list(components), "terrain": terrain["selected"] if terrain else [], "map_components": geography["selected"] if geography else [], "input_plan_sha256": plan_sha, "writes": 0, "payloads_opened": 0, "site_repairs": sites["selected"] if sites else [], "site_activation": "INERT_OBSERVED_CONTROLS_ONLY" if sites else "not_selected"}, indent=2, sort_keys=True))
            return 0
        provider_arguments = {"repository": args.repo_root, "original_donor_backup": args.donor_backup, "reviewed_recovery": args.reviewed_recovery}
        plan, specs, roots, plan_sha = load_plan(plan_path, provider_arguments)
        _, binding = bind_resolved_specs(plan, specs)
        saved = saved_user_specs(plan, provider_arguments, roots, specs) if args.saved_user_edits else []
        if args.output_new:
            result = build(plan, specs, roots, plan_sha, args, saved)
        else:
            preflight(specs + saved)
            repairs = preflight_repairs(plan, specs, args.repair, [spec["name"] for spec in saved])
            terrain = preflight_terrain(plan, specs, args.terrain, repairs, [spec["name"] for spec in saved])
            geography = preflight_map_components(plan, specs, args.map_component, repairs, terrain, [spec["name"] for spec in saved])
            sites = preflight_site_repairs(plan, specs, args.site_repair, repairs, terrain, geography, saved, roots)
            regions = preflight_region_optimization(plan, specs, args, repairs, terrain, geography, saved)
            result = {"status": "verified-only", **({"region_optimization": regions["selected"], "region_validation": regions["report"], "native_activation": "HELD"} if regions["selected"] else {}), "files": len(specs), "bytes": sum(spec["bytes"] for spec in specs), "observed_target_binding": binding, "saved_user_edit_files": len(saved), "saved_user_edits_status": "experimental_unplayed" if saved else "not_selected", "repairs": repairs["selected"], "repair_validation": repairs["reports"], "terrain": terrain["selected"], "terrain_validation": terrain["report"], "map_components": geography["selected"], "map_component_validation": geography["report"], "site_repairs": sites["selected"], "site_repair_validation": sites["report"], "site_activation": "INERT_OBSERVED_CONTROLS_ONLY" if sites["selected"] else "not_selected", "observed_manifest_sha256": OBSERVED_MANIFEST_SHA256, "input_plan_sha256": plan_sha, "writes": 0, "native_tests": "UNRUN"}
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    except (BuildError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

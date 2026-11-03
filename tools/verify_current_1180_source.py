#!/usr/bin/env python3
"""Offline current-1180 repository-source gate; external inputs stay UNRUN.

Reads the published plan and its explicitly named repository sources only.
It does not resolve/open donor inputs, inventory consumers, create output,
launch controls, or qualify the game/runtime.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
_builder_spec = importlib.util.spec_from_file_location("_current_1180_source_builder", Path(__file__).with_name("build_current_1180.py"))
builder = importlib.util.module_from_spec(_builder_spec)
_builder_spec.loader.exec_module(builder)

PROFILE_DIRECTORY = Path("profiles") / "1180-observed"
OBSERVED_FILE_MAP_SHA256 = "58331d83898bbee3483235a9ec574d7cffbf1a6f2ee523f6a54bb5fc695d0fe7"
OBSERVED_FILE_COUNT = 18694
OBSERVED_BYTE_COUNT = 5994305442


def file_map_projection(plan: dict) -> tuple[dict, str]:
    """Project only exact target names and their observed byte/hash metadata."""
    projection = {name: {"bytes": entry["bytes"], "sha256": entry["sha256"]} for name, entry in plan["files"].items()}
    encoded = json.dumps(projection, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return projection, hashlib.sha256(encoded).hexdigest()


def _repository_spec(repo_root: Path, name: str, entry: dict) -> dict:
    source = entry["source"]
    source_name = builder.relative_name(source["path"], f"{name} repository source")
    try:
        source_path = (repo_root / source_name).resolve(strict=True)
    except OSError as exc:
        raise builder.BuildError(f"{name}: repository source unavailable: {exc}") from exc
    builder.require(builder.within(source_path, repo_root) and source_path.is_file(), f"{name}: repository source escapes root or is not a file")
    source_size = builder.size_value(source["bytes"], f"{name} source bytes")
    builder.require(source_path.stat().st_size == source_size, f"{name}: repository source size mismatch")
    return {"name": name, "path": source_path, "source_size": source_size,
            "source_sha": builder.sha_value(source["sha256"], f"{name} source sha256"),
            "bytes": builder.size_value(entry["bytes"], f"{name} bytes"),
            "sha256": builder.sha_value(entry["sha256"], f"{name} sha256"),
            "edits": builder.parse_edits(entry["recipe"], name) if "recipe" in entry else []}


def verify_repository_sources(repo_root: Path, plan: dict, *, expected_projection_sha256: str,
                              expected_files: int | None = None,
                              expected_bytes: int | None = None) -> dict:
    """Testable finite-source gate; fixture callers supply their own map digest.

    All file/recipe schema checks use the builder contract. Repository inputs
    use the builder's full source and transformed-output hash checks. Every
    other provider remains metadata-only external scope.
    """
    builder.require(isinstance(plan, dict) and plan.get("schema") == builder.PLAN_SCHEMA, f"Expected plan schema {builder.PLAN_SCHEMA}")
    builder.require(plan.get("observed_manifest_sha256") == builder.OBSERVED_MANIFEST_SHA256, "Plan does not identify the frozen current-1180 observed manifest")
    builder.require(isinstance(plan.get("files"), dict) and bool(plan["files"]), "Plan files must be a nonempty object")
    has_saved = "saved_user_edits" in plan
    builder.schema_check(plan, include_saved=has_saved)
    expected_projection_sha256 = builder.sha_value(expected_projection_sha256, "expected file-map sha256")
    builder.require(plan.get("observed_file_map_sha256") == expected_projection_sha256, "Declared observed file-map SHA-256 mismatch")
    projection, actual_projection_sha = file_map_projection(plan)
    builder.require(actual_projection_sha == expected_projection_sha256, "Observed target file-map projection SHA-256 mismatch")
    file_count = len(projection)
    byte_count = sum(entry["bytes"] for entry in projection.values())
    if expected_files is not None:
        builder.require(file_count == expected_files, f"Observed target count mismatch: {file_count} != {expected_files}")
    if expected_bytes is not None:
        builder.require(byte_count == expected_bytes, f"Observed target byte count mismatch: {byte_count} != {expected_bytes}")
    root = builder.existing_root(repo_root, "repository")
    repository_count = repository_bytes = repository_recipes = 0
    external_count = external_bytes = saved_count = saved_repository_count = 0
    external_providers = set()
    layers = [("observed", plan["files"])]
    if has_saved:
        layers.append(("experimental_unplayed", plan["saved_user_edits"]["files"]))
    for layer, files in layers:
        for name, entry in files.items():
            source = entry["source"]
            if layer == "experimental_unplayed":
                saved_count += 1
            if source["provider"] != "repository":
                # Deliberately no Path/resolve/stat/open on external providers.
                external_count += 1
                external_bytes += source["bytes"]
                external_providers.add(source["provider"])
                continue
            spec = _repository_spec(root, name, entry)
            builder.transfer(spec)
            repository_count += 1
            repository_bytes += spec["source_size"]
            repository_recipes += bool(spec["edits"])
            saved_repository_count += layer == "experimental_unplayed"
    return {"status": "PASS_REPOSITORY_SOURCE_GATE", "scope": "repository-source-only",
            "observed_manifest_sha256": builder.OBSERVED_MANIFEST_SHA256,
            "observed_file_map_sha256": actual_projection_sha,
            "observed_target_files": file_count, "observed_target_bytes": byte_count,
            "repository_inputs": {"status": "PASS", "entries_verified": repository_count,
                                  "source_bytes_read": repository_bytes, "byte_edit_recipes_verified": repository_recipes},
            "saved_user_edits": {"status": "experimental_unplayed" if has_saved else "not_present",
                                 "entries": saved_count, "repository_entries_verified": saved_repository_count},
            "external_inputs": {"status": "UNRUN", "entries": external_count,
                                "source_bytes": external_bytes, "providers": sorted(external_providers)},
            "native_runtime_status": "UNRUN", "writes": 0}


def verify_profile(repo_root: Path) -> dict:
    """Production entry point with the immutable current-1180 target binding."""
    plan_path = Path(repo_root) / PROFILE_DIRECTORY / "BUILD-INPUTS.json"
    plan, plan_sha = builder.read_plan(plan_path)
    result = verify_repository_sources(Path(repo_root), plan,
                                      expected_projection_sha256=OBSERVED_FILE_MAP_SHA256,
                                      expected_files=OBSERVED_FILE_COUNT,
                                      expected_bytes=OBSERVED_BYTE_COUNT)
    result["input_plan_sha256"] = plan_sha
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args(argv)
    try:
        print(json.dumps(verify_profile(args.repo_root), indent=2, sort_keys=True))
        return 0
    except (builder.BuildError, OSError) as exc:
        print(f"ERROR: current-1180 repository source gate: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

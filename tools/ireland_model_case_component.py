"""Pinned, optional Ireland model-key case repair; verify-only unless --emit-to is set."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import stat

HERE = Path(__file__).resolve().parent
MANIFEST_SHA256 = "5719014527535587da09a26e1b86323b1197c3c666fc97f8bbc52c3f4c62cf3c"
REPARSE = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)


class Refusal(ValueError):
    pass


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def encoded(value: dict) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode("utf-8")


def plain(path: Path) -> None:
    for item in reversed((path, *path.parents)):
        try:
            info = item.lstat()
        except FileNotFoundError:
            continue
        if item.is_symlink() or getattr(info, "st_file_attributes", 0) & REPARSE:
            raise Refusal("Symlink/reparse input or output is outside this component: " + str(item))


def child(root: Path, name: str) -> Path:
    value = PurePosixPath(name)
    if value.is_absolute() or ":" in name or "\\" in name or any(p in {".", ".."} for p in value.parts):
        raise Refusal("Unsafe relative payload path")
    target = root.joinpath(*value.parts)
    plain(target)
    return target


def load_component(path: Path = HERE / "COMPONENT.json") -> dict:
    plain(path.absolute())
    raw = path.read_bytes()
    if sha(raw) != MANIFEST_SHA256:
        raise Refusal("Component manifest identity mismatch")
    return json.loads(raw)


def check_bytes(raw: bytes, expected: dict, label: str) -> None:
    if len(raw) != expected["bytes"] or sha(raw) != expected["sha256"]:
        raise Refusal(label + " byte/hash identity mismatch")


def record(raw: bytes, model: str) -> tuple[int, bytes]:
    # Only these four explicitly named records are interpreted. This is not a general modeldb parser.
    start_pattern = rb"(?m)^\d+ " + re.escape(model.encode("ascii")) + rb"[ \t]*\r?$"
    starts = list(re.finditer(start_pattern, raw))
    if len(starts) != 1:
        raise Refusal("Missing/duplicate exact model record: " + model)
    tail = re.search(rb"(?m)^16 -0\.090000004[^\r\n]*(?:\r?\n|$)", raw[starts[0].end():])
    if tail is None:
        raise Refusal("Model record tail missing: " + model)
    start = starts[0].start()
    end = starts[0].end() + tail.end()
    return start, raw[start:end]


def bindings(blob: bytes) -> dict[str, tuple[bytes, int]]:
    lines = blob.splitlines(keepends=True)
    found = {}
    offset = 0
    for index, line in enumerate(lines):
        match = re.fullmatch(rb"7 (Ireland|ireland)[ \t]*\r?\n?", line)
        if match and index + 2 < len(lines) and all(b".texture" in x for x in lines[index + 1:index + 3]):
            role = "body" if index + 3 < len(lines) and b".spr" in lines[index + 3] else "weapons"
            if role in found:
                raise Refusal("Duplicate Ireland binding for " + role)
            found[role] = (match[1], offset + match.start(1))
        offset += len(line)
    if set(found) != {"body", "weapons"}:
        raise Refusal("Incomplete Ireland body/weapons binding pair")
    return found


def validate_semantics(raw: bytes, component: dict, repaired: bool) -> None:
    for edit in component["edits"]:
        start, blob = record(raw, edit["model"])
        rows = bindings(blob)
        role = edit["role_to_normalize"]
        expected = b"ireland" if repaired else b"Ireland"
        if rows[role][0] != expected or start + rows[role][1] != edit["offset"]:
            raise Refusal("Pinned model/role/offset mismatch: " + edit["model"])
        other = "weapons" if role == "body" else "body"
        if rows[other][0] != b"ireland":
            raise Refusal("Counterpart faction key changed: " + edit["model"])


def transform_bytes(raw: bytes, component: dict) -> bytes:
    check_bytes(raw, component["input"], "Observed modeldb")
    validate_semantics(raw, component, repaired=False)
    output = bytearray(raw)
    for edit in component["edits"]:
        index = edit["offset"]
        before, after = bytes.fromhex(edit["before_hex"]), bytes.fromhex(edit["after_hex"])
        if len(before) != 1 or len(after) != 1 or raw[index:index + 1] != before:
            raise Refusal("Expected one-byte case token not found")
        output[index:index + 1] = after
    output = bytes(output)
    check_bytes(output, component["output"], "Normalized modeldb")
    validate_semantics(output, component, repaired=True)
    expected_offsets = sorted(edit["offset"] for edit in component["edits"])
    if [i for i, pair in enumerate(zip(raw, output)) if pair[0] != pair[1]] != expected_offsets:
        raise Refusal("Unexpected byte change outside four key initials")
    restored = bytearray(output)
    for edit in component["edits"]:
        restored[edit["offset"]] = bytes.fromhex(edit["before_hex"])[0]
    if bytes(restored) != raw:
        raise Refusal("Exact inverse failed")
    # Complete byte equality outside the four initials also preserves every mesh/texture choice.
    return output


def verify(source_root: Path) -> tuple[dict, bytes]:
    component = load_component()
    root = Path(source_root).absolute()
    plain(root)
    root = root.resolve(strict=True)
    raw = child(root, component["target"]).read_bytes()
    output = transform_bytes(raw, component)
    for name, expected in component["preserved_textures"].items():
        check_bytes(child(root, name).read_bytes(), expected, "Referenced texture " + name)
    return {
        "schema": "dlva-ireland-model-case-result/1", "component_sha256": MANIFEST_SHA256,
        "source_root": str(root), "source": component["input"], "proposed": component["output"],
        "verified_texture_files": len(component["preserved_textures"]),
        "changed_offsets": [row["offset"] for row in component["edits"]],
        "exact_inverse": True, "texture_choices_unchanged": True,
        "native_retest": "UNRUN", "historical_observed_profile_changed": False,
        "mode": "verify-only", "files_written": 0, "passed": True,
    }, output


def emit(source_root: Path, output_root: Path) -> dict:
    source, target = Path(source_root).absolute(), Path(output_root).absolute()
    plain(source)
    plain(target)
    # Resolve dot-segments/ordinary aliases only after rejecting original reparse parents.
    source = source.resolve(strict=True)
    target = target.resolve(strict=False)
    plain(source)
    plain(target)
    if source == target or source in target.parents or target in source.parents:
        raise Refusal("Emission requires a disjoint output directory")
    if target.exists():
        raise Refusal("Emission requires a new output directory; existing data is preserved")
    result, output = verify(source)
    component = load_component()
    target.mkdir(parents=True, exist_ok=False)
    destination = child(target, component["target"])
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("xb") as stream:
        stream.write(output)
    check_bytes(destination.read_bytes(), component["output"], "Emitted modeldb readback")
    result.update(mode="isolated-emission", output_root=str(target), files_written=2,
                  emitted_utc=datetime.now(timezone.utc).isoformat())
    with (target / "COMPONENT-RECEIPT.json").open("xb") as stream:
        stream.write(encoded(result))
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--emit-to", type=Path)
    args = parser.parse_args()
    try:
        result = emit(args.source_root, args.emit_to) if args.emit_to else verify(args.source_root)[0]
    except (OSError, Refusal, KeyError, TypeError, json.JSONDecodeError) as error:
        parser.exit(2, "REFUSED: " + str(error) + "\n")
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

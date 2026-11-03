"""Verify the isolated Ometepe/Rincon component; optionally emit seven new files.

The default is read-only. Output is a map component, never a runnable mod.
Only the bundled r13-source and runtime47 profiles are supported. No receiver
inventory, native launch, source update, or optional optimization is performed.
"""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import sys

NAMES = (
    "map_regions.tga", "map_ground_types.tga", "map_climates.tga",
    "map_heights.hgt", "map_heights.tga", "map_roughness.tga",
)
FILES = frozenset("data/world/maps/base/" + name for name in NAMES)
CROSSWALKS = {"r13-source": "CURRENT-REGION-CROSSWALK.json",
              "runtime47": "RUNTIME-REGION-CROSSWALK.json"}
CONTRACT = (Path(__file__).resolve().parents[1] / "development" / "map-85pct"
            / "components" / "ometepe-rincon-v1.json")


def _need(value, message):
    if not value:
        raise ValueError(message)


def _keys(value, expected, label):
    _need(type(value) is dict and set(value) == set(expected),
          "Unexpected or missing " + label + " fields")


def _unique(pairs):
    result = {}
    for key, value in pairs:
        _need(key not in result, "Duplicate JSON key: " + key)
        result[key] = value
    return result


def _json(raw):
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=_unique,
                      parse_constant=lambda value: (_ for _ in ()).throw(
                          ValueError("Nonfinite JSON value: " + value)))


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _hash(value):
    return type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _edits(description):
    return sorted(description["edits"], key=lambda row: row["offset"])


def _validate_contract(contract):
    _keys(contract, {"schema", "scope", "source_contract_sha256", "files",
                     "crosswalk_patch", "profiles"}, "contract")
    _need(contract["schema"] == "dlva-six-map-component/1"
          and contract["scope"] == "isolated_component_not_a_runnable_mod"
          and _hash(contract["source_contract_sha256"]), "Wrong component contract")
    _keys(contract["files"], FILES, "native file set")
    _keys(contract["profiles"], CROSSWALKS, "receiver profile set")
    patch = contract["crosswalk_patch"]
    _keys(patch, {"stable_id", "region", "rgb", "field", "before", "after"},
          "crosswalk patch")
    _need(patch == {"stable_id": 1254, "region": "Tepan_Milli_province",
                   "rgb": [57, 142, 37], "field": "candidate_tiles",
                   "before": 156, "after": 163}
          and all(type(patch[k]) is int for k in ("stable_id", "before", "after"))
          and type(patch["rgb"]) is list and all(type(v) is int for v in patch["rgb"]),
          "Unapproved crosswalk field operation")
    for relative, description in contract["files"].items():
        _keys(description, {"header", "edits"}, "native description")
        header = description["header"]
        _keys(header, {"format", "width", "height"}, "native header")
        kind = "hgt_float32" if relative.endswith(".hgt") else "tga24"
        _need(header["format"] == kind and all(type(header[k]) is int
              and header[k] > 0 for k in ("width", "height")), "Invalid dimensions/format")
        start, sample = (8, 4) if kind == "hgt_float32" else (18, 3)
        length = start + sample * header["width"] * header["height"]
        _need(type(description["edits"]) is list and description["edits"], "Empty edit ledger")
        for edit in description["edits"]:
            _keys(edit, {"offset", "before", "after"}, "edit")
            _need(type(edit["offset"]) is int, "Invalid edit offset")
            for key in ("before", "after"):
                _need(type(edit[key]) is str and re.fullmatch(r"(?:[0-9a-f]{2})+", edit[key]),
                      "Invalid edit hex")
            _need(len(edit["before"]) == len(edit["after"]) == 2 * sample,
                  "Length-changing or non-sample edit")
            _need(edit["before"] != edit["after"], "No-op edit")
        end = start
        for edit in _edits(description):
            off = edit["offset"]
            _need(start <= off and (off-start) % sample == 0 and off >= end
                  and off+sample <= length, "Overlapping, unaligned or out-of-bounds edit")
            end = off + sample
        for profile in contract["profiles"].values():
            _keys(profile, {"files", "crosswalk"}, "profile")
            _keys(profile["files"], FILES, "profile native file set")
            expected = profile["files"][relative]
            _keys(expected, {"bytes", "source_sha256", "postimage_sha256"}, "file identity")
            _need(type(expected["bytes"]) is int and expected["bytes"] == length
                  and _hash(expected["source_sha256"]) and _hash(expected["postimage_sha256"]),
                  "Invalid native identity")
    for name, profile in contract["profiles"].items():
        expected = profile["crosswalk"]
        _keys(expected, {"path", "bytes", "source_sha256", "postimage_sha256"}, "crosswalk identity")
        _need(expected["path"] == CROSSWALKS[name] and type(expected["bytes"]) is int
              and expected["bytes"] > 0 and _hash(expected["source_sha256"])
              and _hash(expected["postimage_sha256"]), "Invalid crosswalk identity/path")


def load_contract():
    contract = _json(CONTRACT.read_bytes())
    _validate_contract(contract)
    return contract


def _input(root, relative):
    path = root / relative
    _need(path.resolve().is_relative_to(root) and path.is_file(),
          "Missing or escaping input: " + relative)
    return path


def _identity(value):
    return value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns


def _native_header(stream, description):
    expected = description["header"]
    if expected["format"] == "hgt_float32":
        raw = stream.read(8)
        _need(len(raw) == 8 and struct.unpack("<II", raw)
              == (expected["width"], expected["height"]), "Wrong HGT dimensions")
    else:
        raw = stream.read(18)
        _need(len(raw) == 18 and raw[:3] == bytes([0, 0, 2])
              and raw[16:18] == bytes([24, 0])
              and struct.unpack_from("<HH", raw, 12)
              == (expected["width"], expected["height"]), "Wrong TGA encoding/dimensions")
    stream.seek(0)


def _stream_file(path, description, expected, destination=None):
    """Hash a bounded hypothetical edit and inverse; optionally write a new file."""
    source_hash, post_hash, inverse_hash = (hashlib.sha256() for _ in range(3))
    writer = None
    try:
        with path.open("rb") as stream:
            before_stat = os.fstat(stream.fileno())
            _need(before_stat.st_size == expected["bytes"], "Input size differs: " + path.name)
            _native_header(stream, description)
            if destination is not None:
                writer = destination.open("xb")

            def unchanged(count):
                while count:
                    raw = stream.read(min(count, 1024*1024))
                    _need(raw, "Short native input")
                    for digest in (source_hash, post_hash, inverse_hash):
                        digest.update(raw)
                    if writer is not None:
                        writer.write(raw)
                    count -= len(raw)

            position = 0
            for edit in _edits(description):
                off = edit["offset"]
                before, after = bytes.fromhex(edit["before"]), bytes.fromhex(edit["after"])
                unchanged(off-position)
                actual = stream.read(len(before))
                _need(actual == before, "Damaged edit preimage: " + path.name + ":" + str(off))
                source_hash.update(actual)
                post_hash.update(after)
                restored = bytearray(after)
                _need(bytes(restored) == after, "Inverse postimage differs")
                restored[:] = before
                _need(bytes(restored) == actual, "Inverse preimage differs")
                inverse_hash.update(restored)
                if writer is not None:
                    writer.write(after)
                position = off + len(before)
            unchanged(before_stat.st_size-position)
            _need(not stream.read(1), "Native input grew")
            _need(_identity(before_stat) == _identity(os.fstat(stream.fileno())),
                  "Native input changed during read")
        _need(_identity(before_stat) == _identity(path.stat()), "Native path changed during read")
        _need(source_hash.hexdigest() == expected["source_sha256"], "Source hash differs: " + path.name)
        _need(post_hash.hexdigest() == expected["postimage_sha256"], "Composed hash differs: " + path.name)
        _need(inverse_hash.hexdigest() == expected["source_sha256"], "Inverse hash differs: " + path.name)
        return {"bytes": expected["bytes"], "source_sha256": source_hash.hexdigest(),
                "postimage_sha256": post_hash.hexdigest(), "inverse_sha256": inverse_hash.hexdigest()}
    finally:
        if writer is not None:
            writer.close()


def _ws(text, pos):
    while pos < len(text) and text[pos] in " \t\r\n":
        pos += 1
    return pos


def _field_span(text, start, field, decoder):
    """Locate one direct object member; nested keys and Unicode stay untouched."""
    pos = _ws(text, start+1)
    while text[pos] != "}":
        key, pos = decoder.raw_decode(text, pos)
        pos = _ws(text, pos)
        _need(text[pos] == ":", "Invalid JSON object separator")
        value_start = _ws(text, pos+1)
        _, value_end = decoder.raw_decode(text, value_start)
        if key == field:
            return value_start, value_end
        pos = _ws(text, value_end)
        if text[pos] == "}":
            break
        _need(text[pos] == ",", "Invalid JSON object delimiter")
        pos = _ws(text, pos+1)
    raise ValueError("Missing crosswalk field")


def _patch_crosswalk(raw, patch):
    original = _json(raw)
    _need(type(original) is list and all(type(row) is dict for row in original), "CW must be an array of objects")
    matches = [i for i, row in enumerate(original) if row.get("index") == patch["stable_id"]]
    _need(len(matches) == 1, "Missing or duplicate CW carrier")
    index = matches[0]
    row = original[index]
    _need(row.get("region") == patch["region"] and row.get("rgb") == patch["rgb"]
          and type(row.get(patch["field"])) is int and row[patch["field"]] == patch["before"],
          "CW field precondition differs")
    bom = 3 if raw.startswith(b"\xef\xbb\xbf") else 0
    text = raw[bom:].decode("utf-8")
    decoder = json.JSONDecoder(object_pairs_hook=_unique)
    pos = _ws(text, 0)
    _need(text[pos] == "[", "Invalid CW array")
    pos = _ws(text, pos+1)
    for number in range(len(original)):
        start = pos
        _, end = decoder.raw_decode(text, start)
        if number == index:
            a, b = _field_span(text, start, patch["field"], decoder)
            _need(text[a:b] == str(patch["before"]), "Unexpected CW numeric encoding")
            byte_a = bom + len(text[:a].encode("utf-8"))
            byte_b = bom + len(text[:b].encode("utf-8"))
            result = raw[:byte_a] + str(patch["after"]).encode("ascii") + raw[byte_b:]
            wanted = copy.deepcopy(original)
            wanted[index][patch["field"]] = patch["after"]
            _need(_json(result) == wanted, "CW edit changed unrelated fields")
            restored = result[:byte_a] + raw[byte_a:byte_b] + result[byte_a+len(str(patch["after"])):]
            _need(restored == raw, "CW inverse differs")
            return result
        pos = _ws(text, end)
        _need(text[pos] == ",", "Invalid CW element delimiter")
        pos = _ws(text, pos+1)
    raise ValueError("CW carrier span not found")


def _crosswalk(path, expected, patch):
    before = path.stat()
    raw = path.read_bytes()
    _need(_identity(before) == _identity(path.stat()), "CW changed during read")
    _need(len(raw) == expected["bytes"] and _digest(raw) == expected["source_sha256"], "CW source identity differs")
    result = _patch_crosswalk(raw, patch)
    _need(len(result) == expected["bytes"] and _digest(result) == expected["postimage_sha256"], "CW postimage identity differs")
    return result, {"bytes": len(raw), "source_sha256": _digest(raw),
                    "postimage_sha256": _digest(result), "inverse_sha256": _digest(raw)}


def _output_path(source, output):
    if output is None:
        return None
    output = Path(output).resolve()
    _need(not output.is_relative_to(source) and not source.is_relative_to(output),
          "Output must be disjoint from the receiver and its ancestors")
    _need(not os.path.lexists(output), "Output must be new and nonexistent")
    _need(output.parent.is_dir(), "Output parent must already exist")
    return output


def _run(source, profile, contract, output_new=None):
    """Internal contract injection supports tiny synthetic regression fixtures."""
    _validate_contract(contract)
    _need(profile in CROSSWALKS, "Unsupported receiver profile")
    source = Path(source).resolve()
    _need(source.is_dir(), "Receiver root must exist")
    output = _output_path(source, output_new)
    selected = contract["profiles"][profile]
    report = {"schema": "dlva-six-map-component-result/1", "status": "PASS",
              "profile": profile, "mode": "verify-only", "runnable_mod": False,
              "native_runtime_tested": False, "files": {}}
    # Every selected input is fully validated before creating an output directory.
    for relative in sorted(FILES):
        report["files"][relative] = _stream_file(_input(source, relative),
            contract["files"][relative], selected["files"][relative])
    cw = selected["crosswalk"]
    _, report["files"][cw["path"]] = _crosswalk(_input(source, cw["path"]), cw, contract["crosswalk_patch"])
    if output is None:
        return report
    # Failures after exclusive creation deliberately retain partial output for
    # inspection. It receives no PASS report and cannot be reused by this tool.
    output.mkdir()
    for relative in sorted(FILES):
        target = output / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        _stream_file(_input(source, relative), contract["files"][relative],
                     selected["files"][relative], target)
    raw, _ = _crosswalk(_input(source, cw["path"]), cw, contract["crosswalk_patch"])
    with (output / cw["path"]).open("xb") as stream:
        stream.write(raw)
    expected_files = FILES | {cw["path"]}
    _need({p.relative_to(output).as_posix() for p in output.rglob("*") if p.is_file()}
          == expected_files, "Unexpected output files")
    actual_files = {}
    for relative in sorted(expected_files):
        expected = report["files"][relative]
        path = output / relative
        with path.open("rb") as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        size = path.stat().st_size
        _need(size == expected["bytes"] and actual == expected["postimage_sha256"],
              "Output readback differs: " + relative)
        actual_files[relative] = {"bytes": size, "sha256": actual}
    report["mode"] = "materialized-isolated-component"
    report["output_new"] = str(output)
    report["actual_output_readback"] = actual_files
    return report


def run(source, profile, output_new=None):
    """Use only the bundled two-profile contract; receivers are never modified."""
    return _run(source, profile, load_contract(), output_new)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="Existing pinned receiver root (read-only)")
    parser.add_argument("--profile", choices=tuple(CROSSWALKS), required=True)
    parser.add_argument("--output-new", type=Path,
                        help="New disjoint directory; emits seven component files. Failed partial outputs are retained and cannot be reused")
    args = parser.parse_args()
    try:
        result = run(args.source, args.profile, args.output_new)
    except (OSError, ValueError, KeyError, IndexError, struct.error) as error:
        print(json.dumps({"status": "FAIL", "error": str(error), "runnable_mod": False}), file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

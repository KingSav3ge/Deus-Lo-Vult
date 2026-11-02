"""Replay only the three frozen R8->R9 capital-order scenarios; dry-run by default.

This is not a complete candidate builder or a game launcher. Parent evidence and
source105 native pins remain historical. No source tree is modified.
"""
from __future__ import annotations
from collections import Counter
from pathlib import Path, PurePosixPath
import argparse
import json
import hashlib
import os
import re
import stat
import sys

CONTRACT_NAME = "CAPITAL-ORDER-1180-V1.json"
CONTRACT_SHA256 = "d61940a47b8df8360c9667266bcd77f84ff35260d29b066f80a9e818141292dd"
PARENT_MANIFEST_SHA256 = "d17fa8c016da9c4f0616c450527d99cf52f4ad20e6d1d0f132b48e41e8d28fcd"
RESULT_MANIFEST_SHA256 = "0c71020d949f4a769cbb376ee664ba55fc3cf2cd11e55b62228b267830c581dd"
SCENE_PATHS = {
    "editing": "data/world/maps/campaign/Ascendance_Editing/descr_strat.txt",
    "raw": "raw-source-overlay-reference/files/data/world/maps/campaign/imperial_campaign/descr_strat.txt",
    "corrected": "runtime-overlay/files/data/world/maps/campaign/imperial_campaign/descr_strat.txt",
}
OPERATIONS = (
    ("byzantium", "Skopje_Province", "Constantinople_Province", 286, 284),
    ("sicily", "Reggio_Province", "Palermo_Province", 140, 133),
)

def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def faction_span(data: bytes, faction: str) -> tuple[int, int]:
    headers = list(re.finditer(rb"(?m)^faction[\t ]+([A-Za-z0-9_]+)[\t ]*,[^\r\n]*", data))
    matches = [i for i, h in enumerate(headers) if h[1].decode("ascii") == faction]
    if len(matches) != 1:
        raise ValueError("Faction must occur exactly once: " + faction)
    i = matches[0]
    return headers[i].start(), headers[i + 1].start() if i + 1 < len(headers) else len(data)


def closing_brace(data: bytes, start: int) -> int:
    depth = 0
    quoted = False
    comment = False
    escaped = False
    for i in range(start, len(data)):
        c = data[i]
        if comment:
            if c in (10, 13):
                comment = False
            continue
        if quoted:
            if escaped:
                escaped = False
            elif c == 92:
                escaped = True
            elif c == 34:
                quoted = False
            continue
        if c == 59:
            comment = True
        elif c == 34:
            quoted = True
        elif c == 123:
            depth += 1
        elif c == 125:
            depth -= 1
            if depth == 0:
                return i + 1
            if depth < 0:
                break
    raise ValueError("Unclosed settlement block")


def block_spans(section: bytes) -> list[tuple[str, int, int]]:
    out = []
    for m in re.finditer(rb"(?m)^[\t ]*settlement[\t ]*\r?\n[\t ]*\{", section):
        start = m.start()
        end = closing_brace(section, section.index(b"{", m.start(), m.end()))
        regions = re.findall(rb"(?m)^[\t ]*region[\t ]+(\S+)[\t ]*\r?$", section[start:end])
        if len(regions) != 1:
            raise ValueError("Settlement needs exactly one region")
        out.append((regions[0].decode("ascii"), start, end))
    if len({x[0] for x in out}) != len(out):
        raise ValueError("Duplicate region inside faction")
    return out


def permute_section(section: bytes, wanted: list[str]) -> bytes:
    spans = block_spans(section)
    existing = [r for r, _, _ in spans]
    if Counter(existing) != Counter(wanted) or len(set(wanted)) != len(wanted):
        raise ValueError("Permutation cannot add, drop, or duplicate a region")
    blocks = {r: section[a:b] for r, a, b in spans}
    parts = []
    offset = 0
    for (_, a, b), region in zip(spans, wanted, strict=True):
        parts.extend((section[offset:a], blocks[region]))
        offset = b
    parts.append(section[offset:])
    return b"".join(parts)


def transform(data: bytes) -> tuple[bytes, list[dict]]:
    result = data
    ledger = []
    for faction, expected_first, target, old_id, new_id in OPERATIONS:
        a, b = faction_span(result, faction)
        section = result[a:b]
        spans = block_spans(section)
        order = [r for r, _, _ in spans]
        if not order or order[0] != expected_first or order.count(target) != 1:
            raise ValueError("Capital-order precondition failed for " + faction)
        wanted = [target] + [r for r in order if r != target]
        changed = permute_section(section, wanted)
        after_spans = block_spans(changed)
        before_blocks = {r: sha(section[x:y]) for r, x, y in spans}
        after_blocks = {r: sha(changed[x:y]) for r, x, y in after_spans}
        assert before_blocks == after_blocks
        assert len(section) == len(changed)
        # Removing every complete settlement block leaves the same faction bytes.
        def skeleton(s, entries):
            chunks = []; pos = 0
            for _, x, y in entries:
                chunks.append(s[pos:x]); pos = y
            chunks.append(s[pos:]); return chunks
        assert skeleton(section, spans) == skeleton(changed, after_spans)
        ledger.append({
            "faction_id": faction, "old_first_region_id": old_id, "new_first_region_id": new_id,
            "before_order": order, "after_order": wanted,
            "before_faction_sha256": sha(section), "after_faction_sha256": sha(changed),
            "block_sha256_by_region": before_blocks,
            "nonsettlement_gap_sha256": [sha(x) for x in skeleton(section, spans)],
            "whole_faction_span_bytes": len(section),
            "operation": "Stable move-to-front of full existing settlement block; nonsettlement gaps remain byte-exact at their ordinal positions.",
        })
        result = result[:a] + changed + result[b:]
    return result, ledger


def inverse(data: bytes, ledger: list[dict]) -> bytes:
    result = data
    for entry in reversed(ledger):
        a, b = faction_span(result, entry["faction_id"])
        section = result[a:b]
        if sha(section) != entry["after_faction_sha256"]:
            raise ValueError("Inverse requires exact proposed faction bytes")
        restored = permute_section(section, entry["before_order"])
        if sha(restored) != entry["before_faction_sha256"]:
            raise ValueError("Inverse did not reproduce original faction")
        result = result[:a] + restored + result[b:]
    return result


def line_ending_counts(data: bytes) -> dict:
    return {"CRLF": data.count(b"\r\n"), "bare_LF": data.count(b"\n") - data.count(b"\r\n"), "bare_CR": data.count(b"\r") - data.count(b"\r\n")}


def absolute_path(path: Path) -> Path:
    return Path(os.path.abspath(os.fspath(path)))


def is_linklike(info) -> bool:
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & 0x400)


def refuse_links(path: Path) -> None:
    """Inspect named paths/ancestors only; no tree or consumer scan."""
    path = absolute_path(path)
    for part in reversed([path, *path.parents]):
        if os.path.lexists(part):
            info = part.lstat()
            if is_linklike(info):
                raise ValueError("Link/reparse path is not permitted: " + str(part))
            if stat.S_ISREG(info.st_mode) and info.st_nlink != 1:
                raise ValueError("Hardlinked input is not permitted: " + str(part))


def validate_relative_path(value: str) -> None:
    if not isinstance(value, str) or "\\" in value:
        raise ValueError("Invalid scene path")
    path = PurePosixPath(value)
    if path.is_absolute() or any(part in {".", ".."} for part in path.parts) or path.as_posix() != value:
        raise ValueError("Scene path must be normalized and relative")


def validate_contract(contract: dict) -> None:
    if not isinstance(contract, dict) or contract.get("schema_version") != 1:
        raise ValueError("Unsupported contract")
    if contract.get("parent_manifest_sha256") != PARENT_MANIFEST_SHA256:
        raise ValueError("Contract parent pin differs")
    files = contract.get("files")
    if not isinstance(files, dict) or set(files) != set(SCENE_PATHS):
        raise ValueError("Contract must contain exactly the three named profiles")
    for profile, relative in SCENE_PATHS.items():
        item = files[profile]
        validate_relative_path(item.get("parent_relative_path"))
        if item["parent_relative_path"] != relative:
            raise ValueError("Profile path is outside the three-file allowlist")
        if not isinstance(item.get("bytes"), int) or item["bytes"] <= 0:
            raise ValueError("Invalid profile byte count")
        for field in ("before_sha256", "after_sha256"):
            if not isinstance(item.get(field), str) or re.fullmatch("[0-9a-f]{64}", item[field]) is None:
                raise ValueError("Invalid profile digest")
        operations = item.get("operations", [])
        expected = [(f, old, new) for f, _, _, old, new in OPERATIONS]
        if [(x.get("faction_id"), x.get("old_first_region_id"), x.get("new_first_region_id")) for x in operations] != expected:
            raise ValueError("Capital operation scope differs")


def load_contract(path: Path | None = None) -> dict:
    path = path or Path(__file__).resolve().with_name(CONTRACT_NAME)
    refuse_links(path)
    data = path.read_bytes()
    if sha(data) != CONTRACT_SHA256:
        raise ValueError("Frozen capital-order contract differs")
    contract = json.loads(data)
    validate_contract(contract)
    return contract


def validate_roots(parent_root: Path, output_root: Path | None) -> tuple[Path, Path | None]:
    parent = absolute_path(parent_root)
    refuse_links(parent)
    if not parent.is_dir():
        raise ValueError("Parent root is not an existing directory")
    parent = parent.resolve(strict=True)
    if output_root is None:
        return parent, None
    output = absolute_path(output_root)
    refuse_links(output)
    output = output.resolve(strict=False)
    if output == parent or output.is_relative_to(parent) or parent.is_relative_to(output):
        raise ValueError("Input and output roots must not overlap")
    if os.path.lexists(output):
        raise ValueError("Output root already exists; inspect it instead of overwriting")
    if not output.parent.is_dir():
        raise ValueError("Output parent must already exist")
    return parent, output


def read_pinned(path: Path, expected_sha: str, expected_size: int | None = None) -> bytes:
    refuse_links(path)
    if not path.is_file():
        raise ValueError("Missing regular input file: " + str(path))
    data = path.read_bytes()
    if sha(data) != expected_sha or (expected_size is not None and len(data) != expected_size):
        raise ValueError("Frozen input differs: " + str(path))
    return data


def prepare(parent: Path, contract: dict) -> tuple[dict[str, bytes], dict]:
    """Validate every input before deriving any output, then verify every result."""
    read_pinned(parent / "CANDIDATE-MANIFEST.json", PARENT_MANIFEST_SHA256)
    originals = {
        profile: read_pinned(parent / relative, contract["files"][profile]["before_sha256"], contract["files"][profile]["bytes"])
        for profile, relative in SCENE_PATHS.items()
    }
    outputs = {}
    profiles = {}
    for profile in SCENE_PATHS:
        item = contract["files"][profile]
        original = originals[profile]
        result, ledger = transform(original)
        if ledger != item["operations"] or sha(result) != item["after_sha256"] or len(result) != item["bytes"]:
            raise ValueError("Derived profile differs from frozen contract: " + profile)
        if inverse(result, ledger) != original:
            raise ValueError("Exact inverse failed: " + profile)
        outputs[profile] = result
        profiles[profile] = {
            "relative_path": SCENE_PATHS[profile], "bytes": len(result),
            "before_sha256": sha(original), "after_sha256": sha(result),
            "exact_inverse": True,
        }
    if re.sub(rb"(?m)^[\t ]*dead_until_resurrected[\t ]*\r?\n", b"", outputs["corrected"]) != outputs["raw"]:
        raise ValueError("Raw/corrected reserve relationship differs")
    receipt = {
        "schema_version": 1, "status": "PASS_THREE_SCENARIO_CAPITAL_ORDER_REPLAY",
        "contract_sha256": CONTRACT_SHA256, "parent_manifest_sha256": PARENT_MANIFEST_SHA256,
        "frozen_result_manifest_reference_sha256": RESULT_MANIFEST_SHA256,
        "profiles": profiles, "validated_profiles": 3, "exact_inverse_profiles": 3,
        "source105_evidence_role": "Unmodified historical parent evidence; this patch changes only current scenario ordering.",
        "complete_candidate_assembled": False, "editor_or_native_run": False,
    }
    return outputs, receipt


def replay(parent_root: Path, output_root: Path | None = None, contract_path: Path | None = None) -> dict:
    contract = load_contract(contract_path)
    parent, output = validate_roots(parent_root, output_root)
    outputs, receipt = prepare(parent, contract)
    # Recheck all named source pins immediately before any optional writes.
    read_pinned(parent / "CANDIDATE-MANIFEST.json", PARENT_MANIFEST_SHA256)
    for profile, relative in SCENE_PATHS.items():
        item = contract["files"][profile]
        read_pinned(parent / relative, item["before_sha256"], item["bytes"])
    if output is not None:
        # All roots, inputs, transformations, inverses and result hashes passed.
        # Exclusive creation refuses races with another normal writer. On an I/O
        # failure, preserve partial output; never delete or claim success.
        refuse_links(output.parent)
        output.mkdir(exist_ok=False)
        for profile, relative in SCENE_PATHS.items():
            destination = output / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            refuse_links(destination.parent)
            with destination.open("xb") as stream:
                stream.write(outputs[profile])
        for profile, relative in SCENE_PATHS.items():
            read_pinned(output / relative, contract["files"][profile]["after_sha256"], contract["files"][profile]["bytes"])
        actual = {x.relative_to(output).as_posix() for x in output.rglob("*") if x.is_file()}
        if actual != set(SCENE_PATHS.values()):
            raise ValueError("Output contains files beyond the three-profile allowlist")
    receipt["output_written"] = output is not None
    receipt["output_file_count"] = 3 if output is not None else 0
    return receipt


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent-root", required=True, type=Path, help="Existing exact frozen R8 trial; never modified")
    parser.add_argument("--output-root", type=Path, help="Optional NEW output directory for only the three derived scenes; omit for no-write validation")
    args = parser.parse_args(argv)
    try:
        receipt = replay(args.parent_root, args.output_root)
    except (OSError, ValueError, AssertionError, KeyError, TypeError) as exc:
        print(json.dumps({"status": "REJECTED", "error": str(exc)}, sort_keys=True), file=sys.stderr)
        return 2
    print(json.dumps(receipt, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

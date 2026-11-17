#!/usr/bin/env python3
"""Read-only Source70 selector/declaration contract; no engine or roster admission."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

CONTRACT_SHA256 = "c6767b5ba9e561149ee71bccc3256090594a42d9d30acb820783ffe3a3a7f7da"
CONTRACT_RELATIVE = "validation/selectable-factions-source70-v1/contract.json"
TOKEN = r"[A-Za-z][A-Za-z0-9_]*"
SECTIONS = ("playable", "unlockable", "nonplayable")


class ContractError(ValueError):
    def __init__(self, code: str, detail: str):
        super().__init__(detail)
        self.code = code


def fail(code: str, detail: str) -> None:
    raise ContractError(code, detail)


def pin(raw: bytes) -> dict:
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def active_lines(raw: bytes, role: str) -> list[tuple[int, str]]:
    if raw.startswith(b"version https://git-lfs.github.com/spec/v1"):
        fail("LFS_POINTER", role + " is a pointer, not the selected body")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        fail("ENCODING", role + " is not supported UTF-8 source text")
    if "\x00" in text or text.startswith("\ufeff"):
        fail("ENCODING", role + " has NULs or an unsupported BOM")
    return [(i, line.split(";", 1)[0].strip())
            for i, line in enumerate(text.splitlines(), 1)
            if line.split(";", 1)[0].strip()]


def declarations(raw: bytes) -> list[dict]:
    rows: list[dict] = []
    seen: set[str] = set()
    current = None
    for number, line in active_lines(raw, "descriptor"):
        if re.match(r"^faction\b", line):
            match = re.fullmatch(
                r"faction\s+(" + TOKEN + r")(?:\s*,\s*(spawned_on_event|"
                r"(?:shadowing|spawned_by|spawns_on_revolt)\s+" + TOKEN + r"))?", line)
            if not match:
                fail("DECLARATION_SYNTAX", f"Malformed faction declaration at line {number}")
            token = match[1]
            if token in seen:
                fail("DUPLICATE_DECLARATION", f"Duplicate native declaration {token} at line {number}")
            seen.add(token)
            qualifier = match[2].split() if match[2] else []
            current = {"token": token, "line": number,
                       "spawned_on_event": qualifier == ["spawned_on_event"],
                       "qualifier": qualifier[0] if qualifier else None,
                       "reference_token": qualifier[1] if len(qualifier) == 2 else None,
                       "special_faction_type": None}
            rows.append(current)
        elif re.match(r"^special_faction_type\b", line):
            match = re.fullmatch(r"special_faction_type\s+(" + TOKEN + r")", line)
            if current is None or not match:
                fail("SPECIAL_TYPE_SYNTAX", f"Unbound or malformed special type at line {number}")
            if current["special_faction_type"] is not None:
                fail("DUPLICATE_SPECIAL_TYPE", f"Repeated special type at line {number}")
            current["special_faction_type"] = match[1]
    if not rows:
        fail("NO_DECLARATIONS", "No active native faction declarations")
    return rows


def selectors(raw: bytes, campaign: str) -> dict[str, list[dict]]:
    lines = active_lines(raw, "scene")
    if not lines or lines[0][1] != "campaign " + campaign:
        fail("CAMPAIGN_HEADER", "Expected the exact campaign header before selector sections")
    cursor = 1
    result = {}
    for section in SECTIONS:
        if cursor >= len(lines) or lines[cursor][1] != section:
            fail("SELECTOR_STRUCTURE", f"Expected exactly one ordered {section} section")
        cursor += 1
        rows = []
        while cursor < len(lines) and lines[cursor][1] != "end":
            number, token = lines[cursor]
            if token in SECTIONS or not re.fullmatch(TOKEN, token):
                fail("SELECTOR_SYNTAX", f"Invalid selector entry at line {number}")
            rows.append({"token": token, "line": number})
            cursor += 1
        if cursor == len(lines):
            fail("SELECTOR_STRUCTURE", f"Missing end for {section}")
        result[section] = rows
        cursor += 1
    if cursor >= len(lines) or not lines[cursor][1].startswith("start_date "):
        fail("SELECTOR_STRUCTURE", "Expected start_date immediately after the three selector sections")
    return result


def load_contract(raw: bytes) -> dict:
    # This separately versioned contract is not silently repinned with a new roster.
    if hashlib.sha256(raw).hexdigest() != CONTRACT_SHA256:
        fail("CONTRACT_PIN", "Unreviewed selectable/native contract bytes")
    return json.loads(raw)


def validate(descriptor: bytes, scene: bytes, contract_raw: bytes) -> dict:
    contract = load_contract(contract_raw)
    declared = declarations(descriptor)
    selected = selectors(scene, contract["campaign"])
    native = [row["token"] for row in declared]
    section_tokens = {s: [row["token"] for row in selected[s]] for s in SECTIONS}
    all_tokens = [token for s in SECTIONS for token in section_tokens[s]]
    reserve = contract["reserved_identity"]
    public, engine = reserve["public_actor"], reserve["native_token"]

    if public in native or public in all_tokens:
        fail("PUBLIC_ID_IN_NATIVE", "Public independents cannot substitute for literal native slave")
    if engine not in native:
        fail("RESERVED_DECLARATION", "The baseline requires the literal native slave declaration")
    special = [(row["token"], row["special_faction_type"]) for row in declared
               if row["special_faction_type"] == reserve["special_faction_type"]]
    if special != [(engine, reserve["special_faction_type"])]:
        fail("RESERVED_SPECIAL_TYPE", "Exactly native slave must carry slave_faction")
    if engine in section_tokens["playable"] or engine in section_tokens["unlockable"]:
        fail("RESERVED_SELECTABLE", "The reserved native slot is not a player candidate")

    duplicates = sorted(token for token, count in Counter(all_tokens).items() if count != 1)
    if duplicates:
        fail("DUPLICATE_SELECTOR", "Repeated selector tokens across or within sections: " + ", ".join(duplicates))
    unknown = sorted(set(all_tokens) - set(native))
    if unknown:
        fail("UNDECLARED_SELECTOR", "Exact selector tokens lack native declarations: " + ", ".join(unknown))
    omitted = sorted(set(native) - set(all_tokens))
    if omitted:
        fail("UNCLASSIFIED_DECLARATION", "Native declarations absent from the selector partition: " + ", ".join(omitted))
    if native != contract["expected_native_declarations"]:
        fail("DECLARATION_BASELINE", "Native declarations/order differ from the reviewed Source70 contract")
    declaration_references = [
        {"source_token": row["token"], "field": row["qualifier"],
         "target_token": row["reference_token"], "line": row["line"]}
        for row in declared if row["reference_token"] is not None]
    for reference in declaration_references:
        if reference["target_token"] not in native:
            fail("UNDECLARED_HEADER_REFERENCE",
                 "Undeclared exact faction operand in declaration qualifier: " + reference["target_token"])
    for section in SECTIONS:
        if section_tokens[section] != contract["expected_selector_sections"][section]:
            fail("SELECTOR_BASELINE", f"The {section} identities/order differ from reviewed Source70")

    actual_pins = {"descr_sm_factions.txt": pin(descriptor), "descr_strat.txt": pin(scene)}
    return {
        "status": "SELECTABLE_NATIVE_CONTRACT_VALID_SOURCE_ONLY",
        "baseline_commit": contract["baseline_commit"],
        "baseline_source_epoch": contract["source_epoch"],
        "public_faction_epoch": contract["public_faction_epoch"],
        "input_identity": ("EXACT_SOURCE70_FIXTURE" if actual_pins == contract["fixture_pins"]
                           else "SELECTOR_COMPATIBLE_OTHER_BYTES_FULL_SOURCE_NOT_VALIDATED"),
        "input_pins": actual_pins,
        "native_declarations": len(native),
        "declaration_header_references": declaration_references,
        "selector_counts": {s: len(selected[s]) for s in SECTIONS},
        "selector_references": selected,
        "reserved_identity": reserve,
        "limits": {
            "aliases_or_casefolding_applied": False,
            "public_caption_provider_checked": False,
            "campaign_body_or_ownership_validated": False,
            "political_roster_redesigned": False,
            "full_source_accepted": False,
            "engine_or_gameplay_qualified": False,
            "installed_build_changed": False,
        },
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--descriptor", type=Path, required=True,
                        help="Explicit selected native descr_sm_factions.txt; no root-data fallback")
    parser.add_argument("--scene", type=Path, required=True,
                        help="Explicit selected campaign descr_strat.txt")
    parser.add_argument("--contract", type=Path,
                        default=Path(__file__).resolve().parents[1] / CONTRACT_RELATIVE)
    args = parser.parse_args(argv)
    try:
        report = validate(args.descriptor.read_bytes(), args.scene.read_bytes(), args.contract.read_bytes())
    except ContractError as exc:
        report = {"status": "REFUSED", "code": exc.code, "detail": str(exc)}
        code = 2
    except OSError as exc:
        report = {"status": "REFUSED", "code": "INPUT_IO", "detail": str(exc)}
        code = 2
    else:
        code = 0
    print(json.dumps(report, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())

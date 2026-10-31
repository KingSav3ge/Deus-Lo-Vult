#!/usr/bin/env python3
"""Inspect pinned campaign donors and stage bounded, non-installing feature packets.

This is a lexical source tool, not the M2TW parser or a runtime compatibility test.
It never writes donors, canonical data, installed games, or an existing output.
"""
from __future__ import annotations

import argparse
import base64
import codecs
import collections
import csv
import difflib
import gzip
import hashlib
import io
import json
import re
from pathlib import Path


class PortError(ValueError):
    pass


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def active_code(line: str) -> str:
    """Strip native semicolon comments, preserving quoted semicolons/escapes."""
    quote = None
    escaped = False
    for i, char in enumerate(line):
        if escaped:
            escaped = False
        elif char == "\\" and quote:
            escaped = True
        elif char in ('"', "'"):
            if quote == char:
                quote = None
            elif quote is None:
                quote = char
        elif char == ";" and quote is None:
            return line[:i].strip()
    return line.strip()


def decode(data: bytes) -> tuple[str, str]:
    if data.startswith(codecs.BOM_UTF16_LE) or data.startswith(codecs.BOM_UTF16_BE):
        return data.decode("utf-16"), "utf-16-le-bom" if data.startswith(codecs.BOM_UTF16_LE) else "utf-16-be-bom"
    if data.startswith(codecs.BOM_UTF8):
        return data.decode("utf-8-sig"), "utf-8-sig"
    try:
        return data.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        return data.decode("cp1252"), "cp1252-inferred"


def encode(text: str, encoding: str) -> bytes:
    if encoding == "utf-16-le-bom":
        return codecs.BOM_UTF16_LE + text.encode("utf-16-le")
    if encoding == "utf-16-be-bom":
        return codecs.BOM_UTF16_BE + text.encode("utf-16-be")
    return text.encode("cp1252" if encoding == "cp1252-inferred" else encoding)


def references(code: str) -> dict[str, list[str]]:
    patterns = {
        "counter_reads": r"\bI_CompareCounter\s+(\S+)",
        "counter_writes": r"\b(?:set_counter|inc_counter|generate_random_counter)\s+(\S+)",
        "event_reads": r"\bI_EventCounter\s+(\S+)",
        "event_writes": r"\bset_event_counter\s+(\S+)",
        "historic_events": r"\bhistoric_event\s+(\S+)",
        "traits": r"\b(?:Trait|FatherTrait|FactionLeaderTrait|FactionHeirTrait|I_Trait)\s+([\w-]+)",
        "factions": r"\b(?:FactionType|I_FactionType)\s+(\S+)",
        "regions": r"\b(?:I_SettlementOwner|SettlementName|RegionName)\s+(\S+)",
    }
    result = {key: sorted(set(re.findall(pattern, code, re.I))) for key, pattern in patterns.items()}
    result["traits"] = sorted(set(result["traits"]) | set(re.findall(r"\bgive_trait\s+\S+\s+([\w-]+)", code, re.I)))
    return result


def inspect_script(data: bytes, source_id: str) -> dict:
    text, encoding = decode(data)
    lines = text.splitlines(keepends=True)
    programs = []
    declarations = collections.defaultdict(list)
    active = None
    errors = []
    for number, line in enumerate(lines, 1):
        code = active_code(line)
        declaration = re.fullmatch(r"declare_counter\s+(\S+)", code, re.I)
        if declaration:
            if active is not None:
                errors.append({"line": number, "issue": "declaration_inside_monitor"})
            declarations[declaration[1]].append(number)
        if re.match(r"monitor_(?:event|conditions)\b", code, re.I):
            if active is not None:
                errors.append({"line": number, "issue": "nested_monitor"})
            else:
                active = number
        if re.fullmatch(r"end_monitor", code, re.I):
            if active is None:
                errors.append({"line": number, "issue": "orphan_end_monitor"})
            else:
                raw = "".join(lines[active-1:number])
                normalized = "\n".join(filter(None, (active_code(x) for x in raw.splitlines())))
                programs.append({"source": source_id, "first_line": active, "last_line": number,
                                 "code_sha256": digest(normalized.encode()), "text_sha256": digest(raw.encode("utf-8")),
                                 "header": normalized.splitlines()[0], "references": references(normalized),
                                 "text": raw})
                active = None
    if active is not None:
        errors.append({"line": active, "issue": "unclosed_monitor"})
    duplicates = {name: places for name, places in declarations.items() if len(places) > 1}
    # Counter identity is case-sensitive. Case variants are review items, not aliases.
    by_case = collections.defaultdict(list)
    for name in declarations:
        by_case[name.casefold()].append(name)
    case_collisions = [sorted(names) for names in by_case.values() if len(names) > 1]
    all_code = "\n".join(active_code(x) for x in lines)
    refs = references(all_code)
    return {"id": source_id, "sha256": digest(data), "bytes": len(data), "encoding": encoding,
            "line_count": len(lines), "declarations": dict(declarations), "duplicate_declarations": duplicates,
            "case_collisions": case_collisions, "programs": programs, "errors": errors,
            "references": refs, "text": text}


def repair_duplicate_declarations(data: bytes, source_id: str) -> tuple[bytes, dict]:
    audit = inspect_script(data, source_id)
    if audit["errors"]:
        raise PortError(f"{source_id}: monitor structure needs review before repair")
    remove = {line for places in audit["duplicate_declarations"].values() for line in places[1:]}
    lines = audit["text"].splitlines(keepends=True)
    repaired = encode("".join(line for number, line in enumerate(lines, 1) if number not in remove), audit["encoding"])
    after = inspect_script(repaired, source_id)
    # Prove that the only active code removed is redundant declaration directives.
    if after["errors"] or after["duplicate_declarations"]:
        raise PortError("Repair did not resolve duplicate declarations")
    if [p["code_sha256"] for p in audit["programs"]] != [p["code_sha256"] for p in after["programs"]]:
        raise PortError("Repair changed monitor programs")
    if audit["references"] != after["references"]:
        raise PortError("Repair changed counter or feature references")
    return repaired, {"source": source_id, "before_sha256": digest(data), "after_sha256": digest(repaired),
                       "removed_declaration_lines": sorted(remove), "duplicate_identities": audit["duplicate_declarations"],
                       "programs_preserved": len(audit["programs"]), "references_preserved": True,
                       "encoding_preserved": audit["encoding"], "runtime_tested": False}


def select_programs(audits: dict, spec: dict) -> list[dict]:
    selected = []
    for selector in spec["programs"]:
        matches = [p for p in audits[selector["source"]]["programs"] if p["code_sha256"] == selector["code_sha256"]]
        if len(matches) != 1:
            raise PortError(f"{spec['id']}: selector must identify exactly one program, got {len(matches)}")
        selected.append(matches[0])
    hashes = [p["code_sha256"] for p in selected]
    if len(hashes) != len(set(hashes)):
        raise PortError(f"{spec['id']}: repeated selected program would apply its effects twice")
    return selected


def compose_module(audits: dict, spec: dict) -> tuple[bytes, dict]:
    selected = select_programs(audits, spec)
    refs = {key: sorted(set().union(*(set(p["references"][key]) for p in selected)))
            for key in selected[0]["references"]} if selected else {}
    counters = sorted(set(refs.get("counter_reads", [])) | set(refs.get("counter_writes", [])))
    owners = spec.get("counter_owners", {})
    if set(counters) != set(owners) or any(owner != spec["id"] for owner in owners.values()):
        raise PortError(f"{spec['id']}: every selected script counter needs this module's explicit ownership")
    available = set().union(*(set(audits[p["source"]]["declarations"]) for p in selected)) if selected else set()
    if not set(counters) <= available:
        raise PortError(f"{spec['id']}: undeclared script counter")
    if set(refs.get("event_writes", [])) != set(spec.get("owned_event_counters", [])):
        raise PortError(f"{spec['id']}: event-counter writer ownership is incomplete")
    external_events = set(refs.get("event_reads", [])) - set(refs.get("event_writes", []))
    if external_events != set(spec.get("external_event_counters", [])):
        raise PortError(f"{spec['id']}: external event-counter contract is incomplete")
    # A dependency-free pilot cannot silently include a trait, map or localization dependency.
    dependencies = {k: refs.get(k, []) for k in ("historic_events", "traits", "factions", "regions")}
    if any(dependencies.values()) and spec.get("dependency_policy") == "no_external_native_references":
        raise PortError(f"{spec['id']}: external native references require a reviewed adapter")
    if spec.get("dependency_policy") == "no_external_native_references":
        # Restrict this pilot to the reviewed counter-only vocabulary. Unknown
        # effects must not look dependency-free merely because no regex found them.
        vocabulary = re.compile(
            r"(?:monitor_event\s+(?:PreFactionTurnStart|FactionTurnStart|FactionTurnEnd)\s+FactionIsLocal"
            r"|and\s+I_CompareCounter\s+\S+\s+(?:[<>=]+)\s+-?\d+"
            r"|(?:set_counter|inc_counter|set_event_counter)\s+\S+\s+-?\d+|end_monitor)", re.I)
        if any(not vocabulary.fullmatch(code) for p in selected for line in p["text"].splitlines()
               if (code := active_code(line))):
            raise PortError(f"{spec['id']}: unsupported statement in the dependency-free pilot")
    header = "; DLVA isolated feature candidate. No default loader or installation.\n"
    fragment = header + "\n".join(f"declare_counter {counter}" for counter in counters) + "\n\n"
    fragment += "\n".join(p["text"].replace("\r\n", "\n").rstrip() for p in selected) + "\n"
    return fragment.encode("utf-8"), {"id": spec["id"], "source_status": "isolated_source_candidate",
             "programs": [{key: p[key] for key in ("source", "first_line", "last_line", "code_sha256", "text_sha256")} for p in selected],
             "references": refs, "counter_owners": owners, "owned_event_counters": spec.get("owned_event_counters", []),
             "requirements": spec.get("requirements", []), "runtime_tested": False, "installed": False}


def read_bundle(path: Path) -> dict[str, bytes]:
    bundle = json.loads(path.read_text(encoding="utf-8-sig"))
    if bundle.get("schema") != "dlva-feature-source-bundle/1":
        raise PortError("Unsupported source bundle")
    result = {}
    for sid, entry in bundle["files"].items():
        if entry.get("encoding") != "gzip+base64":
            raise PortError(f"{sid}: unsupported bundle encoding")
        compressed = base64.b64decode(entry["payload"], validate=True)
        with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as stream:
            data = stream.read(16 * 1024 * 1024 + 1)
        if len(data) > 16 * 1024 * 1024 or len(data) != entry["bytes"] or digest(data) != entry["sha256"]:
            raise PortError(f"{sid}: source bundle integrity mismatch")
        result[sid] = data
    return result


def validate_inputs(plan: dict, locations: dict, baseline: Path, bundled: dict | None = None) -> tuple[dict, dict, dict]:
    manifest = json.loads((baseline / "CURRENT-BUILD.json").read_text(encoding="utf-8-sig"))
    if manifest.get("edition") != plan["edition"]:
        raise PortError("Wrong baseline edition")
    if digest((baseline / "CURRENT-BUILD.json").read_bytes()) != plan["current_build_sha256"]:
        raise PortError("Baseline manifest hash mismatch")
    audits, data, receipts = {}, {}, {}
    for source in plan["sources"]:
        sid = source["id"]
        payload = bundled[sid] if bundled is not None else Path(locations[sid]).read_bytes()
        if digest(payload) != source["sha256"]:
            raise PortError(f"{sid}: donor hash mismatch")
        audit = inspect_script(payload, sid)
        if audit["errors"]:
            raise PortError(f"{sid}: malformed monitor structure")
        audits[sid], data[sid] = audit, payload
        receipts[sid] = {key: audit[key] for key in ("id", "sha256", "bytes", "encoding", "line_count")}
    return audits, data, receipts


def write_json(path: Path, value) -> None:
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def run(plan_path: Path, locations_path: Path | None, baseline: Path, output: Path, bundle_path: Path | None = None) -> dict:
    if output.exists():
        raise PortError("Output must be a new directory")
    output = output.resolve()
    plan = json.loads(plan_path.read_text(encoding="utf-8-sig"))
    for group in (plan["sources"], plan["modules"]):
        identities = [item["id"] for item in group]
        if len(identities) != len(set(identities)) or any(not re.fullmatch(r"[a-z][a-z0-9-]{0,63}", sid) for sid in identities):
            raise PortError("Source and module IDs must be unique safe directory names")
    if (locations_path is None) == (bundle_path is None):
        raise PortError("Supply exactly one locations file or source bundle")
    locations = json.loads(locations_path.read_text(encoding="utf-8-sig")) if locations_path else {}
    bundled = read_bundle(bundle_path) if bundle_path else None
    # All validation/compilation happens before output creation.
    audits, data, receipts = validate_inputs(plan, locations, baseline, bundled)
    protected = [baseline.resolve(), *(Path(p).resolve().parent for p in locations.values())]
    if any(output == p or output.is_relative_to(p) for p in protected):
        raise PortError("Output must be outside baseline and donor directories")
    modules = [(spec, *compose_module(audits, spec)) for spec in plan["modules"]]
    claimed = {}
    for spec, _, receipt in modules:
        for namespace, names in (("counter", receipt["counter_owners"]), ("event", receipt["owned_event_counters"])):
            for name in names:
                key = (namespace, name)
                if key in claimed:
                    raise PortError(f"Multiple owners of {namespace} {name}: {claimed[key]} / {spec['id']}")
                claimed[key] = spec["id"]
    repairs = [(sid, *repair_duplicate_declarations(payload, sid)) for sid, payload in data.items()]
    output.mkdir(parents=True)
    programs_by_hash = collections.defaultdict(list)
    for sid, audit in audits.items():
        for program in audit["programs"]:
            programs_by_hash[program["code_sha256"]].append(program)
    with (output / "programs.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["source", "first_line", "last_line", "code_sha256", "header", "script_reads", "script_writes", "event_reads", "event_writes"])
        for audit in audits.values():
            for p in audit["programs"]:
                r = p["references"]
                writer.writerow([p["source"], p["first_line"], p["last_line"], p["code_sha256"], p["header"],
                                 *["|".join(r[k]) for k in ("counter_reads", "counter_writes", "event_reads", "event_writes")]])
    counter_evidence = []
    names = sorted(set().union(*(set(a["references"]["counter_reads"]) | set(a["references"]["counter_writes"]) for a in audits.values())))
    for name in names:
        counter_evidence.append({"counter": name, "sources": {sid: {
            "declared_lines": a["declarations"].get(name, []),
            "reader_programs": [p["first_line"] for p in a["programs"] if name in p["references"]["counter_reads"]],
            "writer_programs": [p["first_line"] for p in a["programs"] if name in p["references"]["counter_writes"]],
            "read_anywhere": name in a["references"]["counter_reads"],
            "written_anywhere": name in a["references"]["counter_writes"]} for sid, a in audits.items()}})
    write_json(output / "counter-evidence.json", counter_evidence)
    repair_receipts = []
    for sid, payload, receipt in repairs:
        # Review patches only. Whole repaired campaign scripts are not staged for installation.
        before, _ = decode(data[sid])
        after, _ = decode(payload)
        patch = "".join(difflib.unified_diff(before.splitlines(keepends=True), after.splitlines(keepends=True),
                                            fromfile=f"{sid}/campaign_script.txt", tofile=f"{sid}/campaign_script.repaired.txt"))
        (output / f"{sid}-declarations.patch").write_bytes(patch.encode("utf-8"))
        repair_receipts.append(receipt)
    module_receipts = []
    for spec, payload, receipt in modules:
        module_dir = output / spec["id"]
        module_dir.mkdir()
        (module_dir / "monitors.inc.txt").write_bytes(payload)
        receipt["fragment_sha256"] = digest(payload)
        write_json(module_dir / "SOURCE-RECEIPT.json", receipt)
        module_receipts.append(receipt)
    summary = {"schema_version": 1, "baseline_commit": plan["baseline_commit"], "edition": plan["edition"],
        "qualification": "isolated_feature_source_review", "sources": receipts,
        "source_program_occurrences": sum(len(a["programs"]) for a in audits.values()),
        "distinct_program_contents": len(programs_by_hash),
        "repeated_program_contents": sum(len(items) - 1 for items in programs_by_hash.values()),
        "script_counter_identities": len(counter_evidence), "repairs": repair_receipts,
        "modules": module_receipts,
        "read_without_write": {sid: sorted(set(a["references"]["counter_reads"]) - set(a["references"]["counter_writes"])) for sid, a in audits.items()},
        "case_collision_review": {sid: a["case_collisions"] for sid, a in audits.items()},
        "limits": ["Lexical source analysis, not a full native grammar or engine execution.",
                   "A read without a local write may be an external contract, not a confirmed defect.",
                   "Same counter names across donors are conflicts to assign, not automatic aliases.",
                   "No donor, canonical data, installed game, executable, or default loader was changed.",
                   "Patches remove repeated exact-identity declarations only; program code and references are verified unchanged.",
                   "Seasonal packet requires calendar/cadence and save/reload qualification before activation."],
        "runtime_tested": False, "installed": False}
    write_json(output / "SUMMARY.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    sources = parser.add_mutually_exclusive_group(required=True)
    sources.add_argument("--locations", type=Path, help="Local JSON: source ID -> exact file path")
    sources.add_argument("--bundle", type=Path, help="Pinned compressed JSON source bundle; no extraction")
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True, help="New external directory; never an installed mod")
    args = parser.parse_args()
    try:
        result = run(args.plan, args.locations, args.baseline, args.output, args.bundle)
    except (PortError, KeyError, OSError, UnicodeError, json.JSONDecodeError) as exc:
        parser.exit(2, f"Feature port rejected: {exc}\n")
    print(json.dumps({"output": str(args.output), "programs": result["source_program_occurrences"],
                      "distinct_programs": result["distinct_program_contents"], "modules": len(result["modules"]),
                      "duplicate_declarations_removed": sum(len(r["removed_declaration_lines"]) for r in result["repairs"]),
                      "runtime_tested": False}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

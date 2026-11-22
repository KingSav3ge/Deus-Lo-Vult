"""Check explicit 1180 unit recruitment religion and faction references offline."""

import argparse
import hashlib
import json
from pathlib import Path
import re

from tools.integrate_reconciliation import active, code, decode, sections

BASE = "3e784f67548d9909cab0350ae7a09ac0e1217ddf"
SELECTED = "authoring/current-source36/data/"
INPUTS = {
    "religions": ("data/descr_religions.txt", 857,
                  "2d240628e6b481615c136ee266c76bf6eea9780c2698c10997b1b9c066b1c8d9"),
    "factions": (SELECTED + "descr_sm_factions.txt", 82470,
                 "438c9523b3b3d6d3cb3a5a9eb27188bdb85db8bafdd8b6d815ccb69f5c3c1fa4"),
    "units": (SELECTED + "export_descr_unit.txt", 649744,
              "b25671361fb1ce4e47ab93911b29a0ea512747f135a1a64585f23ecccf188c16"),
    "buildings": (SELECTED + "export_descr_buildings.txt", 515134,
                  "7e68df66d47069429ae6aa28af9b9edfee10bbda4d49f914eff26f9168091771"),
}
IDENTIFIER = re.compile(r"[a-z][a-z0-9_]*")
RELIGION_WORD = re.compile(r"\b(?:region_religion|faction_religion|settlement_religion|religion)\b", re.I)
POOL = re.compile(r'recruit_pool\s+"([^"]+)"\s+(?:[0-9]+(?:\.[0-9]+)?\s+){4}requires\s+(.+)')
REGION_RELIGION = re.compile(r"(not\s+)?region_religion\s+([a-z][a-z0-9_]*)\s+([0-9]{1,3})")


def identifiers(text, context):
    values = [value.strip() for value in text.strip().removesuffix(",").split(",")]
    if any(not IDENTIFIER.fullmatch(value) for value in values) or len(set(values)) != len(values):
        raise ValueError(f"{context}: malformed or duplicate identifiers")
    return set(values)


def declared_religions(text):
    blocks = re.findall(r"(?ms)^\s*religions\s*\{([^{}]+)\}", active(text))
    if len(blocks) != 1:
        raise ValueError("Expected one native religions declaration")
    return identifiers(",".join(blocks[0].split()), "native religions")


def faction_cultures(text):
    body = active(text)
    heads = list(re.finditer(r"(?m)^[ \t]*faction[ \t]+([a-z][a-z0-9_]*)(?:[ \t]*,[^\r\n]*)?[ \t]*$", body))
    cultures = {}
    for i, head in enumerate(heads):
        stop = heads[i + 1].start() if i + 1 < len(heads) else len(body)
        fields = re.findall(r"(?m)^[ \t]*culture[ \t]+([a-z][a-z0-9_]*)[ \t]*$", body[head.end():stop])
        faction = head[1]
        if faction in cultures or len(fields) != 1:
            raise ValueError(f"Malformed or duplicate faction culture declaration: {faction}")
        cultures[faction] = fields[0]
    if not cultures:
        raise ValueError("No native faction declarations")
    return cultures


def unit_ownership(text, cultures):
    known = set(cultures) | set(cultures.values())
    units = {}
    for record in sections(text, ("type",), spaces=True):
        unit = record["id"]
        fields = re.findall(r"(?m)^[ \t]*ownership[ \t]+([^\r\n]+)$", active(record["text"]))
        if len(fields) != 1:
            raise ValueError(f"{unit}: expected one EDU ownership row")
        owners = identifiers(fields[0], f"{unit} ownership")
        if owners - known:
            raise ValueError(f"{unit}: unknown EDU ownership selectors {sorted(owners - known)}")
        units[unit] = owners
    if not units:
        raise ValueError("No EDU unit declarations")
    return units


def religion_clauses(clauses, religions, context):
    gates = []
    for connector, clause in clauses:
        if not RELIGION_WORD.search(clause):
            continue
        gate = REGION_RELIGION.fullmatch(clause)
        if gate is None or int(gate[3]) > 100:
            raise ValueError(f"{context}: malformed or unsupported recruitment religion predicate")
        if gate[2] not in religions:
            raise ValueError(f"{context}: undeclared recruitment religion {gate[2]}")
        gates.append({"connector": connector, "religion": gate[2],
                      "minimum": int(gate[3]), "negated": bool(gate[1])})
    return gates


def review(buildings_text, units_text, factions_text, religions_text):
    religions = declared_religions(religions_text)
    cultures = faction_cultures(factions_text)
    units = unit_ownership(units_text, cultures)
    rows = []
    previous_pool = False
    for number, line in enumerate(buildings_text.splitlines(), 1):
        statement = code(line).strip()
        if not statement:
            continue
        pool = bool(re.match(r"recruit(?:_pool)?\b", statement, re.I))
        # Unit names are quoted. A religion word in that label is not a predicate.
        has_religion = bool(RELIGION_WORD.search(re.sub(r'"[^"\r\n]*"', '""', statement)))
        context = f"EDB line {number}"
        continuation = previous_pool and re.match(r"(?:requires|and|or)\b", statement, re.I)
        if continuation and has_religion:
            raise ValueError(f"{context}: multiline recruitment religion predicate is unsupported")
        previous_pool = pool or bool(continuation)
        if not pool or not has_religion:
            continue
        match = POOL.fullmatch(statement)
        if match is None:
            raise ValueError(f"{context}: malformed or unsupported religion-gated recruit_pool")
        unit, requirements = match.groups()
        fields = re.split(r"\s+(and|or)\s+", requirements)
        clauses = fields[::2]
        gates = religion_clauses(zip(["requires", *fields[1::2]], clauses), religions, context)
        allowlist = re.fullmatch(r"factions\s*\{([^{}]+)\}", clauses[0])
        other_lists = any(re.match(r"(?:not\s+)?factions\b", clause) for clause in clauses[1:])
        if allowlist is None or other_lists:
            raise ValueError(f"{context}: expected one leading explicit faction allow-list")
        factions = identifiers(allowlist[1], f"{context} factions")
        if factions - cultures.keys():
            raise ValueError(f"{context}: undeclared recruitment factions {sorted(factions - cultures.keys())}")
        if unit not in units:
            raise ValueError(f"{context}: missing EDU unit {unit}")
        culture_covered = factions - units[unit]
        uncovered = {f for f in culture_covered if cultures[f] not in units[unit]}
        if uncovered:
            raise ValueError(f"{context}: EDB factions missing from {unit} EDU ownership {sorted(uncovered)}")
        rows.append({"line": number, "unit": unit, "factions": sorted(factions),
                     "culture_covered": sorted(culture_covered), "religion_predicates": gates})
    if not rows:
        raise ValueError("No supported explicit unit recruitment religion references")
    return {"declared_religions": len(religions), "declared_factions": len(cultures),
            "declared_units": len(units), "gated_recruit_pools": len(rows),
            "religion_predicates": sum(len(row["religion_predicates"]) for row in rows),
            "culture_covered_rows": sum(bool(row["culture_covered"]) for row in rows),
            "rows": rows}


def read_inputs(root, require_staging):
    root = root.resolve(strict=True)
    bodies, pins = {}, {}
    for key, (name, expected_bytes, expected_digest) in INPUTS.items():
        path = root / name
        if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(root):
            raise ValueError(f"Expected a local source file: {name}")
        raw = path.read_bytes()
        if raw.startswith(b"version https://git-lfs.github.com/spec/v1"):
            raise ValueError(f"Unresolved Git LFS pointer: {name}")
        pin = (len(raw), hashlib.sha256(raw).hexdigest())
        if require_staging and pin != (expected_bytes, expected_digest):
            raise ValueError(f"Input differs from staging {BASE}: {name}")
        pins[name] = {"bytes": pin[0], "sha256": pin[1]}
        bodies[key] = decode(raw)[0]
    return bodies, pins


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--require-staging", action="store_true", help="Refuse drift from the sealed four-file readset")
    parser.add_argument("--details", action="store_true", help="Include each source row in the JSON result")
    args = parser.parse_args()
    try:
        data, pins = read_inputs(args.root, args.require_staging)
        report = review(data["buildings"], data["units"], data["factions"], data["religions"])
    except (OSError, ValueError) as error:
        parser.exit(1, f"REFUSED: {error}\n")
    if not args.details:
        del report["rows"]
    print(json.dumps({"state": "PASS_UNIT_RECRUITMENT_REFERENCES_SOURCE_ONLY",
                      "baseline": BASE if args.require_staging else None,
                      "native_behavior": "NOT_RUN", "inputs": pins, **report}, indent=2))


if __name__ == "__main__":
    main()

"""Check only opening companies' loose TGA routes in the supplied mod root.

Evidence JSON has schema dlva-opening-unit-cards/1 with inputs, files and
aliases objects. inputs pins the scene, edu and descriptor as {bytes, sha256}.
files maps logical data/ui paths to the same pin shape. aliases maps an exact
opening destination to an explicit same-unit, same-role donor path. Both native
owners must be present on the EDU record. No alias is inferred from a faction
name, culture, basename similarity, or provider inventory. inventory_scope
defaults to partial. An absent path is missing evidence unless the manifest
explicitly declares complete loose coverage in the supplied root. The report
never attests live use.
"""

from collections import Counter
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import stat

if __package__:
    from .verify_selectable_factions import active_lines, declarations, pin, selectors
else:
    from verify_selectable_factions import active_lines, declarations, pin, selectors


INPUTS = {
    "scene": "data/world/maps/campaign/imperial_campaign/descr_strat.txt",
    "edu": "data/export_descr_unit.txt",
    "descriptor": "data/descr_sm_factions.txt",
}
ROLES = {"units": "#{}.tga", "unit_info": "{}_info.tga"}
KEY = r"[A-Za-z][A-Za-z0-9_]*"
DICTIONARY = r"[A-Za-z0-9_'-]+"
CARD_PATH = re.compile(
    rf"data/ui/(?:(units)/({KEY})/#({DICTIONARY})\.tga|"
    rf"(unit_info)/({KEY})/({DICTIONARY})_info\.tga)", re.IGNORECASE,
)


def need(condition, detail):
    if not condition:
        raise ValueError(detail)


def unique_objects(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, f"duplicate JSON key: {key}")
        result[key] = value
    return result


def card_path(role, owner, dictionary):
    return f"data/ui/{role}/{owner}/" + ROLES[role].format(dictionary)


def card_key(path):
    match = CARD_PATH.fullmatch(path) if isinstance(path, str) else None
    need(match, f"invalid card path: {path!r}")
    return match[2] or match[5], path.casefold()


def opening_units(scene, owners):
    selectors(scene, "imperial_campaign")
    units = Counter()
    seen = set()
    owner = None
    character = army = False
    for number, line in active_lines(scene, "scene"):
        field = line.split(maxsplit=1)[0]
        if field == "faction":
            header = re.fullmatch(rf"faction\s+({KEY}),\s*.+", line)
            need(header and header[1] in owners and header[1] not in seen,
                 f"invalid, duplicate or undeclared scene faction at line {number}")
            owner = header[1]
            seen.add(owner)
            character = army = False
        elif field == "character":
            character, army = owner is not None, False
        elif line == "army":
            need(character, f"army outside a character at line {number}")
            character, army = False, True
        elif field == "unit":
            unit = re.fullmatch(r"unit\s+(.+?)\s+exp\s+\d+\s+armour\s+\d+\s+weapon_lvl\s+\d+", line)
            need(army and unit, f"invalid opening army unit at line {number}")
            units[owner, unit[1]] += 1
        else:
            army = False
    return units


def unit_definitions(edu):
    # Selected EDU uses legacy byte text. Faction/dictionary spellings remain ASCII.
    need(not edu.startswith(b"version https://git-lfs.github.com/spec/v1") and b"\0" not in edu,
         "expected the selected EDU body")
    units = {}
    name = None
    for raw in edu.decode("latin-1").splitlines():
        row = raw.partition(";")[0].strip().split(maxsplit=1)
        if not row:
            continue
        field = row[0]
        if field == "type":
            need(len(row) == 2 and row[1] not in units, f"invalid or duplicate EDU type: {row}")
            name = row[1]
            units[name] = {}
        elif field in ("dictionary", "ownership"):
            need(name is not None and len(row) == 2 and field not in units[name],
                 f"invalid or duplicate EDU {field} on {name}")
            units[name][field] = row[1]
    for name, fields in units.items():
        need(set(fields) == {"dictionary", "ownership"} and re.fullmatch(DICTIONARY, fields["dictionary"]),
             f"incomplete definition or unsafe dictionary: {name}")
        fields["ownership"] = set(token.strip() for token in fields["ownership"].split(",") if token.strip())
    return units


def manifest(raw, input_pins, routes, units, dictionary_owners, owners):
    doc = json.loads(raw, object_pairs_hook=unique_objects)
    fields = {"schema", "inputs", "files", "aliases"}
    need(isinstance(doc, dict) and set(doc) - {"inventory_scope"} == fields
         and doc["schema"] == "dlva-opening-unit-cards/1", "invalid evidence manifest schema")
    inventory_scope = doc.get("inventory_scope", "partial")
    need(inventory_scope in ("partial", "complete"), "invalid inventory scope")
    need(doc["inputs"] == input_pins, "manifest pins do not match the selected scene, EDU and descriptor")
    need(isinstance(doc["files"], dict) and isinstance(doc["aliases"], dict), "invalid evidence maps")
    files = {}
    for path, expected in doc["files"].items():
        _, key = card_key(path)
        need(key not in files and isinstance(expected, dict) and set(expected) == {"bytes", "sha256"}
             and type(expected["bytes"]) is int and expected["bytes"] > 0
             and isinstance(expected["sha256"], str) and re.fullmatch(r"[0-9a-f]{64}", expected["sha256"]),
             f"invalid or duplicate file pin: {path}")
        files[key] = expected

    aliases = {}
    for path, provider in doc["aliases"].items():
        _, key = card_key(path)
        donor, donor_key = card_key(provider)
        need(key in routes and key not in aliases and donor in owners and key != donor_key,
             f"invalid or duplicate alias destination: {path}")
        target_owner, name, role = routes[key]
        unit = units[name]
        dictionary = unit["dictionary"]
        need(donor != target_owner and donor in unit["ownership"]
             and dictionary_owners[donor, dictionary.casefold()] == 1
             and donor_key == card_path(role, donor, dictionary).casefold(),
             f"alias lacks an exact same-unit, same-role owner join: {path}")
        aliases[key] = provider
    providers = {provider.casefold() for provider in aliases.values()}
    need(not (providers & aliases.keys()), "chained or cyclic card alias")
    need(files.keys() <= routes.keys() | providers, "file pins outside the opening routes and their explicit providers")
    return files, aliases, inventory_scope


def reject_link(entry):
    details = entry.lstat()
    need(not (stat.S_ISLNK(details.st_mode) or getattr(details, "st_file_attributes", 0) & 0x400),
         f"symlink or reparse point: {entry}")


def local_path(root, logical):
    current = root
    for part in logical.split("/"):
        need(current.is_dir(), f"not a directory: {current}")
        matches = [entry for entry in current.iterdir() if entry.name.casefold() == part.casefold()]
        need(len(matches) <= 1, f"case collision: {logical}")
        if not matches:
            return None
        current = matches[0]
        reject_link(current)
    return current


def file_state(root, logical, pins):
    try:
        path = local_path(root, logical)
        if path is None:
            return {"status": "missing_path"}
        need(path.is_file(), "expected a loose card file")
        expected = pins.get(logical.casefold())
        need(expected, "no exact file pin")
        need(path.stat().st_size == expected["bytes"], "file size differs from the pin")
        with path.open("rb") as file:
            need(not file.read(64).startswith(b"version https://git-lfs.github.com/spec/v1"),
                 "Git LFS pointer has no artwork bytes")
            file.seek(0)
            need(sha256_stream(file) == expected["sha256"], "file hash differs from the pin")
        return {"status": "proven_mod_local_file", "observed_path": path.relative_to(root).as_posix()}
    except (OSError, ValueError) as error:
        return {"status": "missing_evidence", "reason": str(error)}


def scope_absence(result, inventory_scope):
    if result["status"] == "missing_path" and inventory_scope == "partial":
        return {
            **result,
            "status": "missing_evidence",
            "reason": result.get("reason", "path unobserved in the partial inventory"),
        }
    return result


def sha256_stream(file):
    checksum = sha256()
    for body in iter(lambda: file.read(65536), b""):
        checksum.update(body)
    return checksum.hexdigest()


def report(root, evidence):
    for entry in (root, *root.parents):
        reject_link(entry)
    inputs = {}
    for role, path in INPUTS.items():
        local = local_path(root, path)
        need(local is not None and local.is_file(), f"missing required input: {path}")
        inputs[role] = local.read_bytes()
    input_pins = {role: pin(body) for role, body in inputs.items()}
    owners = {row["token"] for row in declarations(inputs["descriptor"])}
    need(len({owner.casefold() for owner in owners}) == len(owners), "faction keys collide on disk")
    companies = opening_units(inputs["scene"], owners)
    units = unit_definitions(inputs["edu"])
    dictionary_owners = Counter(
        (owner, unit["dictionary"].casefold()) for unit in units.values() for owner in unit["ownership"]
    )

    paths = {}
    rows = []
    for (owner, name), count in sorted(companies.items()):
        unit = units.get(name)
        reason = None
        if unit is None or owner not in unit["ownership"]:
            reason = "opening unit lacks an explicit EDU owner join"
        elif dictionary_owners[owner, unit["dictionary"].casefold()] != 1:
            reason = "dictionary is ambiguous for this owner"
        for role in ROLES:
            row = {"faction": owner, "unit": name, "companies": count, "role": role}
            if reason:
                row.update(status="missing_evidence", reason=reason)
            else:
                logical = card_path(role, owner, unit["dictionary"])
                row["path"] = logical
                paths[logical.casefold()] = (owner, name, role)
            rows.append(row)
    files, aliases, inventory_scope = manifest(evidence, input_pins, paths, units, dictionary_owners, owners)
    for row in rows:
        if "path" not in row:
            continue
        logical = row["path"]
        direct = file_state(root, logical, files)
        donor = aliases.get(logical.casefold())
        if direct["status"] == "missing_path" and donor:
            proof = file_state(root, donor, files)
            row.update(alias_path=donor, alias_evidence=scope_absence(proof, inventory_scope))
            direct = ({"status": "declared_shared_alias"} if proof["status"] == "proven_mod_local_file"
                      else {"status": proof["status"], "reason": "declared alias lacks a proven loose provider"})
        row.update(scope_absence(direct, inventory_scope))

    folder_issues = []
    for owner in sorted(owners):
        for role in ROLES:
            path = f"data/ui/{role}/{owner}"
            try:
                directory = local_path(root, path)
                if directory is None:
                    folder_issues.append(scope_absence({"path": path, "status": "missing_path"}, inventory_scope))
                else:
                    need(directory.is_dir(), f"not a directory: {path}")
            except (OSError, ValueError) as error:
                folder_issues.append({"path": path, "status": "missing_evidence", "reason": str(error)})
    return {
        "checked_root": str(root),
        "scope": "supplied root, loose TGA bytes only; installation and engine lookup unverified",
        "inventory_scope": inventory_scope,
        "inputs": input_pins,
        "expected_faction_folders": len(owners) * len(ROLES),
        "folder_issues": folder_issues,
        "status_counts": dict(sorted(Counter(row["status"] for row in rows).items())),
        "opening_routes": rows,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path, help="Explicit root containing the selected data tree")
    parser.add_argument("--manifest", required=True, type=Path, help="Pinned opening unit card evidence JSON")
    args = parser.parse_args(argv)
    try:
        result = report(args.root.absolute(), args.manifest.read_bytes())
    except (OSError, ValueError) as error:
        print(json.dumps({"status": "refused", "reason": str(error)}))
        return 2
    print(json.dumps(result, indent=2))
    return int(bool(result["folder_issues"]) or any(
        row["status"] != "proven_mod_local_file" for row in result["opening_routes"]
    ))


if __name__ == "__main__":
    raise SystemExit(main())

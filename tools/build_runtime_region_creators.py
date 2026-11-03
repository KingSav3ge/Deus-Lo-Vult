"""Build an offline creator-token candidate in a new directory; never apply it.

The reference supplies a technical default creator for the exact same region.
It is not historical ownership evidence and does not change scenario owners.
The pure parser/build/inverse functions derive from private generator SHA256
5600df72f7c1acff9768da722ea1ebefcc400502b6c3a368c05b50716313328d.
No source engine code, donor assets, game discovery or executable launching.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
from pathlib import Path
import re
import sys

ANCESTOR_SHA256 = "5600df72f7c1acff9768da722ea1ebefcc400502b6c3a368c05b50716313328d"
QUALIFIER = (
    "Exact same-region prior runtime creator mapping; technical default creator, "
    "not historical ownership evidence. Scenario owners are outside this tool's inputs and scope."
)
IDENTIFIER = r"[A-Za-z_][A-Za-z0-9_]*"
CANDIDATE_NAME = "descr_regions.txt"
INVERSE_NAME = "creator-token-inverse.json"
RECEIPT_NAME = "validation-receipt.json"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=True) + "\n").encode("utf-8")


def parse_factions(raw):
    """Read native declarations and their slave-faction marker, without discovery."""
    result, current, special_types = {}, None, set()
    for number, line in enumerate(raw.decode("utf-8-sig").splitlines(), 1):
        text = line.split(";", 1)[0].strip()
        if re.match(r"^faction(?:\s|$)", text):
            # Recognized native spawn/shadow clauses keep ordinary creator
            # semantics. No clause implies a slave faction classification.
            decl = re.fullmatch(r"faction\s+(" + IDENTIFIER
                                + r")(?:\s*,\s*(?:spawned_on_event|(?:shadowing|spawned_by|spawns_on_revolt)\s+"
                                + IDENTIFIER + r"))?", text)
            require(decl is not None, "Malformed native faction declaration at line " + str(number))
            current = decl[1]
            require(current not in result, "Duplicate native faction: " + current)
            result[current] = {"slave_faction": False}
        elif re.match(r"^special_faction_type(?:\s|$)", text):
            marker = re.fullmatch(r"special_faction_type\s+(" + IDENTIFIER + r")", text)
            require(marker is not None and current is not None, "Malformed or unbound special faction type")
            require(current not in special_types, "Duplicate special faction type: " + current)
            special_types.add(current)
            if marker[1] == "slave_faction":
                result[current]["slave_faction"] = True
    require(result, "No native faction declarations")
    return result


def parse_regions(raw, region_keys):
    """Nine significant native fields, optional second legion row, Wasteland three.

    Offsets refer to the original bytes. Comments, spacing, line endings and all
    fields other than creator tokens are retained verbatim by build().
    """
    lines = raw.splitlines(keepends=True)
    texts = [line.decode("utf-8-sig").split(";", 1)[0].strip() for line in lines]
    starts = [i for i, line in enumerate(lines)
              if line and not chr(line[0]).isspace() and texts[i] in region_keys]
    require(starts and not any(texts[:starts[0]]), "Unexpected native preamble or no known region")
    offsets, at = [], 0
    for line in lines:
        offsets.append(at)
        at += len(line)
    records = {}
    for j, start in enumerate(starts):
        end = starts[j + 1] if j + 1 < len(starts) else len(lines)
        region = texts[start]
        require(re.fullmatch(IDENTIFIER, region), "Malformed native region identifier: " + region)
        require(region not in records, "Duplicate region record: " + region)
        rows = [i for i in range(start, end) if texts[i]]
        legions = [i for i in rows if texts[i].startswith("legion:")]
        require(len(legions) <= 1 and (not legions or legions[0] == rows[1]),
                "Unrecognized legion position: " + region)
        if legions:
            require(re.fullmatch(r"legion:\s*" + IDENTIFIER, texts[legions[0]]),
                    "Malformed legion field: " + region)
        core = [i for i in rows if i not in legions]
        if region == "Wasteland":
            require(len(core) == 3 and not legions and texts[core[1]] == "wasteland"
                    and re.fullmatch(r"\d+\s+\d+\s+\d+", texts[core[2]])
                    and all(0 <= int(n) <= 255 for n in texts[core[2]].split()),
                    "Special Wasteland grammar differs")
            records[region] = {"special_no_creator": True, "creator": None}
            continue
        normal = len(core) == 9
        if normal:
            normal = (
                all(re.fullmatch(IDENTIFIER, texts[core[k]]) for k in (1, 2, 3))
                and re.fullmatch(r"\d+\s+\d+\s+\d+", texts[core[4]])
                and all(0 <= int(n) <= 255 for n in texts[core[4]].split())
                and re.fullmatch(IDENTIFIER + r"(?:\s*,\s*" + IDENTIFIER + r")*", texts[core[5]])
                and all(re.fullmatch(r"\d+", texts[core[k]]) for k in (6, 7))
                and re.fullmatch(r"religions\s*\{\s*" + IDENTIFIER + r"\s+\d+(?:\.\d+)?"
                                 + r"(?:\s+" + IDENTIFIER + r"\s+\d+(?:\.\d+)?)*\s*\}",
                                 texts[core[8]])
            )
        require(normal, "Unrecognized normal region grammar: " + region)
        creator_line = core[2]
        match = re.fullmatch(rb"([ \t]*)([A-Za-z_][A-Za-z0-9_]*)([ \t]*(?:;[^\r\n]*)?)(\r?\n)?",
                             lines[creator_line])
        require(match is not None, "Unrecognized creator line: " + region)
        records[region] = {
            "special_no_creator": False, "creator": texts[creator_line],
            "creator_line": creator_line + 1,
            "token_start": offsets[creator_line] + match.start(2),
            "token_end": offsets[creator_line] + match.end(2),
            "settlement": texts[core[1]], "rgb": texts[core[4]],
        }
    return records


def restore(post, inverse):
    """Apply an ordered token inverse. The CLI ledger also pins whole-file hashes."""
    pieces, cursor = [], 0
    for edit in inverse:
        start, end = edit["post_start"], edit["post_end"]
        require(isinstance(start, int) and not isinstance(start, bool)
                and isinstance(end, int) and not isinstance(end, bool)
                and cursor <= start < end <= len(post)
                and post[start:end] == edit["new_creator"].encode("ascii"),
                "Inverse postimage differs")
        pieces.extend((post[cursor:start], edit["old_creator"].encode("ascii")))
        cursor = end
    pieces.append(post[cursor:])
    return b"".join(pieces)


def build(current_raw, old_raw, sm_raw, keys):
    """Repair only slave creators using exact same-region prior runtime records."""
    factions = parse_factions(sm_raw)
    current = parse_regions(current_raw, keys)
    previous = parse_regions(old_raw, keys)
    for region, record in previous.items():
        prior = record["creator"]
        require(prior is None or prior in factions,
                "Prior mapping has an undeclared creator: " + region)
    edits = []
    for region, record in current.items():
        creator = record["creator"]
        if creator is None:
            continue
        require(creator in factions, "Undeclared current creator requires separate admission: " + region)
        if not factions[creator]["slave_faction"]:
            continue
        require(region in previous and previous[region]["creator"] is not None,
                "No same-region runtime adapter mapping: " + region)
        new = previous[region]["creator"]
        require(new in factions and not factions[new]["slave_faction"],
                "Prior mapping is not a declared normal faction: " + region)
        edits.append({"region": region, "line": record["creator_line"],
                      "pre_start": record["token_start"], "pre_end": record["token_end"],
                      "old_creator": creator, "new_creator": new,
                      "basis": "EXACT_SAME_REGION_PREVIOUS_RUNTIME_CREATOR_NOT_HISTORICAL_OWNER"})
    edits.sort(key=lambda x: x["pre_start"])
    pieces, cursor, growth = [], 0, 0
    for edit in edits:
        start, end = edit["pre_start"], edit["pre_end"]
        require(start >= cursor and current_raw[start:end] == edit["old_creator"].encode("ascii"),
                "Creator preimage differs")
        new = edit["new_creator"].encode("ascii")
        pieces.extend((current_raw[cursor:start], new))
        edit["post_start"] = start + growth
        edit["post_end"] = edit["post_start"] + len(new)
        growth += len(new) - (end - start)
        cursor = end
    pieces.append(current_raw[cursor:])
    post = b"".join(pieces)
    require(restore(post, edits) == current_raw, "Whole-file inverse failed")
    after = parse_regions(post, keys)
    require(set(after) == set(current), "Region identity set changed")
    changed = {e["region"] for e in edits}
    for region, record in after.items():
        creator = record["creator"]
        require(creator is None or (creator in factions and not factions[creator]["slave_faction"]),
                "Illegal creator remains")
        if region not in changed:
            require(creator == current[region]["creator"], "Existing valid creator changed")
        require(record.get("settlement") == current[region].get("settlement")
                and record.get("rgb") == current[region].get("rgb"), "Non-creator parsed fields changed")
    return post, edits, current, factions


def parse_crosswalk(raw):
    """Accept a JSON array of unique native region/index records; ignore no IDs."""
    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, "Duplicate crosswalk JSON field: " + key)
            result[key] = value
        return result

    rows = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_object)
    require(isinstance(rows, list) and rows, "Crosswalk must be a nonempty JSON array")
    result, seen_ids = {}, set()
    for row in rows:
        require(isinstance(row, dict), "Crosswalk record must be an object")
        region, stable_id = row.get("region"), row.get("index")
        require(isinstance(region, str) and re.fullmatch(IDENTIFIER, region),
                "Malformed crosswalk region")
        require(isinstance(stable_id, int) and not isinstance(stable_id, bool) and stable_id >= 0,
                "Crosswalk index must be a nonnegative integer")
        require(region not in result, "Duplicate crosswalk region: " + region)
        require(stable_id not in seen_ids, "Duplicate crosswalk index: " + str(stable_id))
        result[region] = stable_id
        seen_ids.add(stable_id)
    return result


def generate(current, reference, factions, crosswalk, output_dir):
    """Read four nominated files, validate in memory, then exclusively create outputs."""
    paths = {"current": Path(current), "reference": Path(reference),
             "factions": Path(factions), "crosswalk": Path(crosswalk)}
    output_dir = Path(output_dir)
    require(not output_dir.exists() and not output_dir.is_symlink(),
            "Output directory must be NEW and must not already exist")
    require(output_dir.parent.is_dir(), "Output directory parent must already exist")
    raw = {name: path.read_bytes() for name, path in paths.items()}
    ids = parse_crosswalk(raw["crosswalk"])
    post, edits, records, native_factions = build(raw["current"], raw["reference"], raw["factions"], set(ids))
    for edit in edits:
        edit["stable_region_ID"] = ids[edit["region"]]
    post_records = parse_regions(post, set(ids))
    normal_creators = sorted({record["creator"] for record in post_records.values()
                              if record["creator"] is not None})
    input_manifest = {name: {"path": str(path.resolve()), "bytes": len(raw[name]), "sha256": sha(raw[name])}
                      for name, path in paths.items()}
    ledger = {
        "schema": "dlva.runtime-region-creator-inverse.v1", "qualifier": QUALIFIER,
        "preimage": {"bytes": len(raw["current"]), "sha256": sha(raw["current"])},
        "postimage": {"bytes": len(post), "sha256": sha(post)},
        "edits": edits,
        "restore_contract": "Verify postimage hash, restore(postimage, edits), then verify preimage hash.",
    }
    payloads = {CANDIDATE_NAME: post, INVERSE_NAME: json_bytes(ledger)}
    receipt = {
        "schema": "dlva.runtime-region-creator-validation.v1",
        "status": "OFFLINE_CANDIDATE_VALIDATED_NOT_APPLIED",
        "qualifier": QUALIFIER,
        "generator": {"sha256": sha(Path(__file__).read_bytes()), "ancestor_sha256": ANCESTOR_SHA256},
        "inputs": input_manifest,
        "outputs": {name: {"bytes": len(value), "sha256": sha(value)} for name, value in payloads.items()},
        "validation": {
            "creator_fields_changed": len(edits),
            "region_records": len(records),
            "normal_region_records": sum(r["creator"] is not None for r in records.values()),
            "special_no_creator_regions": sorted(k for k, r in records.items() if r["creator"] is None),
            "declared_faction_count": len(native_factions),
            "declared_non_slave_creator_closure": normal_creators,
            "all_normal_creators_declared_non_slave": True,
            "restored_prior_creator_counts": dict(collections.Counter(e["new_creator"] for e in edits)),
            "invented_fallback_creators": 0,
            "already_valid_creators_preserved": True,
            "bytes_outside_creator_tokens_preserved": True,
            "whole_file_inverse_byte_exact": restore(post, edits) == raw["current"],
            "inputs_unchanged_during_generation": True,
        },
        "scope": "Only creator tokens in the nominated descr_regions bytes. No scenario owner, map, town, port, save, configuration or runtime operation.",
        "native_validation": "Not performed by this tool; no executable is launched.",
        "receipt_hash": "Not self-embedded; hash this receipt externally if needed.",
    }
    for name, path in paths.items():
        require(path.read_bytes() == raw[name], "Input changed during generation: " + name)
    output_dir.mkdir(exist_ok=False)
    for name, value in payloads.items():
        with (output_dir / name).open("xb") as stream:
            stream.write(value)
    for name, path in paths.items():
        require(path.read_bytes() == raw[name], "Input changed during output creation: " + name)
    with (output_dir / RECEIPT_NAME).open("xb") as stream:
        stream.write(json_bytes(receipt))
    return receipt


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for option, help_text in (
        ("current", "Current native descr_regions input"),
        ("reference", "Prior native descr_regions with exact same-region technical creators"),
        ("factions", "Native descr_sm_factions declarations"),
        ("crosswalk", "JSON array with unique region and integer index values"),
        ("output-dir", "NEW output directory whose parent already exists"),
    ):
        parser.add_argument("--" + option, required=True, type=Path, help=help_text)
    args = parser.parse_args(argv)
    try:
        receipt = generate(args.current, args.reference, args.factions, args.crosswalk, args.output_dir)
    except (OSError, UnicodeError, ValueError, TypeError) as error:
        parser.exit(2, "error: " + str(error) + "\n")
    print(json.dumps({"status": receipt["status"], "output_dir": str(args.output_dir.resolve()),
                      "creator_fields_changed": receipt["validation"]["creator_fields_changed"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())

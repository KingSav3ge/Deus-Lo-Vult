#!/usr/bin/env python3
"""Assemble the 65 summer-1180 playable-faction descriptions into one reviewed source set.

Reads only the pinned draft inputs. Writes new JSON/text outputs into an explicit
--output-new directory that must not already exist. Changes no native file, invents
no destination key and applies no amendment: bodies are carried over unchanged.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

GROUPS = ["mediterranean", "mississippi-plains", "north-europe", "northeast", "south"]
PINS = {
    "EXISTING-TWELVE.json": "a34e81802cd9",
    "SOURCE-CONTRACT.json": "4fb60f30d869",
    "research-mediterranean/DESCRIPTIONS.json": "a6bc27bbaafe",
    "research-mississippi-plains/DESCRIPTIONS.json": "d1e3860569ad",
    "research-north-europe/DESCRIPTIONS.json": "9643d6747451",
    "research-northeast/DESCRIPTIONS.json": "a9623e5d2430",
    "research-south/DESCRIPTIONS.json": "9d00efa6a1fa",
}
US = re.compile(r"\b(labor|center|centers|neighbor\w*|honor\w*|favor\w*|harbor\w*|defense|judgment)\b", re.I)
UK = re.compile(r"\b(labour|centre|centres|neighbour\w*|honour\w*|favour\w*|harbour\w*|defence|judgement)\b", re.I)
SECOND = re.compile(r"\b(you|your)\b", re.I)
WEAK = re.compile(r"search-index|search index|403|timed out|not opened|inaccessible|indexed extract", re.I)
FORBIDDEN = re.compile(r"\b1 July\b|\bJuly 1\b", re.I)


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def load(root: Path, rel: str):
    b = (root / rel).read_bytes()
    pin = PINS[rel]
    if not sha(b).startswith(pin):
        raise SystemExit(f"pinned input changed: {rel}")
    return json.loads(b.decode("utf-8-sig")), {"path": rel, "bytes": len(b), "sha256": sha(b)}


def in_cp1252(c: str) -> bool:
    try:
        c.encode("cp1252")
        return True
    except UnicodeEncodeError:
        return False


def text_checks(body: str) -> dict:
    paras = [p for p in body.split("\n\n") if p.strip()]
    non_ascii = sorted({c for c in body if ord(c) > 127})
    return {
        "words": len(body.split()),
        "characters": len(body),
        "paragraphs": len(paras),
        "non_ascii": [
            {"char": c, "codepoint": f"U+{ord(c):04X}", "name": unicodedata.name(c, "?"), "in_windows_1252": in_cp1252(c)}
            for c in non_ascii
        ],
        "spelling_markers": {
            "us": sorted({m.lower() for m in US.findall(body)}),
            "uk": sorted({m.lower() for m in UK.findall(body)}),
        },
        "addresses_player_as_you": bool(SECOND.search(body)),
        "names_year_1180": "1180" in body,
        "forbidden_exact_day": bool(FORBIDDEN.search(body)),
    }


def assemble(root: Path):
    receipts, problems = [], []
    contract, r = load(root, "SOURCE-CONTRACT.json")
    receipts.append(r)
    twelve, r = load(root, "EXISTING-TWELVE.json")
    receipts.append(r)
    catalogue = {s["id"]: s for s in twelve["original_source_catalogue"]}
    found: dict[str, dict] = {}
    for d in twelve["descriptions"]:
        srcs = [catalogue.get(sid, {"id": sid, "unresolved_in_supplied_catalogue": True}) for sid in d["source_ids"]]
        found[d["actor_id"]] = {
            "origin": {
                "group": "existing-twelve",
                "file": "EXISTING-TWELVE.json",
                "status_as_received": "existing_1180_writing_input",
                "localization_key_as_received": d.get("localization_key"),
            },
            "body": d["body"],
            "leadership_summary": None,
            "sources": srcs,
            "claims": [],
            "uncertainties": [],
        }
    for g in GROUPS:
        rel = f"research-{g}/DESCRIPTIONS.json"
        rows, r = load(root, rel)
        receipts.append(r)
        for d in rows:
            if d["actor_id"] in found:
                problems.append(f"duplicate actor {d['actor_id']}")
            ids = {s["id"] for s in d["sources"]}
            for c in d["claims"]:
                cited = c["source_ids"] if isinstance(c["source_ids"], list) else [c["source_ids"]]
                for s in cited:
                    if s not in ids:
                        problems.append(f"{d['actor_id']}: claim cites unknown source {s}")
            found[d["actor_id"]] = {
                "origin": {"group": g, "file": rel, "status_as_received": d["status"]},
                "body": d["body"],
                "leadership_summary": d["leadership_summary"],
                "sources": d["sources"],
                "claims": d["claims"],
                "uncertainties": d["uncertainties"],
            }
    rows_out, binding, preview = [], [], []
    for n, row in enumerate(contract["rows"], 1):
        a = row["source_actor_id"]
        if a not in found:
            problems.append(f"no description for {a}")
            continue
        e = found.pop(a)
        chk = text_checks(e["body"])
        if chk["paragraphs"] != 3:
            problems.append(f"{a}: {chk['paragraphs']} paragraphs")
        if chk["forbidden_exact_day"]:
            problems.append(f"{a}: asserts an exact opening day")
        for s in e["sources"]:
            if s.get("unresolved_in_supplied_catalogue"):
                problems.append(f"{a}: source {s['id']} missing from supplied catalogue")
        weak = [s.get("id") for s in e["sources"] if WEAK.search(json.dumps(s, ensure_ascii=False))]
        observed = row["observed_existing_description_keys"]
        rows_out.append(
            {
                "order": n,
                "actor_id": a,
                "display_label_for_review": row["source_display_label_for_review"],
                **e,
                "checks": chk,
                "sources_with_limited_access": weak,
            }
        )
        binding.append(
            {
                "order": n,
                "actor_id": a,
                "display_label_for_review": row["source_display_label_for_review"],
                "observed_existing_description_keys": observed,
                "observed_key_matches_current_actor_id_convention": f"IMPERIAL_CAMPAIGN_{a.upper()}_DESCR" in observed,
                "destination_actor_id": None,
                "destination_description_key": None,
                "destination_authority": row["destination_authority"],
            }
        )
        if len(observed) == 1:
            preview.append("{" + observed[0] + "}" + e["body"].replace("\n\n", "\\n\\n"))
    for a in found:
        problems.append(f"description for actor outside the 65-row contract: {a}")
    assembled = {
        "schema": "dlva-1180-playable-descriptions-assembled/1",
        "opening": contract["opening"],
        "count": len(rows_out),
        "bodies_changed_from_inputs": False,
        "native_activation": False,
        "inputs": receipts,
        "descriptions": rows_out,
    }
    bind = {
        "schema": "dlva-1180-playable-descriptions-key-binding-review/1",
        "status": "DESTINATION_BINDINGS_PENDING_FACTIONS_MIGRATION",
        "rows_with_one_observed_current_key": sum(len(b["observed_existing_description_keys"]) == 1 for b in binding),
        "rows_without_observed_key": sum(not b["observed_existing_description_keys"] for b in binding),
        "note": "Observed keys are old-source observations, not a naming map. No destination key is invented here.",
        "rows": binding,
    }
    return assembled, bind, "\n".join(preview) + "\n", problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--inputs", required=True, type=Path)
    ap.add_argument("--output-new", required=True, type=Path)
    a = ap.parse_args()
    if a.output_new.exists():
        print("output directory already exists; refusing", file=sys.stderr)
        return 1
    assembled, bind, preview, problems = assemble(a.inputs)
    a.output_new.mkdir(parents=True)
    out = {
        "ASSEMBLED-DESCRIPTIONS.json": json.dumps(assembled, indent=1, ensure_ascii=False) + "\n",
        "KEY-BINDING-REVIEW.json": json.dumps(bind, indent=1, ensure_ascii=False) + "\n",
        "PREVIEW-current-key-fragment.INACTIVE.txt": preview,
    }
    val = {
        "schema": "dlva-1180-playable-descriptions-mechanical-validation/1",
        "result": "PASS" if not problems else "FAIL",
        "problems": problems,
        "count": assembled["count"],
        "outputs": [
            {"path": k, "bytes": len(v.encode("utf-8")), "sha256": sha(v.encode("utf-8"))} for k, v in out.items()
        ],
        "scope": "Structure only: roster coverage, three paragraphs, claim-to-source references, no exact opening day. "
        "Not historical validation and not native display.",
    }
    out["MECHANICAL-VALIDATION.json"] = json.dumps(val, indent=1, ensure_ascii=False) + "\n"
    for k, v in out.items():
        (a.output_new / k).write_bytes(v.encode("utf-8"))
    print(val["result"], assembled["count"], "descriptions;", len(problems), "problems")
    return 0 if not problems else 2


if __name__ == "__main__":
    raise SystemExit(main())

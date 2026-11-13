#!/usr/bin/env python3
"""Apply the recorded version 3 edits to the assembled 1180 playable descriptions.

Inputs: ASSEMBLED-DESCRIPTIONS.json (version 1, unchanged) and EDITS-V3.json.
Outputs go to an explicit --output-new directory that must not already exist.
No native file is read or written and no destination localization key is invented.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

US = re.compile(
    r"\b(labor\w*|center\w*|neighbor\w*|honor\w*|favor\w*|harbor\w*|defense|judgment|toward|travel(?:ing|ed|er)\w*|"
    r"\w+iz(?:e|ed|es|ing|ation)|color\w*|gray|fiber|plow\w*)\b",
    re.I,
)
ALLOWED_Z = {"maize", "size", "seize", "seized", "prize", "prized"}
SECOND = re.compile(r"\b(you|your|yours|yourself)\b", re.I)
# Exact submitted V3 replay inputs. A future revised source needs its own
# versioned recipe; recording a changed input hash does not admit that input.
PINNED_INPUTS = {'ASSEMBLED-DESCRIPTIONS.json': {'bytes': 267317, 'sha256': 'fb3d99f3d0e636caf1f0d5bc626c95645d32189a4f224d4d935d67cb1fbdda5d'}, 'EDITS-V3.json': {'bytes': 28349, 'sha256': '0a75fcfb1415eb2c320fede0b36c09a09fa3c89df45b1d6961d9927e0fc00c86'}}

INSTRUCTION = re.compile(
    r"^(Keep|Preserve|Protect|Secure|Guard|Build|Seek|Choose|Support|Maintain|Hold|Cultivate|Consolidate|Strengthen|"
    r"Decide|Make|Work|Care|Give|Honou?r|Foster|Draw|Gather|Respect|Safeguard|Learn|Shape|Guide|Expand|Avoid|Use|Judge|"
    r"Turn|Do|Consider|Let|Remember|Watch|Take|Bring|Win|Bind|Defend|Rule|Lead|Find|Open|Welcome|Sustain|Negotiate|"
    r"Prevent|Extend|Balance|Connect|Reward|Restore|Ensure|Never|Always|Begin|Start|Send|Raise|Gain|Earn)\b"
)


def opens_with_instruction(body: str) -> bool:
    return any(INSTRUCTION.match(s) for s in re.split(r"(?<=[.;:!?])\s+", body.replace("\n\n", " ")))


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def once(body: str, before: str, after: str, where: str) -> str:
    n = body.count(before)
    if n != 1:
        raise SystemExit(f"{where}: expected one occurrence of {before!r}, found {n}")
    return body.replace(before, after)


def respell(body: str, pairs) -> tuple[str, int]:
    total = 0
    for old, new in pairs:
        def sub(m, new=new):
            w = m.group(0)
            return new.capitalize() if w[0].isupper() else new

        body, n = re.subn(rf"\b{re.escape(old)}\b", sub, body, flags=re.I)
        total += n
    return body, total


def us_markers(body: str) -> list[str]:
    return sorted({m.lower() for m in US.findall(body)} - ALLOWED_Z)



EXPECTED_DESCRIPTION_COUNT = 65


def checked_actor_ids(rows, expected=None):
    """Check research-description coverage; never infer native/localization keys."""
    if not isinstance(rows, list) or len(rows) != EXPECTED_DESCRIPTION_COUNT:
        raise SystemExit("V3 requires exactly 65 unique description actors")
    actors = [row.get("actor_id") if isinstance(row, dict) else None for row in rows]
    if any(not isinstance(actor, str) or not actor for actor in actors) or len(set(actors)) != EXPECTED_DESCRIPTION_COUNT:
        raise SystemExit("V3 requires exactly 65 unique description actors")
    result = frozenset(actors)
    if expected is not None and result != expected:
        raise SystemExit("V3 output actor coverage differs from the pinned input")
    return result


def build(packet: Path):
    a_bytes = (packet / "ASSEMBLED-DESCRIPTIONS.json").read_bytes()
    e_bytes = (packet / "EDITS-V3.json").read_bytes()
    for name, raw in (("ASSEMBLED-DESCRIPTIONS.json", a_bytes), ("EDITS-V3.json", e_bytes)):
        if {"bytes": len(raw), "sha256": sha(raw)} != PINNED_INPUTS[name]:
            raise SystemExit(f"Pinned V3 replay input differs: {name}")
    assembled = json.loads(a_bytes.decode("utf-8"))
    edits = json.loads(e_bytes.decode("utf-8"))
    if assembled.get("count") != EXPECTED_DESCRIPTION_COUNT:
        raise SystemExit("V3 declared description count differs from 65")
    ids = checked_actor_ids(assembled["descriptions"])
    for section in ("amendments", "year_1180", "voice", "claim_tables_existing_twelve"):
        for actor in edits[section]:
            if actor not in ids:
                raise SystemExit(f"{section}: unknown actor {actor}")
    out_rows, changes, problems = [], [], []
    for d in assembled["descriptions"]:
        a = d["actor_id"]
        body = d["body"]
        applied = []
        for section in ("amendments", "year_1180", "voice"):
            for ed in edits[section].get(a, []):
                body = once(body, ed["before"], ed["after"], f"{a}/{section}")
                applied.append(section)
        body, n_spell = respell(body, edits["spelling"])
        if n_spell:
            applied.append(f"spelling x{n_spell}")
        n_rom = 0
        for old, new in edits["romanisation"]:
            n_rom += body.count(old)
            body = body.replace(old, new)
        if n_rom:
            applied.append(f"romanisation x{n_rom}")
        row = {k: v for k, v in d.items() if k not in ("checks",)}
        row["body"] = body
        table = edits["claim_tables_existing_twelve"].get(a)
        if table:
            if d["origin"]["group"] != "existing-twelve":
                raise SystemExit(f"{a}: claim table supplied for a non-existing-twelve row")
            known = {s["id"] for s in d["sources"]}
            for c in table["claims"]:
                for s in c["source_ids"]:
                    if s not in known:
                        raise SystemExit(f"{a}: claim cites unknown source {s}")
            row["claims"] = table["claims"]
            row["uncertainties"] = table["uncertainties"]
            applied.append("claim table")
        paras = [p for p in body.split("\n\n") if p.strip()]
        checks = {
            "words": len(body.split()),
            "characters": len(body),
            "paragraphs": len(paras),
            "ascii_only": body.isascii(),
            "third_person_only": not SECOND.search(body) and not opens_with_instruction(body),
            "names_year_1180": "1180" in body,
            "us_spelling_markers": us_markers(body),
            "has_claim_table": bool(row["claims"]),
        }
        row["checks"] = checks
        row["version"] = 3
        for key, ok in (
            ("three paragraphs", checks["paragraphs"] == 3),
            ("ASCII only", checks["ascii_only"]),
            ("third person", checks["third_person_only"]),
            ("names 1180", checks["names_year_1180"]),
            ("British spelling", not checks["us_spelling_markers"]),
            ("claim table", checks["has_claim_table"]),
        ):
            if not ok:
                problems.append(f"{a}: fails {key}")
        out_rows.append(row)
        changes.append(
            {
                "actor_id": a,
                "changed": body != d["body"],
                "applied": applied,
                "v1_body_sha256": sha(d["body"].encode("utf-8")),
                "v2_body_sha256": sha(body.encode("utf-8")),
                "v1_body": d["body"],
                "v2_body": body,
            }
        )
    checked_actor_ids(out_rows, ids)
    v2 = {
        "schema": "dlva-1180-playable-descriptions/3",
        "opening": assembled["opening"],
        "count": len(out_rows),
        "native_activation": False,
        "destination_keys_bound": False,
        "inputs": [
            {"path": "ASSEMBLED-DESCRIPTIONS.json", "bytes": len(a_bytes), "sha256": sha(a_bytes)},
            {"path": "EDITS-V3.json", "bytes": len(e_bytes), "sha256": sha(e_bytes)},
        ],
        "authority": edits["authority"],
        "descriptions": out_rows,
    }
    return v2, changes, problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--packet", required=True, type=Path)
    ap.add_argument("--output-new", required=True, type=Path)
    a = ap.parse_args()
    if a.output_new.exists():
        print("output directory already exists; refusing", file=sys.stderr)
        return 1
    v2, changes, problems = build(a.packet)
    reading = "\n\n".join(
        f"## {d['display_label_for_review']}  [{d['actor_id']}]\n\n{d['body']}" for d in v2["descriptions"]
    )
    out = {
        "DESCRIPTIONS-V3.json": json.dumps(v2, indent=1, ensure_ascii=False) + "\n",
        "CHANGES-V1-TO-V3.json": json.dumps(
            {
                "schema": "dlva-1180-playable-descriptions-changes/1",
                "changed": sum(c["changed"] for c in changes),
                "unchanged": sum(not c["changed"] for c in changes),
                "rows": changes,
            },
            indent=1,
            ensure_ascii=False,
        )
        + "\n",
        "DESCRIPTIONS-V3-READING-COPY.md": "# Summer 1180 playable descriptions, version 3, third person (inactive reading copy)\n\n"
        + reading
        + "\n",
    }
    val = {
        "schema": "dlva-1180-playable-descriptions-validation/3",
        "result": "PASS" if not problems else "FAIL",
        "problems": problems,
        "count": v2["count"],
        "outputs": [
            {"path": k, "bytes": len(v.encode("utf-8")), "sha256": sha(v.encode("utf-8"))} for k, v in out.items()
        ],
        "scope": "Every body: three paragraphs, ASCII only, is third person, names 1180, no listed US spelling, "
        "has a claim table. Structural only: not historical certification, not native display.",
    }
    out["VALIDATION-V3.json"] = json.dumps(val, indent=1, ensure_ascii=False) + "\n"
    a.output_new.mkdir(parents=True)
    for k, v in out.items():
        (a.output_new / k).write_bytes(v.encode("utf-8"))
    print(val["result"], v2["count"], "descriptions;", len(problems), "problems")
    return 0 if not problems else 2


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Held Mosul succession audit/fixture; no actor, flag, event or territory writer."""
import argparse
import hashlib
import json
from pathlib import Path
import re

FIXTURE_SHA256 = "0f8180b021422ab50d3474ac17be1c35046e95b1b96edf9e4b5846d6e825e2c6"
BASE = "e96e82b0108e099df3657edbe6884262c062cf0a"
TREE = "a49255f28b92663b9fbf606d27cf36aa2b9becbb"


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def validate_policy(f):
    if (f["base_commit"], f["base_tree"], f["selected_native_epoch"]) != (BASE, TREE, "Alpha 0.6"):
        raise ValueError("Wrong exact base or selected native epoch")
    r = f["historical_roles"]
    if r["Izz al-Din Masud"]["relationship_to_Ghazi_II"] != "brother" or r["Izz al-Din Masud"]["life_stage"] != "adult":
        raise ValueError("Mosul successor is the adult brother, not the minor son")
    if r["Mujahid al-Din Qaymaz"]["is_dynastic_successor_to_Mosul"]:
        raise ValueError("Qaymaz administration is not the dynastic ruler succession")
    son = r["Muizz al-Din Sanjar Shah"]
    if son["relationship_to_Ghazi_II"] != "son" or son["is_selected_successor_to_Mosul"]:
        raise ValueError("Sanjar Shah's separate Cizre grant is not the selected Mosul succession")
    if r["Sayf al-Din Ghazi II"]["death_source_date"] != "1180-06-29":
        raise ValueError("Reviewed published death date changed; no calendar/event conversion here")
    if son["exact_possession_date"] is not None or f["cizre"]["grant_possession_date"] is not None:
        raise ValueError("No exact physical possession date for the separate grant is established")
    if any(person["source_actor_binding"] is not None for person in r.values()):
        raise ValueError("Historical roles cannot repurpose current actors")
    if f["mosul"]["native_owner"] != "zengids_mosul" or f["mosul"]["historical_equivalence_of_Abi"] is not None:
        raise ValueError("Generic Abi is an unbound source carrier, not an equivalence rename")
    c = f["cizre"]
    if (c["scene_native_owner"], c["scene_creator"], c["base_faction_field"], c["crosswalk_owner"]) != ("slave", "mongols", "mongols", ""):
        raise ValueError("Cizre current scene owner must not be inferred from creator/base fields")
    if c["selected_historical_owner"] is not None:
        raise ValueError("This audit selects no territorial owner")
    if any(f[k] is not None for k in ["historical_to_native_actor_map", "native_heir_payload", "native_family_payload", "ownership_component"]):
        raise ValueError("Held historical mapping cannot acquire native payloads")
    if any(f["limits"].values()) or f["mosul"]["actor_or_flag_change"] is not None:
        raise ValueError("No native mutation or qualification is authorized")


def load_fixture(raw):
    if hashlib.sha256(raw).hexdigest() != FIXTURE_SHA256:
        raise ValueError("Unreviewed fixture bytes; preserve this version")
    f = json.loads(raw)
    validate_policy(f)
    return f


def owner_of_region(scene, region):
    headers = list(re.finditer(rb"^faction[ \t]+([a-z][a-z0-9_]*)[, \t]", scene, re.M))
    found = []
    for i, h in enumerate(headers):
        end = headers[i + 1].start() if i + 1 < len(headers) else len(scene)
        body = scene[h.start():end]
        if re.search(rb"^[ \t]*region[ \t]+" + region.encode() + rb"[ \t]*\r?$", body, re.M):
            found.append(h[1].decode())
    if len(found) != 1:
        raise ValueError("Expected one explicit containing faction for region")
    return found[0]


def verify_local(f, local):
    bodies = {}
    for role, expected in f["native_input_pins"].items():
        raw = Path(local["paths"][role]).read_bytes()
        if pin(raw) != expected:
            raise ValueError("Wrong exact native input: " + role)
        bodies[role] = raw
    scene = bodies["scene"]
    if owner_of_region(scene, "Mosul_Province") != "zengids_mosul" or owner_of_region(scene, "Cizre_Province") != "slave":
        raise ValueError("Actual containing owner differs")
    for actor in f["mosul"]["actors"]:
        start = actor["byte_offset"]
        record = scene[start:start + actor["record_pin"]["bytes"]]
        if pin(record) != actor["record_pin"] or record.splitlines()[0].decode() != actor["header"]:
            raise ValueError("Typed Mosul actor locator/record differs")
    cw_raw = bodies["crosswalk"]
    blob = hashlib.sha1(b"blob " + str(len(cw_raw)).encode() + b"\0" + cw_raw).hexdigest()
    if blob != f["crosswalk_git_blob_sha"]:
        raise ValueError("Current Git-tree crosswalk witness mismatch")
    row = next(r for r in json.loads(cw_raw) if r["source_region"] == "Cizre_Province")
    if row["index"] != 419 or row["owner"] != "":
        raise ValueError("Actual Cizre crosswalk row differs")
    lines = bodies["regions"].decode().splitlines()
    i = lines.index("Cizre_Province")
    if [x.strip() for x in lines[i:i + 4]] != ["Cizre_Province", "legion: LCizre", "Cizre", "mongols"]:
        raise ValueError("Actual Cizre base field differs")
    return {role: pin(raw) for role, raw in bodies.items()}


def report(f):
    return {"status": f["status"], "base_commit": f["base_commit"], "base_tree": f["base_tree"],
            "selected_native_epoch": f["selected_native_epoch"], "historical_roles": f["historical_roles"],
            "current_mosul_carriers": f["mosul"], "current_cizre": f["cizre"],
            "native_actor_mapping": None, "native_heir_payload": None,
            "native_ownership_component": None, "native_inputs_replayed": False,
            "engine_event_day": None, "native_tests": "NOT_RUN"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-inputs", type=Path, help="Optional existing read-only paths; no downloads or fallbacks")
    args = parser.parse_args()
    try:
        f = load_fixture((Path(__file__).parent / "fixture.json").read_bytes())
        r = report(f)
        if args.local_inputs:
            r["native_input_pins"] = verify_local(f, json.loads(args.local_inputs.read_bytes()))
            r["native_inputs_replayed"] = True
    except (ValueError, KeyError, OSError, StopIteration) as exc:
        print(json.dumps({"status": "REFUSED", "detail": str(exc)}, indent=2))
        return 2
    print(json.dumps(r, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

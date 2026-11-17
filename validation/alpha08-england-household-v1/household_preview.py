#!/usr/bin/env python3
"""Held two-person identity/name preview; never authors native scene or names."""
import argparse
import hashlib
import json
from pathlib import Path
import re

CONTRACT_SHA256 = "17941371184d429fd9da5dfa7e65d26fde6732e18e0ae46ee10a6bcef4acc9eb"
BASE_EVIDENCE_SHA256 = "681a1ee5c85c2abb5217f4d66d1084aae967413be1b4890851c8a17c68406311"


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def checked_json(raw, expected):
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("Unreviewed contract/base evidence; do not repin")
    return json.loads(raw)


def dictionary_rows(raw):
    if not raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        raise ValueError("Expected the witnessed UTF-16 dictionary body with BOM")
    result = {}
    for key in ("Henry", "of_Normandy", "Plantagenet"):
        rows = []
        for number, line in enumerate(raw.decode("utf-16").splitlines(), 1):
            match = re.fullmatch(r"\{" + key + r"\}(.*)", line)
            if match:
                rows.append((number, match[1]))
        if not rows:
            raise ValueError("Missing exact name dictionary key: " + key)
        values = sorted({value for _, value in rows})
        if len(values) != 1:
            raise ValueError("Conflicting values for repeated name key: " + key)
        result[key] = {"occurrences": len(rows), "distinct_values": values,
                       "lines": [number for number, _ in rows]}
    return result


def validate_policy(contract, base):
    if (base["base_commit"], base["base_tree"], base["selected_native_epoch"]) != (
            contract["base_commit"], contract["base_tree"], "Alpha 0.6"):
        raise ValueError("Mixed source base or selected native epoch")
    if [p["claim_id"] for p in contract["people"]] != ["ENG-01", "ENG-02"]:
        raise ValueError("Only the two reviewed historical identities belong in this preview")
    senior, junior = contract["people"]
    if senior["observed_native_name"] != "Henry of_Normandy" or senior["age_on_design_day"] != 47:
        raise ValueError("Existing senior-king receiver changed")
    if junior["source_actor_binding"] is not None or junior["observed_native_name"] is not None:
        raise ValueError("No native actor or placeholder is approved for the Young King")
    if any(p["approved_new_native_name"] is not None or p["new_native_heir_flag"] is not None
           for p in contract["people"]):
        raise ValueError("Historical kingship/succession does not authorize a native name or heir flag")
    if contract["historical_father_son_context"]["native_relative_line"] is not None:
        raise ValueError("No family graph is serialized by this identity contract")
    if any(contract["limits"].values()):
        raise ValueError("A held preview cannot acquire native or runtime authority")
    if base["dictionary_after_routes"]:
        raise ValueError("Changed name-provider context requires a separately reviewed successor")


def preview(contract_raw, base_raw):
    contract = checked_json(contract_raw, CONTRACT_SHA256)
    base = checked_json(base_raw, BASE_EVIDENCE_SHA256)
    validate_policy(contract, base)
    senior, junior = contract["people"]
    return {
        "status": "HELD_TWO_PERSON_OFFLINE_PREVIEW_NO_NATIVE_APPLICATION",
        "base_commit": contract["base_commit"], "base_tree": contract["base_tree"],
        "selected_native_epoch": base["selected_native_epoch"],
        "historical_design_only": contract["historical_design_only"],
        "people": [
            {"claim_id": senior["claim_id"], "historical_label": "Henry II — senior reigning king",
             "design_age": 47, "existing_native_name": senior["observed_native_name"],
             "existing_record_pin": contract["existing_leader"]["record_pin"],
             "illustrative_legacy_text": "Henry of Normandy",
             "approved_new_native_name": None, "new_native_heir_flag": None,
             "scope": "Retain existing reviewed leader; illustrative text is not observed engine display"},
            {"claim_id": junior["claim_id"], "historical_label": "Henry the Young King — crowned junior king",
             "design_age": 25, "existing_native_name": None, "source_actor_binding": None,
             "illustrative_legacy_text": junior["candidate_native_name_for_preview_only"],
             "candidate_convention": junior["candidate_convention"],
             "approved_new_native_name": None, "new_native_heir_flag": None,
             "scope": "Historical intended-successor context is distinct from native heir designation"}],
        "provider_disposition": {
            "current_name_pool": base["selected_pool"],
            "legacy_dictionary_witness": contract["legacy_dictionary_witness"],
            "repeated_keys": "Identical observed values; no uniqueness or native precedence claim",
            "effective_current_localization_provider": None,
            "smallest_remaining_evidence": contract["provider_rules"]["missing_current_evidence"],
        },
        "historical_father_son_context": contract["historical_father_son_context"],
        "placeholder_generals_repurposed": [], "active_family_change": None,
        "witness_bodies_replayed": False, "native_tests": "NOT_RUN", "target_status": "HELD",
        "guarded_future_scope": {
            "scene": "authoring/current-source36/data/world/maps/campaign/imperial_campaign/descr_strat.txt",
            "scene_preimage": contract["input_pins"]["scene"],
            "new_actor_name": None, "new_actor_host": None, "family_payload": None,
            "heir_payload": None, "name_provider_patch": None,
            "rules": "Keep senior leader and all placeholder actors/units; no old artificial fixture stacking; Integration alone selects a reviewed successor"},
    }


def verify_local_witnesses(report, contract, local_inputs):
    bodies = {}
    for role, expected in contract["input_pins"].items():
        raw = Path(local_inputs["paths"][role]).read_bytes()
        if pin(raw) != expected:
            raise ValueError("Wrong exact read-only witness body: " + role)
        bodies[role] = raw
    leader = contract["existing_leader"]
    record = bodies["scene"][leader["byte_offset"]:leader["byte_offset"] + leader["record_pin"]["bytes"]]
    if pin(record) != leader["record_pin"] or record.splitlines()[0].decode() != leader["header"]:
        raise ValueError("Actual retained leader record differs")
    # Read the exact English pool, not a matching token in another faction.
    pool = bodies["pool"]
    blocks = list(re.finditer(rb"^faction:[ \t]+([^\s]+)", pool, re.M))
    i = next(i for i, m in enumerate(blocks) if m[1] == b"england")
    english = pool[blocks[i].start():blocks[i + 1].start()]
    counts = {token: len(re.findall(rb"^[ \t]+" + token.encode() + rb"[ \t]*$", english, re.M))
              for token in ["Henry", "Plantagenet", "of_Normandy"]}
    if counts != {"Henry": 8, "Plantagenet": 1, "of_Normandy": 0}:
        raise ValueError("English name-pool witness changed")
    for role in ["root_dictionary", "english_dictionary"]:
        if dictionary_rows(bodies[role]) != contract["legacy_dictionary_witness"]:
            raise ValueError("Dictionary key/value/multiplicity witness changed: " + role)
    report["witness_bodies_replayed"] = True
    report["witness_input_pins"] = {role: pin(raw) for role, raw in bodies.items()}
    report["english_pool_token_counts"] = counts
    # Even a positive witness replay cannot select a current physical provider.
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-inputs", type=Path,
                        help="Optional explicit local-only witness locator JSON; never downloads a body")
    args = parser.parse_args()
    root = Path(__file__).parent
    try:
        contract_raw = (root / "contract.json").read_bytes()
        result = preview(contract_raw, (root / "base-evidence.json").read_bytes())
        if args.local_inputs:
            result = verify_local_witnesses(result, json.loads(contract_raw),
                                            json.loads(args.local_inputs.read_bytes()))
    except (ValueError, OSError, KeyError, StopIteration) as exc:
        print(json.dumps({"status": "REFUSED", "detail": str(exc)}, indent=2))
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

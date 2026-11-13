"""Verify available sparse proposal bodies without inventing a foundation.

Only reads the transferred packet and selected published dependency metadata.
It never creates missing payloads, invokes original producers, or installs.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def inverse_and_replay(after, before_pin, spans):
    delta, inverse, last = 0, [], 0
    for span in sorted(spans, key=lambda r: r["offset"]):
        offset = span["offset"]
        old, new = bytes.fromhex(span["old_hex"]), bytes.fromhex(span["new_hex"])
        assert offset >= last, "overlapping original-offset spans"
        inverse.append((offset + delta, new, old))
        delta += len(new) - len(old)
        last = offset + len(old)
    before = bytearray(after)
    for offset, old, new in reversed(inverse):
        assert before[offset:offset + len(old)] == old, "inverse span preimage mismatch"
        before[offset:offset + len(old)] = new
    assert (pin(before) == before_pin if before_pin is not None else before == b""), "inverse identity mismatch"
    replay = bytearray(before)
    for span in sorted(spans, key=lambda r: r["offset"], reverse=True):
        offset = span["offset"]
        old, new = bytes.fromhex(span["old_hex"]), bytes.fromhex(span["new_hex"])
        assert replay[offset:offset + len(old)] == old, "forward span preimage mismatch"
        replay[offset:offset + len(old)] = new
    assert replay == after, "forward identity mismatch"


def audit(packet, source):
    read_json = lambda p: json.loads(p.read_bytes())
    recipe = packet / "candidate/recipe"
    selection = read_json(recipe / "beta-selection.json")
    grouped = defaultdict(list)
    for declaration in selection["components"]:
        raw = (recipe / declaration["path"]).read_bytes()
        assert pin(raw)["sha256"] == declaration["sha256"]
        component = json.loads(raw)
        for target in component["targets"]:
            grouped[target["path"]].append(target)
    expected_before = read_json(packet / "oracle/EXPECTED-BEFORE-38.json")
    expected_after = read_json(packet / "oracle/EXPECTED-TARGETS-38.json")
    assert len(selection["components"]) == 10
    assert set(grouped) == set(expected_before) == set(expected_after)
    actual_files = {p.relative_to(packet / "candidate/payload").as_posix(): p
                    for p in (packet / "candidate/payload").rglob("*") if p.is_file()}
    retained = read_json(packet / "candidate/PRESERVED-BASE43-TARGETS.json")["files"]
    assert len(actual_files) == 31 and len(retained) == 7
    assert set(actual_files).isdisjoint(retained)
    assert set(actual_files) | set(retained) == set(grouped)
    proof = []
    for name, targets in sorted(grouped.items()):
        assert all(t["before"] == expected_before[name] for t in targets)
        if name in actual_files:
            raw = actual_files[name].read_bytes()
            assert pin(raw) == expected_after[name]
            inverse_and_replay(raw, expected_before[name], [s for t in targets for s in t["spans"]])
            proof.append({"path": name, "before": expected_before[name], "after": pin(raw), "result": "EXACT_IN_MEMORY_INVERSE_AND_FORWARD"})
        else:
            assert retained[name] == expected_after[name]
    asset_root = packet / "candidate/asset-projection"
    asset_files = {p.relative_to(asset_root).as_posix(): pin(p.read_bytes())
                   for p in asset_root.rglob("*") if p.is_file()}
    assert asset_files == read_json(packet / "oracle/EXPECTED-ASSETS-348.json")
    assert len(asset_files) == len({p.casefold() for p in asset_files}) == 348
    provenance = read_json(packet / "candidate/SOURCE-COMPOSITION-PROVENANCE.json")["assets"]
    assert len(provenance) == 348
    origins = Counter(row["origin"] for row in provenance)
    assert origins == {"feature-original-126": 126, "basic650-current-222": 222}
    original_set, basic_set = set(), set()
    for row in provenance:
        target = row["successor_target"]
        original = row["original_row"]
        identity = original["fingerprint"] if row["origin"] == "feature-original-126" else {k: original[k] for k in ("bytes", "sha256")}
        assert asset_files[target] == identity
        (original_set if row["origin"] == "feature-original-126" else basic_set).add(target)
    basic_pins = read_json(source / "profiles/1180-basic650-towns2-source/ASSET-TARGET-PINS.json")
    assert {r["path"] for r in basic_pins} == basic_set
    assert all(asset_files[r["path"]] == {k: r[k] for k in ("bytes", "sha256")} for r in basic_pins)
    assert original_set.isdisjoint(basic_set)
    addition_rows = read_json(recipe / "beta-external-additions.json")["files"]
    assert len(addition_rows) == 348
    assert {r["target"]: r["fingerprint"] for r in addition_rows} == asset_files
    projection = read_json(packet / "candidate/PROJECTED-FULL-MANIFEST.json")
    oracle_projection = read_json(packet / "oracle/EXPECTED-FULL-MANIFEST-19064.json")
    # Oracle may wrap the canonical map with its binding, preserve its actual shape.
    if "manifest" in oracle_projection:
        oracle_projection = oracle_projection["manifest"]
    assert projection["manifest"] == oracle_projection
    assert len(projection["manifest"]) == 19064
    assert not projection["actual_full_runtime_verified"]
    return {
        "schema": "dlva-cloud-sparse-feature-audit/1",
        "result": "PASS_AVAILABLE_BYTES_ONLY",
        "components": 10, "target_declarations": sum(map(len, grouped.values())), "unique_targets": 38,
        "materialized_targets_independent_inverse_and_replay": len(proof), "proof": proof,
        "retained_reference_metadata_exact": 7, "retained_reference_bodies_tested": False,
        "absence_proof": "Inverse yields empty for declared additions; actual original filesystem absence is not observed in cloud.",
        "physical_assets": 348, "physical_asset_bytes": sum(r["bytes"] for r in asset_files.values()),
        "asset_origins": dict(origins), "disjoint_exact_126_plus_222": True,
        "projected_manifest_exact_to_transferred_oracle": True, "projected_files": 19064,
        "full_foundation_or_runtime_verified": False, "native_tests": "NOT_RUN_CLOUD",
        "original_payloads_mutated": False,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--packet", type=Path, required=True)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--receipt-new", type=Path, required=True)
    a = p.parse_args()
    result = audit(a.packet, a.source)
    with a.receipt_new.open("x") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(json.dumps({k: v for k, v in result.items() if k != "proof"}, indent=2))

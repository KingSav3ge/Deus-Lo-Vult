"""Scratch Apply/Undo for one explicit Imperial Vitoria owner expectation."""

import argparse
import json
from pathlib import Path
import re
import runpy
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import current_authoring
from export_current_authoring_source import TARGET_MAP, render_opening_delta
import opening_sovereign
from receiver_prague_contract_v3 import inspect_current_scene


SCENARIO = "imperial-summer-1180"
EXPECTATION = (SCENARIO, opening_sovereign.TARGET, "849", "castile", "navarre")
REFERENCE = "1180-06-14"
CROSSWALK = "RUNTIME-REGION-CROSSWALK.json"
EDITING = "authoring/current-source36/data/world/maps/campaign/Ascendance_Editing/descr_strat.txt"
MAP = "authoring/current-source36/data/world/maps/base/map_regions.tga"
EDU = "authoring/current-source36/data/export_descr_unit.txt"
NAMES = "authoring/current-source36/data/descr_names.txt"
AI_MAP = "Ascendance_AI/canonical_mapping.json"
AI_PROFILES = "Ascendance_AI/personalities.json"
AI_DB = "authoring/current-source36/data/descr_campaign_ai_db_ex.xml"
PAIR = "integration/iberia-paired-opening-v1/receiver.py"
PROTECTED = {
    CROSSWALK: (1096498, "2ff14bfaf732423d78d0412df0fca894049aa1274f654e8a6745570bf5db5283"),
    EDITING: (72091, "0de1582081d44153ef80f0810cfb8c85d402b32ec18a52b7cd0d7cbaea539fa8"),
    MAP: (15708018, "411617c7178f2902503d744585d2e603da745d464da8a2da66c837799924f5e7"),
    "authoring/current-source36/data/world/maps/base/descr_regions.txt":
        (473920, "f7ef914f8dc8a77733356791dc3a00c5ca4cb22a2c545e73f536896cfa51fc82"),
    PAIR: (7448, "dfbe4a22d5275f1b313db13ce13c46c5a5ef02f20c98378c7dd3a0589cd978fc"),
    "tools/receiver_prague_contract_v3.py":
        (27463, "59fccd062b38cec71d2ef51ef66ebcca066b2db77b17a8a80424639c8bca75ce"),
}
SOURCE = (
    (536248, "418f8f622f78d91882d94dae26e2727e273385348d185a38d7d5e046ff774fa2"),
    (536248, "695bd986daea8e27ae761697f587eec4cf0175cbf31d4e556562f68a9ebef541"),
)
EXPORTED = (
    (536256, "9705506c70299fc191ba5ae5397202c3b50d5a1d5a12ed115f240c864e94fb4a"),
    (536256, "e577f8cb94ad44dbb9d1366e673e4093e95f6054cc14735391e98434b668758b"),
)
# Castile settlement start/end, Castile resident and army start/end,
# Navarre settlement insertion and Navarre character insertion.
BOUNDS = (500961, 501152, 501594, 501699, 512878, 513074)
RECORDS = {
    1: (191, "77f981f173488ff03f109347fb63d9412aff5425ed6bec7f010c2cf5cd3690f4"),
    3: (105, "c3a5adefb93a427d160a18bdcc7216f7e34425e9f2c2c562d006131e9b5c84ac"),
}


def verify(body, expected, label):
    if opening_sovereign.fingerprint(body) != {"bytes": expected[0], "sha256": expected[1]}:
        raise ValueError(f"Unexpected {label} size or SHA-256")


def require_expectation(expectation):
    if expectation != EXPECTATION:
        raise ValueError("Requires the exact Imperial Summer 1180 Vitoria #849 castile-to-navarre expectation")


def replay(body, *, exported=False, inverse=False):
    """Move the entire settlement and actor/army records without editing either."""
    pre, post = EXPORTED if exported else SOURCE
    verify(body, post if inverse else pre, "Vitoria scene preimage")
    shift = EXPORTED[0][0] - SOURCE[0][0] if exported else 0
    boundaries = (0, *(n + shift for n in BOUNDS), pre[0])
    sizes = [end - start for start, end in zip(boundaries, boundaries[1:])]
    order = (0, 2, 4, 1, 5, 3, 6)
    pieces = [b""] * len(order)
    pos = 0
    for index in order if inverse else range(len(order)):
        pieces[index] = body[pos:pos + sizes[index]]
        pos += sizes[index]
    for index, pin in RECORDS.items():
        verify(pieces[index], pin, "exact Vitoria seat or Alvaro army record")
        if body.count(pieces[index]) != 1:
            raise ValueError("Duplicate Vitoria or Alvaro record")
    result = b"".join(pieces[index] for index in (range(len(order)) if inverse else order))
    verify(result, pre if inverse else post, "Vitoria scene postimage")
    return result


def receiver_check(scene, crosswalk_raw, ids, edu_names, mapping, profiles, ai_xml,
                   *, expectation=None, base=None):
    """Apply the stock owner gate, with one exact scenario expectation if selected."""
    verify(crosswalk_raw, PROTECTED[CROSSWALK], "historical crosswalk")
    rows = json.loads(crosswalk_raw)
    if expectation is None:
        return inspect_current_scene(scene, ids, "slave", edu_names, rows, mapping, profiles, ai_xml)
    require_expectation(expectation)
    if base is None or replay(base, exported=True) != scene:
        raise ValueError("Vitoria owner expectation does not match the exact exported scene")
    candidates = [row for row in rows if row["index"] == 849 or row["region"] == "Vitoria_Province"]
    if (len(candidates) != 1 or candidates[0]["index"] != 849
            or candidates[0]["region"] != "Vitoria_Province" or candidates[0]["owner"] != "castile"
            or candidates[0]["city_game_xy"] != [2340, 977] or candidates[0]["active"] is not True):
        raise ValueError("Exact historical Vitoria seat identity differs")
    prior, before = inspect_current_scene(base, ids, "slave", edu_names, rows, mapping, profiles, ai_xml)
    # Only the expected owner for the exact inspected scenario is derived here.
    # All persisted metadata and the stock reader continue to use the historical row.
    expected_rows = [dict(row, owner="navarre") if row is candidates[0] else row for row in rows]
    after, counts = inspect_current_scene(scene, ids, "slave", edu_names, expected_rows, mapping, profiles, ai_xml)
    if (before != counts or "Vitoria_Province" not in prior["castile"]["settlement_regions"]
            or "Vitoria_Province" not in after["navarre"]["settlement_regions"]):
        raise ValueError("Vitoria scene ownership or coverage differs")
    return after, counts


def stage(root, *, expectation, restore_from=None):
    require_expectation(expectation)
    root = root.resolve(strict=True)
    _, manifest, selected, _ = current_authoring.inspect(root)
    def read(path):
        return current_authoring.path(root, path).read_bytes()
    protected = {path: read(path) for path in PROTECTED}
    for path, expected in PROTECTED.items():
        verify(protected[path], expected, path)
    pair = runpy.run_path(str(current_authoring.path(root, PAIR)))
    original, pair_proof = pair["stage"](root, scenario=SCENARIO)
    forward = replay(original)
    inverse = replay(forward if restore_from is None else restore_from, inverse=True)
    if inverse != original:
        raise ValueError("Vitoria source inverse differs from the normalized pair")
    bodies = {manifest["files"][name]["repository_path"]: selected[name] for name in
              (TARGET_MAP, opening_sovereign.TARGET, opening_sovereign.COMPONENT)}
    target, baseline, _ = render_opening_delta(
        bodies, campaigns_scene=original, campaigns_pin=pair_proof["campaigns_scene_pin"],
        opening_reference=REFERENCE)
    output, exported, binding = render_opening_delta(
        bodies, campaigns_scene=forward, campaigns_pin=opening_sovereign.fingerprint(forward),
        opening_reference=REFERENCE)
    if output != target or replay(exported, exported=True, inverse=True) != baseline:
        raise ValueError("Vitoria stock-export inverse differs")
    edu = read(EDU)
    peasants = re.findall(rb"(?ms)^type[ \t]+Peasants[ \t]*\r?\n(.*?)(?=^type[ \t])", edu)
    if len(peasants) != 1 or not re.search(
            rb"(?m)^ownership[ \t]+[^\r\n]*\bnavarre\b", peasants[0]):
        raise ValueError("Navarre is not eligible for the existing Peasants company")
    navarre_names = re.findall(rb"(?ms)^faction:[ \t]+navarre[ \t]*\r?\n(.*?)(?=^faction:|\Z)", read(NAMES))
    if len(navarre_names) != 1 or not re.search(rb"(?m)^[ \t]*Alvaro[ \t]*\r?$", navarre_names[0]):
        raise ValueError("Navarre name pool does not contain the existing Alvaro label")
    ids = {row.decode() for row in re.findall(rb"(?m)^faction[ \t]+([a-z0-9_]+)[ \t]*,", baseline)}
    edu_names = {row.strip().decode("cp1252") for row in re.findall(rb"(?m)^type[ \t]+([^\r\n]+)", edu)}
    _, counts = receiver_check(exported, protected[CROSSWALK], ids, edu_names, json.loads(read(AI_MAP)),
                               json.loads(read(AI_PROFILES)), read(AI_DB), expectation=expectation, base=baseline)
    return (forward if restore_from is None else inverse), {
        "expectation": {"scenario": SCENARIO, "scene": opening_sovereign.TARGET,
                        "region_id": 849, "before": "castile", "after": "navarre"},
        "exported_scene_pin": binding["built_postimage"], "counts": counts,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--expect-owner", nargs=5, required=True,
                        metavar=("SCENARIO", "SCENE", "ID", "BEFORE", "AFTER"))
    parser.add_argument("--output-new", type=Path)
    parser.add_argument("--restore-from", type=Path)
    args = parser.parse_args()
    try:
        expectation = tuple(args.expect_owner)
        require_expectation(expectation)
        root = args.root.resolve(strict=True)
        if args.output_new is not None and args.output_new.resolve().is_relative_to(root):
            raise ValueError("Output must be outside the source tree")
        from_bytes = args.restore_from.read_bytes() if args.restore_from is not None else None
        result, evidence = stage(root, expectation=expectation, restore_from=from_bytes)
        if args.output_new is not None:
            with args.output_new.open("xb") as f:
                f.write(result)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"HOLD: {exc}\n")
    print(json.dumps({"status": "PASS_VITORIA_SOURCE_ONLY", "output": opening_sovereign.fingerprint(result),
                      "native_qualified": False, **evidence}))


if __name__ == "__main__":
    main()

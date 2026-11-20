"""Stage or verify one reversible scene overlay on the installed seven-file baseline."""

import argparse
from dataclasses import dataclass
import os
from pathlib import Path
import re
import sys

import assemble as a
from stage_msi import ACCEPTANCE_PIN, cold_map


SOURCE = {
    "commit": "f19c79d5637adb854266e4730cc0d0cc99bc39fc",
    "tree": "23723a70d575e2b0b01d6ade05a5f0427f59ba0b",
}
PLAN_SCHEMA = "dlva-installed-scene-successor/1"
EDIT_SCHEMA = "dlva-scene-byte-edits/1"
LANES = {"Campaigns", "Factions"}


@dataclass(frozen=True)
class Edit:
    offset: int
    old: bytes
    new: bytes
    lane: str


def deployed_pins(toolkit):
    accepted = a.parse(a.read(toolkit/"ACCEPTANCE.json", ACCEPTANCE_PIN))
    targets = accepted["runtime_targets"]
    retained = accepted["retained_without_overlay"]
    a.require(targets.keys() == {a.SCENE, a.GUILD, a.HEIGHT, *a.FE48_TARGETS}
              and retained.keys() == {a.NAMES, a.AUDIO, *a.ALPHA10_TABLES},
              "Installed baseline acceptance scope differs")
    return {path: a.checked_pin(row["after"]) for path, row in targets.items()} | retained


def decode_span(value):
    a.require(type(value) is str and re.fullmatch(r"(?:[0-9a-f]{2})*", value) is not None,
              "Scene edits require lowercase hexadecimal bytes")
    return bytes.fromhex(value)


def ordered_edits(edits):
    ordered = sorted(edits, key=lambda edit: edit.offset)
    for previous, current in zip(ordered, ordered[1:]):
        a.require(current.offset > previous.offset and current.offset >= previous.offset + len(previous.old),
                  f"Overlapping or same-offset scene edits at {previous.offset} and {current.offset}"
                  f" ({previous.lane}, {current.lane})")
    return ordered


def apply_edits(body, edits):
    """Build from source-relative spans and derive the output-relative inverse."""
    parts, inverse = [], []
    cursor = shift = 0
    for edit in edits:
        end = edit.offset + len(edit.old)
        a.require(cursor <= edit.offset <= end <= len(body) and body[edit.offset:end] == edit.old,
                  f"Exact predecessor bytes differ at {edit.offset} ({edit.lane})")
        parts.extend((body[cursor:edit.offset], edit.new))
        inverse.append(Edit(edit.offset + shift, edit.new, edit.old, edit.lane))
        shift += len(edit.new) - len(edit.old)
        cursor = end
    parts.append(body[cursor:])
    return b"".join(parts), inverse


def reversible(body, edits):
    after, inverse = apply_edits(body, ordered_edits(edits))
    restored, _ = apply_edits(after, inverse)
    a.require(restored == body, "Scene inverse differs from the exact predecessor")
    return after


def parse_lane(raw, lane, body, before):
    packet = a.parse(raw)
    a.require(type(packet) is dict and packet.keys() == {"schema", "lane", "target", "before", "after", "edits"}
              and packet["schema"] == EDIT_SCHEMA and packet["lane"] == lane and packet["target"] == a.SCENE,
              f"Wrong scene edit packet for {lane}")
    a.require(a.checked_pin(packet["before"]) == before, f"{lane} predecessor pin differs")
    a.require(type(packet["edits"]) is list and packet["edits"], f"{lane} scene edits missing")
    edits = []
    for row in packet["edits"]:
        a.require(type(row) is dict and row.keys() == {"offset", "before_hex", "after_hex"}
                  and type(row["offset"]) is int and row["offset"] >= 0, f"Invalid scene edit for {lane}")
        old, new = decode_span(row["before_hex"]), decode_span(row["after_hex"])
        a.require(old != new, f"Empty or unchanged scene edit for {lane}")
        edits.append(Edit(row["offset"], old, new, lane))
    after = a.checked_pin(packet["after"])
    a.require(after != before and a.pin(reversible(body, edits)) == after,
              f"{lane} standalone scene postimage differs")
    return edits, after


def compose(plan, inputs, before_body, installed_pin):
    a.require(type(plan) is dict and plan.keys() == {"schema", "source", "predecessor", "lanes"}
              and plan["schema"] == PLAN_SCHEMA and plan["source"] == SOURCE, "Wrong successor scene plan")
    a.require(a.checked_pin(plan["predecessor"]) == installed_pin and a.pin(before_body) == installed_pin,
              "Plan requires the exact installed predecessor scene")
    lanes = plan["lanes"]
    a.require(type(lanes) is dict and lanes and lanes.keys() <= LANES, "Expected Campaigns and/or Factions")
    evidence, merged = {}, []
    for lane, entry in sorted(lanes.items()):
        edits, after = parse_lane(a.input_file(inputs, entry), lane, before_body, installed_pin)
        evidence[lane] = {"packet": entry, "standalone_after": after, "edits": len(edits)}
        merged.extend(edits)
    after_body = reversible(before_body, merged)
    a.require(after_body != before_body, "Combined scene has no byte changes")
    return after_body, evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("stage", "verify"))
    for option in ("base", "base-map", "plan", "admissions", "out"):
        parser.add_argument("--"+option, type=Path, required=True)
    parser.add_argument("--base-map-sha256", required=True)
    parser.add_argument("--plan-sha256", required=True)
    args = parser.parse_args()
    try:
        toolkit = a.directory(Path(__file__).absolute().parent)
        base, inputs = a.directory(args.base), a.directory(args.admissions)
        out = Path(os.path.abspath(args.out))
        a.directory(out.parent)
        a.disjoint(toolkit, base, inputs, out)
        if args.operation == "stage":
            a.require(not os.path.lexists(out), "Fresh successor output required")
        else:
            a.directory(out)
        plan_path, map_path = (Path(os.path.abspath(path)) for path in (args.plan, args.base_map))
        for file in (plan_path, map_path):
            a.disjoint(base, out, file)
        raw_plan = a.read(plan_path)
        a.require(a.digest(args.plan_sha256) and a.pin(raw_plan)["sha256"] == args.plan_sha256,
                  "Successor plan SHA-256 differs")
        local_map = cold_map(a.check_basemap(a.read(map_path), args.base_map_sha256))
        installed = deployed_pins(toolkit)
        for path, pin in installed.items():
            a.require(local_map.get(path) == pin, f"Installed baseline pin differs: {path}")
        a.inventory(base, local_map)
        before_body = a.read(a.target(base, a.SCENE), installed[a.SCENE])
        after_body, evidence = compose(a.parse(raw_plan), inputs, before_body, installed[a.SCENE])
        after_pin = a.pin(after_body)
        receipt = {
            "schema": PLAN_SCHEMA,
            "source": SOURCE,
            "plan_sha256": args.plan_sha256,
            "baseline_file_map_sha256": args.base_map_sha256,
            "candidate_file_map": a.pin(a.json_bytes(local_map | {a.SCENE: after_pin})),
            "baseline_guards": installed,
            "lanes": evidence,
            "changes": {a.SCENE: {"before": installed[a.SCENE], "after": after_pin}},
            "inverse": "EXACT_INSTALLED_SCENE",
            "native": "NOT_RUN",
        }
        if args.operation == "stage":
            a.stage(out, {a.SCENE: (before_body, after_body)}, receipt)
        a.inventory(out, a.expected_files(receipt))
    except (KeyError, TypeError, AttributeError, OSError, ValueError) as error:
        print(f"HOLD: {error}", file=sys.stderr)
        return 2
    print(a.json_bytes({"status": "PASS_SUCCESSOR_SCENE_OVERLAY", "scene": after_pin,
                        "receipt": a.pin(a.json_bytes(receipt)), "native": "NOT_RUN"}).decode(), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

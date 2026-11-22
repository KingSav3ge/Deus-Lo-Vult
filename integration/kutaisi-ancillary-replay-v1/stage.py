"""Stage or reverse the reviewed Kutaisi ancillary operand in scratch."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

PROFILE = Path("authoring/current-source36/data/world/maps")
CAMPAIGNS = PROFILE / "campaign"
PATHS = {
    "regions": (PROFILE / "base/descr_regions.txt", 473920,
                "f7ef914f8dc8a77733356791dc3a00c5ca4cb22a2c545e73f536896cfa51fc82"),
    "imperial": (CAMPAIGNS / "imperial_campaign/descr_strat.txt", 536290,
                 "afd192ccb19fcbd810ff0eaf3513cb812f8f6995b484611030cb7a4406643a22"),
    "editing": (CAMPAIGNS / "Ascendance_Editing/descr_strat.txt", 72091,
                "0de1582081d44153ef80f0810cfb8c85d402b32ec18a52b7cd0d7cbaea539fa8"),
    "crosswalk": (Path("RUNTIME-REGION-CROSSWALK.json"), 1096498,
                  "2ff14bfaf732423d78d0412df0fca894049aa1274f654e8a6745570bf5db5283"),
}
BEFORE = (743687, "3abcd0b007db7bc2706b83d1cb358cfdd77ce9092dd76c62b655d338e312fa47")
AFTER = (743688, "f73a149b6fc8b6330b4534f90208ade78c0e6cb4111560a5db2db4cf7abb1d2f")
BLOCK_BEFORE = (456, "d5459f24c558e7890a1235285df2a79d07d27861e4477ad03f17838ae133524b")
BLOCK_AFTER = (457, "f2fc2926ed2382a0fc2dd3dfe6b2e2f21d04ee5ba02290c7f9efd8583038dbed")
TRIGGER = b"Trigger ren_kutais\r\n"
NEXT_TRIGGER = b"Trigger ren_narbonne\r\n"
OPERAND = b"\tand SettlementName "
OFFSET = 388328
REGION = b"Kutaisi_Province"
OLD = b"Kutais"
NEW = b"Kutaisi"
REGION_SEAT = re.compile(rb"(?m)^([A-Za-z0-9_]+)\r?\n[ \t]+legion:[^\r\n]+\r?\n[ \t]+([^\r\n]+)\r?$")
SCENE_REGION = re.compile(rb"(?m)^[ \t]+region[ \t]+" + REGION + rb"[ \t]*\r?$")
OPENING_SEAT = re.compile(
    rb"(?m)^settlement\r?\n\{\r?\n[ \t]+level[^\r\n]+\r?\n"
    rb"[ \t]+region[ \t]+" + REGION + rb"[ \t]*\r?$"
)


def fingerprint(body):
    return len(body), sha256(body).hexdigest()


def verify_opening(seats, imperial, editing, crosswalk):
    pairs = REGION_SEAT.findall(seats)
    if ([pair for pair in pairs if pair[0] == REGION or pair[1] in (OLD, NEW)]
            != [(REGION, NEW)]):
        raise ValueError("Kutaisi region/settlement definition is missing or ambiguous")
    for name, scene in (("Imperial", imperial), ("Editing", editing)):
        if len(SCENE_REGION.findall(scene)) != 1 or len(OPENING_SEAT.findall(scene)) != 1:
            raise ValueError(f"{name} opening seat is missing or ambiguous")
    rows = [row for row in json.loads(crosswalk)
            if row["index"] == 368 or row["region"] == REGION.decode()
            or row["settlement"] in (OLD.decode(), NEW.decode())]
    if (len(rows) != 1 or rows[0]["index"] != 368 or rows[0]["region"] != REGION.decode()
            or rows[0]["settlement"] != NEW.decode() or rows[0]["active"] is not True):
        raise ValueError("Stable region 368 binding is missing or ambiguous")


def verify_readset(root):
    evidence = {}
    for name, (relative, size, sha) in PATHS.items():
        path = root / relative
        if not path.resolve().is_relative_to(root):
            raise ValueError(f"Evidence path escapes source root: {relative}")
        body = path.read_bytes()
        if fingerprint(body) != (size, sha):
            raise ValueError(f"Evidence size or SHA-256 differs: {relative}")
        evidence[name] = body
    verify_opening(evidence["regions"], evidence["imperial"],
                   evidence["editing"], evidence["crosswalk"])


def change(body, reverse=False):
    before, after = (AFTER, BEFORE) if reverse else (BEFORE, AFTER)
    block_before, block_after = (BLOCK_AFTER, BLOCK_BEFORE) if reverse else (BLOCK_BEFORE, BLOCK_AFTER)
    old, new = (NEW, OLD) if reverse else (OLD, NEW)
    if fingerprint(body) != before:
        raise ValueError("Exact input size or SHA-256 differs for this direction")
    if body.count(TRIGGER) != 1:
        raise ValueError("Reviewed trigger is missing or ambiguous")
    start = body.index(TRIGGER)
    end = body.find(NEXT_TRIGGER, start)
    old_line = OPERAND + old + b"\r\n"
    line_start = OFFSET - len(OPERAND)
    if (not start < line_start < end or fingerprint(body[start:end]) != block_before
            or body[line_start:line_start + len(old_line)] != old_line):
        raise ValueError("Reviewed trigger or operand span differs")
    candidate = body[:OFFSET] + new + body[OFFSET + len(old):]
    new_end = end + len(new) - len(old)
    if fingerprint(candidate) != after or fingerprint(candidate[start:new_end]) != block_after:
        raise ValueError("Generated candidate or inverse differs")
    return candidate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_root", type=Path)
    parser.add_argument("mode", choices=("forward", "reverse"))
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output-new", type=Path, help="Absent scratch path outside the source checkout")
    args = parser.parse_args()
    try:
        root = args.source_root.resolve(strict=True)
        verify_readset(root)
        body = args.input.read_bytes()
        reverse = args.mode == "reverse"
        candidate = change(body, reverse)
        if change(candidate, not reverse) != body:
            raise ValueError("Round trip differs")
        if args.output_new is not None:
            if args.output_new.resolve().is_relative_to(root):
                raise ValueError("Output must be outside the source checkout")
            with args.output_new.open("xb") as output:
                output.write(candidate)
    except (ValueError, OSError) as error:
        parser.exit(2, f"HOLD: {error}\n")
    size, digest = fingerprint(candidate)
    print(f"PASS {args.mode}, {size} bytes, SHA-256 {digest}")


if __name__ == "__main__":
    main()

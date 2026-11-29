"""Verify the native Eberhard migration and unchanged region-owner controls."""
import argparse
import hashlib
import json
import re
from pathlib import Path

ROW = re.compile(r"(?m)^New Character - Faction\(holy_roman_empire\) general\(General Eberhard\)\r?$")
DIET = re.compile(r"(?m)^New Character - Faction\(holy_roman_empire\) general\(General Dietrich\)\r?$")
ARMY = re.compile(r"(?m)^attaching army\([a-f0-9]+:holy_roman_empire\) to region\((\d+)\)\r?$")
OWNERS = ("attaching region Utrecht_Province(341) to faction(flanders)",
          "attaching region Siatutanda_Province(354) to faction(holy_roman_empire)")
BAD = "trying to attach a non-spy Eberhard(holy_roman_empire) to settlement Utrecht(flanders) which is invalid."

def read(p, want):
    raw = p.read_bytes()
    if hashlib.sha256(raw).hexdigest() != want:
        raise ValueError("unexpected native log")
    return raw.decode("utf-8", "replace")

def actor_regions(log, actor):
    results = []
    for found in actor.finditer(log):
        # Bound the witness to this character creation rather than borrowing a later stack.
        remaining = log[found.end():found.end()+1100]
        block = remaining.split("New Character - Faction(", 1)[0]
        hit = ARMY.search(block)
        if not hit:
            raise ValueError("actor created without a region attachment witness")
        results.append(int(hit[1]))
    if not results:
        raise ValueError("actor creation witness is absent")
    return results

def compare(a, b):
    before = actor_regions(a, ROW)
    after = actor_regions(b, ROW)
    for name in OWNERS:
        if a.count(name) < 2 or b.count(name) < 2:
            raise ValueError("one opening region ownership witness is missing")
    d_a, d_b = actor_regions(a, DIET), actor_regions(b, DIET)
    if set(d_a) != {354} or set(d_b) != {354}:
        raise ValueError("Dietrich region changed")
    if a.count(BAD) != len(before) or set(before) != {341} or len(before) < 2:
        raise ValueError("baseline does not reproduce the Utrecht error")
    if BAD in b or set(after) != {354} or len(after) < 2:
        raise ValueError("candidate did not create and place the actor on HRE ground")
    if re.search(r"(?i)General Eberhard[^\r\n]*eliminated from game|cannot visit an enemy residence[^\r\n]*General Eberhard", b):
        raise ValueError("candidate Eberhard was removed or attempted an invalid residence")
    return {"baseline_attaches": before, "candidate_attaches": after,
            "baseline_invalid": a.count(BAD), "candidate_invalid": b.count(BAD),
            "dietrich_unchanged": True, "owners_unchanged": True,
            "native_field_visual_still_required": True}

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline", type=Path)
    p.add_argument("baseline_sha")
    p.add_argument("candidate", type=Path)
    p.add_argument("candidate_sha")
    args = p.parse_args()
    if args.baseline.resolve() == args.candidate.resolve() or args.baseline_sha == args.candidate_sha:
        raise ValueError("requires distinct runs")
    print(json.dumps(compare(read(args.baseline, args.baseline_sha),
                             read(args.candidate, args.candidate_sha)), indent=2))

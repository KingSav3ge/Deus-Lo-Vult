"""Stage or reverse six 1180 infantry insertions in a new scratch file."""

import argparse
import hashlib
import json
from pathlib import Path
import re


FACTION = re.compile(rb"(?m)^faction[ \t]+([a-z][a-z0-9_]*)[ \t]*,")
MANUEL = (
    b"character\tManouil Komnenos, named character, male, leader, age 61, x 2662, y 951\n"
    b"army\nunit\t\tGreek Bodyguard\t\t\t\texp 1 armour 0 weapon_lvl 0\n"
)


def pin(body):
    return {"bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def actor_army(row):
    x, y = row["xy"]
    character = f"character\t{row['leader']}, named character, male, leader, age 35, x {x}, y {y}\n"
    guard = f"unit\t\t{row['bodyguard']}\t\t\t\texp 1 armour 0 weapon_lvl 0\n"
    return (character + "army\n" + guard).encode("ascii")


def company(row):
    return f"unit\t\t{row['unit']}\t\texp 0 armour 0 weapon_lvl 0\n".encode("ascii")


def plan(body, rows, inverse=False):
    """Return six nonoverlapping insertion/removal spans after exact resident guards."""
    require(len(rows) == 6 and len({r["owner"] for r in rows}) == 6, "Six distinct owners required")
    factions = list(FACTION.finditer(body))
    require(body.count(MANUEL) == 1, "Manuel I hotfix witness differs")
    edits = []
    for row in rows:
        owner = row["owner"].encode("ascii")
        section = [(i, match) for i, match in enumerate(factions) if match[1] == owner]
        require(len(section) == 1, f"Expected exactly one owning section for {row['owner']}")
        i, match = section[0]
        stop = factions[i + 1].start() if i + 1 < len(factions) else len(body)
        region = re.escape(row["region"].encode("ascii"))
        section_body = body[match.end():stop]
        require(len(re.findall(rb"(?m)^[ \t]*region[ \t]+" + region + rb"[ \t]*$", section_body)) == 1,
                f"Owning section lacks exact settlement at {row['id']}")
        head, line = actor_army(row), company(row)
        armoured = head + (line if inverse else b"")
        at = body.find(armoured + b"\n", match.end(), stop)
        require(at != -1 and body.count(head) == 1, f"Existing actor/army guard differs at {row['id']}")
        require(pin(head) == row["actor_army"], f"Actor/army fingerprint differs at {row['id']}")
        start = at + len(head)
        edits.append((start, start + (len(line) if inverse else 0), b"" if inverse else line))
    require(len({a for a, _, _ in edits}) == 6, "Duplicate insertion point")
    return sorted(edits, reverse=True)


def splice(body, edits):
    for start, end, replacement in edits:
        body = body[:start] + replacement + body[end:]
    return body


def transform(body, contract, inverse=False):
    source, target = ("after", "before") if inverse else ("before", "after")
    require(contract["schema"] == "dlva-six-1180-starting-garrisons/1", "Unsupported contract")
    require(pin(body) == contract["scene"][source], "Scene size or SHA-256 differs from the expected input")
    result = splice(body, plan(body, contract["sites"], inverse))
    require(pin(result) == contract["scene"][target], "Unexpected postimage")
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("direction", choices=("forward", "rollback"))
    cli.add_argument("source", type=Path)
    cli.add_argument("new_output", type=Path)
    args = cli.parse_args()
    try:
        contract = json.loads(Path(__file__).with_name("GARRISONS.json").read_bytes())
        body = args.source.read_bytes()
        result = transform(body, contract, inverse=args.direction == "rollback")
        with args.new_output.open("xb") as stream:
            stream.write(result)
        require(args.new_output.read_bytes() == result, "Output readback mismatch")
    except (KeyError, OSError, ValueError) as exc:
        cli.exit(2, f"Stopped: {exc}\n")
    print(json.dumps({"direction": args.direction, "before": pin(body), "after": pin(result)}))


if __name__ == "__main__":
    main()

"""Replay the single Angers company on an explicitly selected, pinned scene."""

import argparse
import hashlib
from pathlib import Path

RELATIVE = "data/world/maps/campaign/imperial_campaign/descr_strat.txt"
PREFIX = b"character\tThomas, general, male, age 30, x 2347, y 1057\narmy\nunit\t\t"
SUFFIX = b"\t\texp 0 armour 0 weapon_lvl 0\n\n"
OLD, NEW = b"Peasants", b"Town Militia"
PROFILES = {
    "authoring": (41309, 2844,
                  (536304, "9d8abcdda65b9242aa9e8742cddcaba9b6596988fb5b92f42ae57798b0851dc5"),
                  (536308, "36425100c97ede98f334e7dc14f96e15ec43ba2fbb52e7fe84efaa2a982c1066")),
    "authoring-composed": (41313, 2844,
                           (536312, "50aaf1be0f9d196a83c360ad85b3c55c46a359a3637e83e4e3ecf6054d6544a2"),
                           (536316, "9dd2bdb1a6635ac8d3d111940adae35bfb66c5d16460be34d79feed7bd53427a")),
    "runtime": (41487, 2848,
                (536939, "1523cc952bf984996dd92a6285cad085c5f28c8b5c5dcced4a4f0b97e9af486e"),
                (536943, "c30245cf54e2e5cde545fb8968a94c446242f7eb88733937ebe436548a5544f6")),
}


def need(predicate, message):
    if not predicate:
        raise ValueError(message)


def pin(body):
    return len(body), hashlib.sha256(body).hexdigest()


def replay(body, profile, inverse=False):
    offset, line, before, after = PROFILES[profile]
    old, new = (NEW, OLD) if inverse else (OLD, NEW)
    if inverse:
        before, after = after, before
    need(pin(body) == before, f"Wrong {profile} preimage")
    anchor = PREFIX + old + SUFFIX
    need(body.count(anchor) == 1 and body.index(anchor) + len(PREFIX) == offset,
         "Wrong Angers record")
    need(body.count(b"\n", 0, offset) + 1 == line, "Wrong Angers line")
    result = body[:offset] + new + body[offset + len(old):]
    need(pin(result) == after, f"Wrong {profile} postimage")
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("scene", type=Path)
    cli.add_argument("--profile", required=True, choices=PROFILES)
    cli.add_argument("--inverse", action="store_true")
    cli.add_argument("--output-new", type=Path)
    args = cli.parse_args()
    try:
        body = args.scene.read_bytes()
        result = replay(body, args.profile, args.inverse)
        need(replay(result, args.profile, not args.inverse) == body, "Inverse differs")
        if args.output_new:
            output = args.output_new.absolute()
            need(output.parent == output.parent.resolve(strict=True) and
                 "steamapps" not in {part.casefold() for part in output.parts},
                 "Must use regular scratch outside Steam")
            with output.open("xb") as handle:
                handle.write(result)
            need(output.read_bytes() == result, "Output readback differs")
        print(*pin(result))
    except (OSError, ValueError) as error:
        cli.exit(2, f"HOLD: {error}\n")


if __name__ == "__main__":
    main()

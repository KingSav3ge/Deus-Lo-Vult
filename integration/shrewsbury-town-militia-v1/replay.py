"""Replay Shrewsbury's one-company change on an exact, explicitly selected scene."""
import argparse
import hashlib
from pathlib import Path

MAIN = "eaf02f077189240b3d8da8463a00b689cabe9848"
SOURCE_BLOB = "f2b245714d03fb0310b1bed18e5b16fcb7c31ef5"
RELATIVE = "data/world/maps/campaign/imperial_campaign/descr_strat.txt"
AUTHORING_PATH = "authoring/current-source36/" + RELATIVE
PROFILES = {
    "authoring": (42195, 2877,
                    (536304, '9d8abcdda65b9242aa9e8742cddcaba9b6596988fb5b92f42ae57798b0851dc5'),
                    (536308, '323ed645a1ecb853c24a3992ba1931c5b1bc759d6d7bb461490e174d21553ae0')),
    "authoring-after-leicester": (42199, 2877,
                    (536308, '6c845c796b4242b4d03882f80425bbeb9fe20fff81a560885798ee6a4c1e2d0b'),
                    (536312, '50aaf1be0f9d196a83c360ad85b3c55c46a359a3637e83e4e3ecf6054d6544a2')),
    "runtime": (42377, 2881,
                    (536935, '562fa5322c75fdd6dd0f4664f484c78cd429ac1917129780fa7337ae1517dd68'),
                    (536939, '1523cc952bf984996dd92a6285cad085c5f28c8b5c5dcced4a4f0b97e9af486e')),
}
PREFIX = b"\ncharacter\tRoger, general, male, age 30, x 2288, y 1147\narmy\nunit\t\t"
SUFFIX = b"\t\texp 0 armour 0 weapon_lvl 0\n\n"
OLD, NEW = b"Peasants", b"Town Militia"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def pin(raw):
    return len(raw), digest(raw)


def replay(raw, profile="authoring", *, inverse=False):
    offset, line, before, after = PROFILES[profile]
    old, new = OLD, NEW
    if inverse:
        before, after, old, new = after, before, new, old
    require(pin(raw) == before, f"Exact {profile} input pin differs")
    record = PREFIX + old + SUFFIX
    require(raw.count(record) == 1 and raw.index(record) + len(PREFIX) == offset,
            "Expected only Captain Roger's exact single-company record")
    require(raw.count(b"\n", 0, offset) + 1 == line, "Unexpected company line")
    result = raw[:offset] + new + raw[offset + len(old):]
    require(pin(result) == after, f"Exact {profile} output pin differs")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene", type=Path)
    parser.add_argument("--profile", choices=PROFILES, default="authoring")
    parser.add_argument("--inverse", action="store_true")
    parser.add_argument("--output-new", type=Path)
    args = parser.parse_args()
    try:
        result = replay(args.scene.read_bytes(), args.profile, inverse=args.inverse)
        if args.output_new:
            output = args.output_new.absolute()
            require("steamapps" not in {piece.casefold() for piece in output.parts}
                    and output.parent.resolve(strict=True) == output.parent,
                    "Output must be in a plain scratch directory outside Steam")
            with output.open("xb") as stream:
                stream.write(result)
            require(output.read_bytes() == result, "Scratch readback differs")
    except (OSError, ValueError) as error:
        parser.exit(2, f"HOLD: {error}\n")
    print(*pin(result))


if __name__ == "__main__":
    main()

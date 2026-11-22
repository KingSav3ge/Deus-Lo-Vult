"""Replay or reverse the approved six-ID ancillary migration in scratch."""

import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re


PROFILE = Path("authoring/current-source36/data")
ANCILLARIES = PROFILE / "export_descr_ancillaries.txt"
ROSTER = PROFILE / "descr_sm_factions.txt"
BEFORE = (741060, "70ce8599e04dd9a8004c6294d71465be2c3b7f7d557ac83adf443d2d88601637")
AFTER = (743687, "3abcd0b007db7bc2706b83d1cb358cfdd77ce9092dd76c62b655d338e312fa47")
ROSTER_PIN = (82470, "438c9523b3b3d6d3cb3a5a9eb27188bdb85db8bafdd8b6d815ccb69f5c3c1fa4")
ALIASES = {
    b"hre": (b"holy_roman_empire", 20),
    b"byzantium": (b"byzantine_empire", 16),
    b"milan": (b"lombard_league", 15),
    b"moors": (b"almohads", 15),
    b"turks": (b"rum", 15),
    b"egypt": (b"ayyubids", 15),
}
PREDICATE = re.compile(
    rb"(?m)^[ \t]*(?:Condition|and|or)[ \t]+(?:(?P<negated>not)[ \t]+)?"
    rb"(?:(?P<char>CharFactionType)[ \t]+(?:=[ \t]*)?|"
    rb"I_SettlementOwner[ \t]+[^\s;=]+[ \t]*=[ \t]*)"
    rb"(?P<key>" + rb"|".join(ALIASES) + rb")(?=[ \t]*(?:;[^\r\n]*)?\r?$)"
)
DECLARATION = re.compile(rb"(?m)^faction[ \t]+([a-z][a-z0-9_]*)[ \t]*(?=\r?$|[;,])")
NEGATED_LINES = (8694, 8704, 12044)


def pin(body):
    return len(body), sha256(body).hexdigest()


def checked(body, expected, label):
    if pin(body) != expected:
        raise ValueError(f"Unexpected {label} size or SHA-256")
    return body


def source_bytes(root, relative):
    path = root / relative
    if not path.resolve().is_relative_to(root):
        raise ValueError(f"Source file escapes review root: {relative}")
    return path.read_bytes()


def edits_for(body):
    counts = Counter()
    negations = []
    edits = []
    for match in PREDICATE.finditer(body):
        key = match["key"]
        new_key, _ = ALIASES[key]
        is_character = match["char"] is not None
        counts[is_character, key] += 1
        start = match.start("key")
        if match["negated"]:
            negations.append((1 + body.count(b"\n", 0, start), is_character, key))
        edits.append((start, key, new_key))

    expected = {(is_character, key): character_count if is_character else 60
                for key, (_, character_count) in ALIASES.items()
                for is_character in (False, True)}
    if counts != expected or negations != [(line, True, b"hre") for line in NEGATED_LINES]:
        raise ValueError("Reviewed operand counts or negation anchors differ")
    return edits


def splice(body, edits):
    """Apply ordered exact byte spans and derive their inverse coordinates."""
    pieces = []
    inverse = []
    cursor = displacement = 0
    for start, old, new in edits:
        end = start + len(old)
        if start < cursor or body[start:end] != old:
            raise ValueError("Exact operand span differs")
        pieces.extend((body[cursor:start], new))
        inverse.append((start + displacement, new, old))
        cursor = end
        displacement += len(new) - len(old)
    pieces.append(body[cursor:])
    return b"".join(pieces), inverse


def replay(before, roster, restore_from=None):
    checked(before, BEFORE, "canonical preimage")
    checked(roster, ROSTER_PIN, "faction roster")
    if restore_from is not None:
        checked(restore_from, AFTER, "first approved postimage for inverse")
    slots = DECLARATION.findall(roster)
    if (len(slots) != 93 or len(set(slots)) != 93 or set(ALIASES) & set(slots)
            or any(new_key not in slots for new_key, _ in ALIASES.values())):
        raise ValueError("Reviewed faction slots differ")

    candidate, inverse = splice(before, edits_for(before))
    checked(candidate, AFTER, "first approved postimage")
    restored, _ = splice(candidate if restore_from is None else restore_from, inverse)
    if restored != before:
        raise ValueError("Inverse failed to restore the exact canonical bytes")
    return (candidate, AFTER) if restore_from is None else (restored, BEFORE)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_root", type=Path, help="Hydrated checkout at the review base")
    parser.add_argument("--restore-from", type=Path, help="Exact first approved postimage")
    parser.add_argument("--output-new", type=Path, help="Absent scratch file outside the source tree")
    args = parser.parse_args()
    try:
        root = args.source_root.resolve(strict=True)
        restore_from = args.restore_from.read_bytes() if args.restore_from is not None else None
        body, (size, digest) = replay(source_bytes(root, ANCILLARIES),
                                      source_bytes(root, ROSTER), restore_from)
        if args.output_new is not None:
            if args.output_new.resolve().is_relative_to(root):
                raise ValueError("Output must be outside the source tree")
            with args.output_new.open("xb") as stream:
                stream.write(body)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"HOLD: {exc}\n")
    mode = "inverse" if restore_from is not None else "forward"
    print(f"PASS {mode}, 456 operands, {size} bytes, SHA-256 {digest}")


if __name__ == "__main__":
    main()

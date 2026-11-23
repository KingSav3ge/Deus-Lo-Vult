"""Compose the two verified historical guild replays on the exact local input."""

import argparse
from pathlib import Path

import guild_credit

OFFSET = 47_224
AARHUS = (69_214, "8f30876787edab90603b40b52ffc16c01147128442dc88c5e081835a9667a438")


def replay(body, *, reverse=False):
    if reverse:
        if guild_credit.digest(body) != AARHUS or body[OFFSET:OFFSET + 1] != b"a":
            raise ValueError("Expected the exact Aarhus postimage")
        return guild_credit.restore(body[:OFFSET] + body[OFFSET + 1:])
    previous = guild_credit.generate(body)
    current = previous[:OFFSET] + b"a" + previous[OFFSET:]
    if guild_credit.digest(current) != AARHUS:
        raise ValueError("Aarhus postimage differs")
    return current


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--reverse", action="store_true")
    parser.add_argument("--output-new", type=Path, help="Absent file in scratch")
    args = parser.parse_args()
    try:
        body = args.input.read_bytes()
        output = replay(body, reverse=args.reverse)
        if replay(output, reverse=not args.reverse) != body:
            raise ValueError("Exact guild inverse differs")
        if args.output_new is not None:
            with args.output_new.open("xb") as stream:
                stream.write(output)
    except (ValueError, OSError) as error:
        parser.exit(2, f"Held: {error}\n")
    print(*guild_credit.digest(output))


if __name__ == "__main__":
    main()

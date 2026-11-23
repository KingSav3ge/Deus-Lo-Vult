"""Replay the installed Yonne and Luxey height chain on the exact local HGT."""

import argparse
from hashlib import sha256
from pathlib import Path

SIZE = 83_815_532
BASE = "511ad7797945ef16fe4f440e44d09af7a9d93cea9d2373e0fb9a23542f3962f8"
YONNE = "bb00943c2e118c0cc5e51cad40388ac357a9e81da87bcd40976acba4c5410f8f"
LUXEY = "69c3427ef4538eb7623c54a5a62c723357e8351d102dc2e2539395d518e1c578"
# Native HGT offsets, exact old and new four-byte words, and full image pins.
STEPS = (
    (57_691_720, bytes.fromhex("db7e3a43"), bytes.fromhex("49321543"), BASE, YONNE),
    (54_481_320, bytes.fromhex("6dcbdf42"), bytes.fromhex("49321543"), YONNE, LUXEY),
)


def digest(body):
    return sha256(body).hexdigest()


def apply_step(body, step, *, reverse=False):
    offset, old, new, before, after = step
    if reverse:
        old, new, before, after = new, old, after, before
    if len(body) != SIZE or digest(body) != before:
        raise ValueError(f"HGT preimage differs from {before}")
    if (offset - 8) % 4 or not 8 <= offset <= len(body) - 4:
        raise ValueError("HGT offset is not an aligned in-range word")
    if len(old) != 4 or len(new) != 4 or old == new or body[offset:offset + 4] != old:
        raise ValueError("HGT word differs from the reviewed preimage")
    result = body[:offset] + new + body[offset + 4:]
    if digest(result) != after:
        raise ValueError(f"HGT postimage differs from {after}")
    return result


def replay(body, *, reverse=False):
    steps = reversed(STEPS) if reverse else STEPS
    for step in steps:
        body = apply_step(body, step, reverse=reverse)
    return body


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Local HGT matching the named preimage")
    parser.add_argument("--reverse", action="store_true", help="Restore the exact pre-Yonne HGT")
    parser.add_argument("--output-new", type=Path, help="Absent file in scratch; omit for read-only proof")
    args = parser.parse_args()
    try:
        with args.input.open("rb") as stream:
            before = stream.read(SIZE + 1)
        after = replay(before, reverse=args.reverse)
        if replay(after, reverse=not args.reverse) != before:
            raise ValueError("Exact HGT inverse differs")
        if args.output_new is not None:
            with args.output_new.open("x+b") as stream:
                stream.write(after)
                stream.seek(0)
                if stream.read(SIZE + 1) != after:
                    raise ValueError("HGT scratch readback differs")
    except (ValueError, OSError) as error:
        parser.exit(2, f"Held: {error}\n")
    print(digest(after))


if __name__ == "__main__":
    main()

"""Replay the reviewed Guadalcanal ground-class change on the selected source."""

import argparse
from hashlib import sha256
from pathlib import Path
import os

SIZE = 62_861_661
WIDTH = 6_801
HEADER = bytes.fromhex("000002000000000000000000911a090c1800")
BEFORE = "3b008c4ad368fc80cfa67d5377d9a5925c835244f99004591423728de92f80be"
AFTER = "da124766f480222f769ef63ccf4b911936acf7beb689e6a9c9328034a7640795"
OLD_WORD = bytes.fromhex("007c65")
NEW_WORD = bytes.fromhex("408080")

# Raw TGA coordinates. Each pair bounds one inclusive horizontal run.
ROWS = (
    (1802, ((4628, 4638),)),
    (1803, ((4628, 4638),)),
    (1804, ((4628, 4638),)),
    (1805, ((4628, 4638),)),
    (1806, ((4628, 4638),)),
    (1807, ((4628, 4638),)),
    (1808, ((4628, 4642),)),
    (1809, ((4628, 4642),)),
    (1810, ((4628, 4644),)),
    (1811, ((4628, 4630), (4634, 4644))),
    (1812, ((4628, 4630), (4634, 4644))),
    (1813, ((4636, 4642),)),
    (1814, ((4636, 4642),)),
    (1815, ((4640, 4642),)),
    (1816, ((4640, 4642),)),
)

OFFSETS = tuple(
    len(HEADER) + 3 * (y * WIDTH + x)
    for y, runs in ROWS
    for start, end in runs
    for x in range(start, end + 1)
)


def digest(body):
    return sha256(body).hexdigest()


def replay(body, *, inverse=False):
    source, target = (AFTER, BEFORE) if inverse else (BEFORE, AFTER)
    old, new = (NEW_WORD, OLD_WORD) if inverse else (OLD_WORD, NEW_WORD)
    if len(body) != SIZE or body[:len(HEADER)] != HEADER or digest(body) != source:
        raise ValueError(f"Expected the {SIZE}-byte source raster with SHA-256 {source}")
    if len(OFFSETS) != 161 or OFFSETS != tuple(sorted(set(OFFSETS))):
        raise ValueError("Expected 161 distinct ordered terrain words")

    result = bytearray(body)
    for offset in OFFSETS:
        if body[offset:offset + 3] != old:
            raise ValueError(f"Unexpected BGR word at byte {offset}")
        result[offset:offset + 3] = new
    if digest(result) != target:
        raise ValueError(f"Replay failed to produce SHA-256 {target}")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="hydrated source raster")
    parser.add_argument("--inverse", action="store_true", help="restore the selected preimage")
    parser.add_argument("--output", type=Path, help="new file in a scratch directory")
    args = parser.parse_args(argv)
    try:
        if not args.source.is_file():
            raise ValueError("Source must be a regular file")
        with args.source.open("rb") as stream:
            body = stream.read(SIZE + 1)
        result = replay(body, inverse=args.inverse)
        if args.output is not None:
            with args.output.open("x+b") as stream:
                if stream.write(result) != SIZE:
                    raise OSError("Short write to the scratch output")
                stream.flush()
                os.fsync(stream.fileno())
                stream.seek(0)
                readback = stream.read(SIZE + 1)
                if len(readback) != SIZE:
                    raise OSError("Unexpected scratch output size")
                if digest(readback) != (BEFORE if args.inverse else AFTER):
                    raise OSError("Scratch readback SHA-256 mismatch")
    except (OSError, ValueError) as error:
        parser.exit(2, f"Refused: {error}\n")
    action = "inverse" if args.inverse else "forward"
    state = "scratch readback" if args.output else "in-memory check"
    print(f"{action} {state}: {len(OFFSETS)} words; SHA-256 {digest(result)}")


if __name__ == "__main__":
    main()

"""Read three exact local HGTs and report Sion's nine same-sign diagnostics."""

import argparse
import hashlib
import json
import os
import struct
from dataclasses import dataclass
from fractions import Fraction
from math import isfinite
from pathlib import Path


@dataclass(frozen=True)
class HgtPin:
    width: int
    height: int
    sha256: str


PRE = HgtPin(8161, 4081, "4f20d04466116dd137acba9884dcf7ba98bdd6571bcaf66922809f0b7ebcaad2")
R12 = HgtPin(6937, 3469, "cca24fa5e8a319e5e1178c18555044495655c1c0b988e22db6c346e19dd73fc4")
A = HgtPin(6801, 3081, "511ad7797945ef16fe4f440e44d09af7a9d93cea9d2373e0fb9a23542f3962f8")
REPORTED_RECEIPT = "1e20bf20b97c8dcb0dd39e3813c7c5e944201cc878dd91d8abbdca5e90c2968c"
PLATEAU = bytes.fromhex("2482ac44")
QUANTUM = Fraction("9511.272") / 255
CROP = (136, 218)
TARGETS = tuple((x, y) for y in range(2292, 2295) for x in range(5060, 5063))
HIGHER = {(5060, 2293), (5060, 2294), (5061, 2294), (5062, 2294)}
ROUNDED_MATCH = (5060, 2292)


def read_words(path, pin, points):
    with path.open("rb") as stream:
        initial = os.fstat(stream.fileno())
        expected_size = 8 + 4 * pin.width * pin.height
        if initial.st_size != expected_size or stream.read(8) != struct.pack("<II", pin.width, pin.height):
            raise ValueError("Unexpected HGT size or header")
        stream.seek(0)
        if hashlib.file_digest(stream, "sha256").hexdigest() != pin.sha256:
            raise ValueError("Unexpected HGT SHA-256")
        words = {}
        for x, y in sorted(points):
            if not (0 <= x < pin.width and 0 <= y < pin.height):
                raise ValueError("Word coordinate outside pinned HGT")
            stream.seek(8 + 4 * (pin.width * y + x))
            word = stream.read(4)
            if len(word) != 4:
                raise ValueError("Short HGT word")
            words[x, y] = word
        final = os.fstat(stream.fileno())
        if (initial.st_size, initial.st_mtime_ns, initial.st_ctime_ns) != (
            final.st_size, final.st_mtime_ns, final.st_ctime_ns
        ):
            raise ValueError("HGT changed during read")
    return words


def axis_support(index):
    base, remainder = divmod(20 * index, 17)
    if remainder == 0:
        return [(base, 17)]
    return [(base, 17 - remainder), (base + 1, remainder)]


def taps(x, y):
    return {(ix, iy): wx * wy for ix, wx in axis_support(x) for iy, wy in axis_support(y)}


def a_point(x, y):
    return x - CROP[0], y - CROP[1]


def decode(word):
    return struct.unpack("<f", word)[0]


def analyze(source, r12, a):
    source_points = {p for target in TARGETS for p in taps(*target)}
    if set(source) != source_points or set(r12) != set(TARGETS) or set(a) != {a_point(*p) for p in TARGETS}:
        raise ValueError("Incomplete or expanded sample set")
    source_heights = {p: decode(word) for p, word in source.items()}
    if any(not isfinite(z) or z <= 0 for z in source_heights.values()):
        raise ValueError("Source support must be finite positive land")
    if set(r12.values()) != {PLATEAU} or set(a.values()) != {PLATEAU}:
        raise ValueError("Observed output plateau differs from the reported word")

    rows = []
    for x, y in TARGETS:
        support = taps(x, y)
        old_count = sum(5954 <= ix <= 5956 and 2696 <= iy <= 2698 for ix, iy in support)
        distinct = len({source[p] for p in support})
        weighted = sum(Fraction(source_heights[p]) * weight for p, weight in support.items()) / 289
        code = max(1, min(255, round(weighted / QUANTUM)))
        predicted = struct.pack("<f", float(code * QUANTUM))
        if predicted == PLATEAU:
            relation = "equal"
        elif decode(predicted) > decode(PLATEAU):
            relation = "higher"
        else:
            relation = "lower"
        if old_count == len(support):
            if any(source[p] != PLATEAU for p in support):
                raise ValueError("Old-platform-only support differs from the reported level")
        if (x, y) == ROUNDED_MATCH and distinct < 2:
            raise ValueError("Expected varying positive land heights at the rounded match")
        if relation != ("higher" if (x, y) in HIGHER else "equal"):
            raise ValueError("Predicted word relation differs from the reported result")
        rows.append({
            "r12_raw_xy": [x, y],
            "a_raw_xy": list(a_point(x, y)),
            "taps_in_old_platform": old_count,
            "distinct_positive_source_words": distinct,
            "predicted_vs_observed": relation,
        })
    return {
        "status": "SION_PLATEAU_MODEL_REPRODUCED",
        "observed_word_le": PLATEAU.hex(),
        "observed_height": decode(PLATEAU),
        "source_support_words": len(source),
        "source_hgt_sha256": PRE.sha256,
        "r12_hgt_sha256": R12.sha256,
        "a_hgt_sha256": A.sha256,
        "historical_receipt_reference_sha256": REPORTED_RECEIPT,
        "rows": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pre", required=True, type=Path)
    parser.add_argument("--r12", required=True, type=Path)
    parser.add_argument("--a", required=True, type=Path)
    args = parser.parse_args()
    try:
        source = read_words(args.pre, PRE, {p for target in TARGETS for p in taps(*target)})
        r12 = read_words(args.r12, R12, TARGETS)
        a = read_words(args.a, A, {a_point(*p) for p in TARGETS})
        report = analyze(source, r12, a)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"HELD: {exc}\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

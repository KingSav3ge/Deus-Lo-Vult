"""Replay the pinned Cranborne Chase ground ledger without writing to the source."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path


COMPONENT = Path(__file__).resolve().parent
B20 = COMPONENT.parent / "custom-battle-catalogue-v3"
WIDTH, HEIGHT = 6801, 3081
HEADER = bytes.fromhex("000002000000000000000000911a090c1800")
SIZE = len(HEADER) + 3 * WIDTH * HEIGHT
TARGET = "data/world/maps/base/map_ground_types.tga"
A = "0be4ccae978d1cc08da31a57b64559e8785b46222572843ac8273b4d8b9a432f"
B = "88699dcad4b7050432f73526197bbe13b1c7d0539a1f246056d37df235e8a012"
LEDGER_SHA = "f878b6e2695ec2d10ca7a125089a13e1d88acab52d5f0f5dcfa07ceb2e46b969"
DISJOINT_SHA = "59158f62ee33152e33399594bd7fafa2b126158315b8d732da8b92145412e988"
NATIVE_SHA = "703e2c6af85a79494739d826aa27f92347ef82978ec19ca8bb65f8ed6a24db8f"
B20_MANIFEST_SHA = "c38c8d91de743fcc1b336e90d01a06675ad6f1827a7c76876304f9d6f37de6c7"
B20_READBACK_SHA = "b342b19b80b84325c65bd07b32a2e6a57bc1c051ccff2875e99ad223b719b986"
PROFILE = "B20-CRANBORNE-PROPOSED.json"


def digest(body):
    return sha256(body).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def ordinary(path):
    path = path.absolute()
    require(path.resolve(strict=True) == path and path.is_file()
            and not getattr(path.lstat(), "st_file_attributes", 0) & 0x400,
            f"Expected an unaliased ordinary file: {path}")
    return path


def pinned_json(path, expected):
    raw = ordinary(path).read_bytes()
    require(digest(raw) == expected, f"Exact input SHA-256 differs: {path.name}")
    return json.loads(raw)


def checked_words(ledger):
    require(ledger["ground_relpath"] == TARGET
            and ledger["A"] == ledger["restored_A_virtual"] == A and ledger["B_virtual"] == B
            and ledger["changed_byte_count"] == ledger["changed_raw_words"] == len(ledger["forward"]) == 77,
            "Wrong Cranborne ledger identity or count")
    words, inverse = [], []
    previous = -1
    for x, y, offset, old, new in ledger["forward"]:
        require(type(x) is type(y) is type(offset) is int and 0 <= x < WIDTH and 0 <= y < HEIGHT
                and offset == len(HEADER) + 3 * (y * WIDTH + x) and offset > previous
                and (old, new) == ("808000", "008000"), "Wrong raw offset, order or ground class")
        words.append((x, y, offset, bytes.fromhex(old), bytes.fromhex(new)))
        inverse.append([x, y, offset, new, old])
        previous = offset
    require(ledger["inverse"] == inverse, "Literal inverse does not match the forward ledger")
    return words


def patch_words(body, words, *, inverse):
    result = bytearray(body)
    for _, _, offset, old, new in words:
        if inverse:
            old, new = new, old
        require(body[offset:offset + 3] == old, f"Ground preimage differs at byte {offset}")
        result[offset:offset + 3] = new
    return result


def replay(body, words, *, inverse=False):
    source, target = (B, A) if inverse else (A, B)
    require(len(body) == SIZE and body.startswith(HEADER) and digest(body) == source,
            f"Expected the exact {SIZE}-byte ground raster with SHA-256 {source}")
    result = patch_words(body, words, inverse=inverse)
    require(digest(result) == target, f"Expected replay output SHA-256 {target}")
    return result


def profile(words):
    manifest = pinned_json(B20 / "B20-MANIFEST.json", B20_MANIFEST_SHA)
    readback = pinned_json(B20 / "LIVE-READBACK.json", B20_READBACK_SHA)
    disjoint = pinned_json(COMPONENT / "CATALOGUE-DISJOINT.json", DISJOINT_SHA)
    native = pinned_json(COMPONENT / "NATIVE-REVIEW.json", NATIVE_SHA)
    require(native["result"] == "PASS" and native["ground"]["A"] == A and native["ground"]["B"] == B
            and native["ground"]["residual_after_restore"] == "A exact"
            and native["ground_cache_B"]["exact_sparse_class8_samples"] == 77,
            "Native evidence does not bind the exact ground replay")

    inputs = manifest["receiver_map_inputs"]
    labels = manifest["native"]["ordered_menu_locations"]
    rows = readback["rows"]
    require(len(inputs) == 5 and inputs == readback["pins"]
            and inputs["map_ground_types.tga"] == {"bytes": SIZE, "sha256": A}
            and len(labels) == len(set(labels)) == 20 and set(labels) == rows.keys(),
            "Wrong B20 receiver or location inventory")
    gaps = {}
    for name in labels:
        x, y = rows[name]["placement"]["coord"]
        x0, y0, x1, y1 = 2 * x - 23, 2 * y - 23, 2 * x + 23, 2 * y + 23
        require(0 <= x0 < x1 < WIDTH and 0 <= y0 < y1 < HEIGHT, f"Incomplete 47×47 window for {name}")
        gaps[name] = min(max(x0 - a, a - x1, y0 - b, b - y1, 0) for a, b, *_ in words)
    nearest = min(gaps, key=gaps.get)
    require(gaps == disjoint["gap_by_location"] and gaps[nearest] == disjoint["min_gap_fine_nodes"] == 108
            and nearest == disjoint["nearest_catalogue"] == "River Seine",
            "Measured B20 gaps differ from the checked proof")
    return {
        "id": "b20-v3-cranborne-ground-v1",
        "status": "proposed_pending_independent_source_review_and_receiver_rescreen",
        "parent_manifest_sha256": B20_MANIFEST_SHA,
        "ledger_sha256": LEDGER_SHA,
        "native_review_sha256": NATIVE_SHA,
        "disjoint_review_sha256": DISJOINT_SHA,
        "ground_window_raw_nodes": [47, 47],
        "gap_metric": "minimum Chebyshev distance in raw fine-grid steps",
        "gap_by_location": gaps,
        "nearest_location": nearest,
        "nearest_gap_fine_nodes": gaps[nearest],
        "receiver_map_inputs": {**inputs, "map_ground_types.tga": {"bytes": SIZE, "sha256": B}},
    }


def write_scratch(path, result):
    output = path.absolute()
    require(output.resolve() == output and "steamapps" not in {part.casefold() for part in output.parts}
            and not output.is_relative_to(COMPONENT.parents[1]), "Use a fresh scratch output outside source and Steam")
    with output.open("x+b") as stream:
        require(stream.write(result) == SIZE, "Short scratch write")
        stream.flush()
        os.fsync(stream.fileno())
        stream.seek(0)
        require(stream.read(SIZE + 1) == result, "Scratch readback differs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="explicit local A raster, or B with --inverse")
    parser.add_argument("--inverse", action="store_true")
    parser.add_argument("--output-new", type=Path, help="optional fresh scratch output outside source and Steam")
    args = parser.parse_args()
    try:
        require(args.source is not None or not (args.inverse or args.output_new),
                "An explicit local source is required for replay output or inverse")
        words = checked_words(pinned_json(COMPONENT / "CANDIDATE-STATIC-CHECKED.json", LEDGER_SHA))
        proposal = profile(words)
        expected = (json.dumps(proposal, indent=2, sort_keys=True) + "\n").encode()
        require(ordinary(COMPONENT / PROFILE).read_bytes() == expected,
                "Proposed receiver profile differs from independently recomputed evidence")
        result = {"profile": proposal, "changed_raw_pixels": len(words)}
        if args.source is not None:
            with ordinary(args.source).open("rb") as stream:
                output = replay(stream.read(SIZE + 1), words, inverse=args.inverse)
            if args.output_new is not None:
                write_scratch(args.output_new, output)
            result["output_sha256"] = digest(output)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"REFUSED: {error}\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

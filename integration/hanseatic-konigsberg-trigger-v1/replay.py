"""Replay the reviewed Hanseatic selector from hydrated private source."""

import argparse
import json
from pathlib import Path

import stage

ASSEMBLY = "integration/playable-delta-assembly-v1"
GUILD_CREDIT = ASSEMBLY + "/recipes/systems/guild_credit.py"
GUILD_CREDIT_PIN = (4500, "05426fd641c4e7031d15d77a1b4eec411b3eb9c611602026d554b5d40e7a90d3")
AUTHORING_GUILD_PIN = (69600, "05f9ffa7fa6f242585166f61c06bb16cf2f41798bcaa4d666ca05ccaeba3d83c")
AARHUS_OFFSET = 47224


def read_pinned(root, relative, expected):
    path = root / relative
    if not path.resolve().is_relative_to(root):
        raise ValueError(f"Input escapes source root: {relative}")
    body = path.read_bytes()
    if stage.pin(body) != expected:
        raise ValueError(f"Source pin differs: {relative}")
    return body


def receipt_pin(row):
    return row["bytes"], row["sha256"]


def replay(source_root):
    root = source_root.resolve(strict=True)
    original = json.loads(Path(__file__).with_name("RECEIPT.json").read_bytes())
    readset = {
        name: read_pinned(root, row["path"], receipt_pin(row))
        for name, row in original["inputs"].items()
    }
    admissions = json.loads(readset["admissions.json"])["guild"]
    if admissions["target"] != stage.TARGET or receipt_pin(admissions["after"]) != stage.BEFORE:
        raise ValueError("Aarhus admission differs from the reviewed replay base")

    authoring = read_pinned(root, stage.TARGET, AUTHORING_GUILD_PIN)
    recipe = read_pinned(root, GUILD_CREDIT, GUILD_CREDIT_PIN)
    namespace = {"__name__": "pinned_guild_credit"}
    exec(compile(recipe, GUILD_CREDIT, "exec"), namespace)
    predecessor = namespace["generate"](authoring)
    if stage.pin(predecessor) != receipt_pin(admissions["before"]):
        raise ValueError("Aarhus predecessor differs")

    batch2 = predecessor[:AARHUS_OFFSET] + b"a" + predecessor[AARHUS_OFFSET:]
    if stage.pin(batch2) != stage.BEFORE:
        raise ValueError("Aarhus postimage differs")
    candidate = stage.change(batch2)
    if stage.change(candidate, reverse=True) != batch2:
        raise ValueError("Königsberg inverse differs")
    return batch2, candidate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_root", type=Path, help="Hydrated source at the pinned staging base")
    parser.add_argument("--output-new", type=Path, help="Absent output file outside the source tree")
    args = parser.parse_args()
    try:
        batch2, candidate = replay(args.source_root)
        if args.output_new:
            if args.output_new.resolve().is_relative_to(args.source_root.resolve()):
                raise ValueError("Output must be outside the source tree")
            with args.output_new.open("xb") as output:
                output.write(candidate)
    except (OSError, ValueError) as error:
        parser.exit(2, f"HOLD: {error}\n")
    for label, body in (("Batch 2 / inverse", batch2), ("Königsberg candidate", candidate)):
        size, fingerprint = stage.pin(body)
        print(f"PASS {label}: {size} bytes SHA-256 {fingerprint}")


if __name__ == "__main__":
    main()

"""Verify or stage only the reviewed Imperial 1180 source cadence edit."""

import argparse
import hashlib
import json
from pathlib import Path

SCENE = Path(
    "authoring/current-source36/data/world/maps/campaign/imperial_campaign/descr_strat.txt"
)
BEFORE = (536304, "9d8abcdda65b9242aa9e8742cddcaba9b6596988fb5b92f42ae57798b0851dc5")
AFTER = (536357, "ca1476ba2dc85bcbe6ec87f49e2002ef43d16d3cff1e5fcf1bc475406739ca0e")
OLD = (
    b"start_date 1180 summer\n"
    b"end_date 9999 winter\n"
    b"timescale 0.50\n"
)
NEW = (
    b"start_date 1180 summer\n"
    b"end_date 9999 winter\n"
    b"timescale 0.25\n"
    b"turns_per_year 4\n"
    b"seasons spring summer autumn winter\n"
)


def pin(body):
    return len(body), hashlib.sha256(body).hexdigest()


def replay(body, *, inverse=False):
    before, after = (AFTER, BEFORE) if inverse else (BEFORE, AFTER)
    old, new = (NEW, OLD) if inverse else (OLD, NEW)
    if pin(body) != before:
        raise ValueError("Imperial scene differs from the exact input for this direction")
    if body.count(old) != 1:
        raise ValueError("Expected one exact Imperial header")
    output = body.replace(old, new, 1)
    if pin(output) != after:
        raise ValueError("Imperial scene differs from the exact projected result")
    return output


def run(root, output, *, inverse=False):
    root = root.absolute()
    if root.resolve(strict=True) != root or not root.is_dir():
        raise ValueError("Source root must be an unaliased directory")
    source = root / SCENE
    if source.resolve(strict=True) != source or not source.is_file():
        raise ValueError("Imperial scene must be an unaliased regular file")
    body = source.read_bytes()
    result = replay(body, inverse=inverse)
    if replay(result, inverse=not inverse) != body:
        raise ValueError("Round trip differs from the original Imperial scene")

    if output is not None:
        output = output.absolute()
        if output.resolve() != output or output.is_relative_to(root):
            raise ValueError("Output must be an unaliased path outside the source root")
        # Open exclusively so a concurrent creator cannot be overwritten.
        with output.open("xb") as handle:
            handle.write(result)
        if output.read_bytes() != result:
            raise ValueError("Scratch output readback mismatch")

    return {
        "status": "PASS_OFFLINE_EXACT_REPLAY",
        "source": SCENE.as_posix(),
        "inverse": inverse,
        "input": dict(zip(("bytes", "sha256"), pin(body))),
        "result": dict(zip(("bytes", "sha256"), pin(result))),
        "round_trip_exact": True,
        "output_written": output is not None,
        "native_tested": False,
    }


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source-root", type=Path, required=True)
    cli.add_argument("--inverse", action="store_true")
    cli.add_argument("--output-new", type=Path, help="Absent file in an existing external scratch directory")
    args = cli.parse_args(argv)
    try:
        result = run(args.source_root, args.output_new, inverse=args.inverse)
    except (OSError, ValueError) as error:
        cli.exit(2, f"REFUSED: {error}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

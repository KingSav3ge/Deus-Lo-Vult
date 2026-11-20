"""Read-only preflight for the exact 1180 six-garrison receiver or staged test build."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path, PurePosixPath


def expected_paths(contract, after):
    expected = dict(contract["install_control_pins"])
    scene = contract["scene"]
    if expected.get(scene["path"]) != scene["before"]:
        raise ValueError("Invalid scene control")
    if after:
        expected[scene["path"]] = scene["after"]
    for row in contract["initial_armour0_provider_checks"]:
        path = row["runtime_path"]
        if path in expected or row["expected"] is None:
            raise ValueError(f"Duplicate or unpinned path: {path}")
        expected[path] = row["expected"]
    if len({path.casefold() for path in expected}) != len(expected):
        raise ValueError("Duplicate path under Windows case folding")
    return expected


def verify(root, expected):
    root = root.resolve(strict=True)
    results = {}
    for relative, want in sorted(expected.items()):
        key = PurePosixPath(relative)
        if (not key.parts or key.parts[0] != "data" or ".." in key.parts
                or "\\" in relative or ":" in relative):
            raise ValueError(f"Invalid relative path: {relative}")
        try:
            target = (root.joinpath(*key.parts)).resolve(strict=True)
            if not target.is_relative_to(root) or not target.is_file():
                raise ValueError(f"Path is outside the receiver or is not a file: {relative}")
            with target.open("rb") as stream:
                actual = {"sha256": file_digest(stream, "sha256").hexdigest(), "bytes": stream.tell()}
            results[relative] = {"expected": want, "actual": actual, "matches": actual == want}
        except FileNotFoundError:
            results[relative] = {"expected": want, "actual": None, "matches": False}
    return results


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("receiver", type=Path)
    cli.add_argument("phase", choices=("before", "after"))
    args = cli.parse_args()
    try:
        contract = json.loads(Path(__file__).with_name("GARRISONS.json").read_bytes())
        results = verify(args.receiver, expected_paths(contract, args.phase == "after"))
    except (KeyError, OSError, ValueError) as exc:
        cli.exit(2, f"Stopped: {exc}\n")
    success = all(result["matches"] for result in results.values())
    print(json.dumps({"phase": args.phase, "physical_readback_matches": success,
                      "native_test_result": "NOT_RUN_BY_THIS_TOOL", "files": results}, indent=2))
    return 0 if success else 2


if __name__ == "__main__":
    raise SystemExit(main())

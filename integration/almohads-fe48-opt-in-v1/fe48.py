"""Generate a fresh Almohad FE48 overlay or read back a stopped receiver."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import stat
import render


BASE = render.DIRECTORY
STATES = {
    "": "24cb29477d6bd35e552f9fe3ba81616e8cf317123d02675a15dc8661c2b45513",
    "_grey": "1e732aceb8f3dfb37aec2e9d83b45242f66baf989b56d6d293efb0dd9e27ec07",
    "_roll": "631b08a5a1ad299d3471b6d33d3bc089c51a6a1e9eb2b4df33e30a8c472143de",
    "_select": "3484c23bfb7df84ffe610010dfaab822aef47cb38d4b89bba044414a653703f3",
}
NAMES = {f"symbol48_almohads{suffix}.tga": digest for suffix, digest in STATES.items()}
PATHS = {f"{BASE}/{name}": digest for name, digest in NAMES.items()}
HEADER = bytes.fromhex("0000020000000000000000003b003b002008")
FOOTER = bytes(8) + b"TRUEVISION-XFILE.\0"


def need(test, detail):
    if not test:
        raise ValueError(detail)


def verify_tga(path, body):
    need(len(body) == 13968 and body.startswith(HEADER) and body.endswith(FOOTER)
         and sha256(body).hexdigest() == PATHS[path], f"Original FE48 state pin differs: {path}")


def ordinary(path, folder):
    info = path.lstat()
    need(not stat.S_ISLNK(info.st_mode) and not getattr(info, "st_file_attributes", 0) & 0x400,
         f"Linked or reparse path: {path}")
    need((stat.S_ISDIR if folder else stat.S_ISREG)(info.st_mode), f"Unexpected path type: {path}")


def check_root(root, applied):
    ordinary(root, True)
    for part in BASE.split("/"):
        entries = [p for p in root.iterdir() if p.name.casefold() == part.casefold()]
        if not entries:
            need(not applied, f"Missing applied directory: {part}")
            return
        need(len(entries) == 1 and entries[0].name == part, f"Case-colliding directory: {part}")
        root = entries[0]
        ordinary(root, True)
    entries = list(root.iterdir())
    for target in NAMES:
        stem = target.removesuffix(".tga")
        names = {stem+ext for ext in (".tga", ".dds", ".tga.dds")}
        occupied = [file for file in entries if file.name.casefold() in names]
        if not applied:
            need(not occupied, f"Occupied state or competing name: {target}")
        else:
            need(len(occupied) == 1 and occupied[0].name == target, f"Missing exact or competing applied state: {target}")
            ordinary(occupied[0], False)
            verify_tga(f"{BASE}/{target}", occupied[0].read_bytes())


def generate(output):
    bodies = {render.relative(state): render.render(state) for state in render.SUFFIX}
    need(bodies.keys() == PATHS.keys(), "Rendered path set differs")
    for path, body in bodies.items():
        verify_tga(path, body)

    # Create a separate overlay. Generation never merges with any existing root.
    output.mkdir(exist_ok=False)
    (output / BASE).mkdir(parents=True)
    for path, body in bodies.items():
        with (output / path).open("xb") as stream:
            stream.write(body)
    check_root(output, applied=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("generate").add_argument("root", type=Path, help="new scratch directory")
    for mode in ("check-before", "check-after"):
        actions.add_parser(mode).add_argument("root", type=Path, help="stopped mod root")
    args = parser.parse_args()
    try:
        if args.action == "generate":
            generate(args.root)
        else:
            check_root(args.root, applied=args.action == "check-after")
    except (OSError, ValueError) as error:
        parser.exit(2, f"Held: {error}\n")
    print(json.dumps({
        "action": args.action,
        "scope": "loose paths only",
        "state": "exact" if args.action != "check-before" else "absent",
        "expected": {path: {"bytes": 13968, "sha256": digest} for path, digest in PATHS.items()},
    }, indent=2))


if __name__ == "__main__":
    main()

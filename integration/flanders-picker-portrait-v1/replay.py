"""Read-only Flanders portrait replay for an authorized local source receiver."""

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat

CONTRACT_SHA = "1736c2ad172cade8d9de9586461d77333e3b6ca672349fc33b9faac1b0fd36f3"
HEADER = bytes.fromhex("000002000000000000000000bf0018012008")
REPARSE = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)


def digest(body):
    return hashlib.sha256(body).hexdigest()


def load_contract():
    raw = Path(__file__).with_name("contract.json").read_bytes()
    if digest(raw) != CONTRACT_SHA:
        raise ValueError("Flanders contract digest differs")
    return json.loads(raw)


def node(path, directory=False):
    info = path.lstat()
    correct_type = stat.S_ISDIR if directory else stat.S_ISREG
    if not correct_type(info.st_mode) or getattr(info, "st_file_attributes", 0) & REPARSE:
        raise ValueError(f"linked or wrong-type entry: {path.name}")
    if not directory and info.st_nlink != 1:
        raise ValueError(f"linked file: {path.name}")
    return info


def child(parent, name, directory=False):
    matching = [item for item in parent.iterdir() if item.name.casefold() == name.casefold()]
    if len(matching) != 1 or matching[0].name != name:
        raise ValueError(f"missing, ambiguous or differently cased entry: {name}")
    node(matching[0], directory)
    return matching[0]


def receiver_root(value):
    path = Path(value).absolute()
    if ".." in path.parts or not path.anchor:
        raise ValueError("use an unambiguous receiver directory")
    root = Path(path.anchor)
    for name in path.parts[1:]:
        root = child(root, name, directory=True)
    return root


def member(root, name, directory=False):
    parts = PurePosixPath(name).parts
    for part in parts[:-1]:
        root = child(root, part, directory=True)
    return child(root, parts[-1], directory)


def identity(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def read_exact(path, expected):
    before = node(path)
    size = expected["bytes"]
    if before.st_size != size:
        raise ValueError(f"stale length: {path.name}")
    with path.open("rb") as stream:
        body = stream.read(size + 1)
    if identity(node(path)) != identity(before) or len(body) != size or digest(body) != expected["sha256"]:
        raise ValueError(f"stale body: {path.name}")
    return body


def derive(root, contract, state):
    """Return the sole candidate bytes to a caller. This function performs no writes."""
    if state not in ("before", "after"):
        raise ValueError("unknown receiver state")
    root = receiver_root(root)
    if any(member(root, "packs", directory=True).iterdir()):
        raise ValueError("mod pack directory is no longer empty")
    for name, expected in contract["preserve"].items():
        read_exact(member(root, name), expected)
    target = PurePosixPath(contract["destination"])
    parent = member(root, target.parent.as_posix(), directory=True)
    candidates = [
        item.name for item in parent.iterdir()
        if item.name.rstrip(" .").casefold() == "flanders" or item.name.casefold().startswith("flanders.")
    ]
    if candidates != ([] if state == "before" else [target.name]):
        raise ValueError("wrong Flanders destination state or competing alias")
    pin = contract["portrait"]
    body = read_exact(member(root, contract["source"]), pin)
    if not body.startswith(HEADER) or len(body) < 18 + 191 * 280 * 4:
        raise ValueError("unexpected Flanders portrait layout")
    if state == "after" and read_exact(member(root, target.as_posix()), pin) != body:
        raise ValueError("destination differs from the exact donor")
    return body


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receiver", type=Path, required=True)
    parser.add_argument("--expect", choices=("before", "after"), default="before")
    args = parser.parse_args()
    try:
        contract = load_contract()
        derive(args.receiver, contract, args.expect)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"HOLD: {exc}\n")
    print(json.dumps({
        "status": "EXACT_RECEIVER", "main": contract["main"], "state": args.expect,
        "source": contract["source"], "destination": contract["destination"],
        "portrait": contract["portrait"], "protected_pins": len(contract["preserve"]),
    }, sort_keys=True))


if __name__ == "__main__":
    main()

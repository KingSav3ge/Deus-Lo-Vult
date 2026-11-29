"""Verify or replay the two Trial D locale streams against an authorized receiver."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import sys

CONTRACT_SHA256 = "5d975b3ee0f75a8e1d18e57b96eda22d60597bf4e53c9e15a66931ad17436743"
INSERT = "{AYYUBIDS_UNIT}Ghulams\r\n".encode("utf-16le")
ANCHOR = "{EGYPT_UNIT}Mamluks \r\n".encode("utf-16le")
BOM = b"\xff\xfe"
REPARSE_POINT = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)


def sha(body):
    return hashlib.sha256(body).hexdigest()


def fingerprint(body):
    return {"bytes": len(body), "sha256": sha(body)}


def load_contract():
    raw = Path(__file__).with_name("contract.json").read_bytes()
    if sha(raw) != CONTRACT_SHA256:
        raise ValueError("Trial D contract pin differs")
    return json.loads(raw)


def edit(raw, row, offset, *, inverse=False):
    """Return the verified opposite stream; the inverse subtracts the exact row."""
    before, after = ("after", "before") if inverse else ("before", "after")
    if fingerprint(raw) != row[before]:
        raise ValueError(f"wrong locale input: {row['path']}")
    if not raw.startswith(BOM) or offset < len(BOM) + len(ANCHOR) or offset % 2:
        raise ValueError("invalid UTF-16LE insertion boundary")
    if raw[offset - len(ANCHOR):offset] != ANCHOR:
        raise ValueError("Trial D anchor differs")
    if inverse:
        if raw[offset:offset + len(INSERT)] != INSERT:
            raise ValueError("Trial D inverse row differs")
        out = raw[:offset] + raw[offset + len(INSERT):]
    else:
        out = raw[:offset] + INSERT + raw[offset:]
    if fingerprint(out) != row[after]:
        raise ValueError(f"wrong locale output: {row['path']}")
    return out


def child(parent, name, *, directory=False, optional=False):
    matches = [item for item in parent.iterdir() if item.name.casefold() == name.casefold()]
    if not matches and optional:
        return None
    if len(matches) != 1 or matches[0].name != name:
        raise ValueError(f"missing or aliased receiver entry: {name}")
    path = matches[0]
    info = path.lstat()
    good_type = stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)
    if (not good_type or getattr(info, "st_file_attributes", 0) & REPARSE_POINT
            or (not directory and info.st_nlink != 1)):
        raise ValueError(f"linked or wrong-type receiver entry: {name}")
    return path


def receiver_root(value):
    path = Path(value)
    if ".." in path.parts or (path.anchor and not path.is_absolute()):
        raise ValueError("use an unambiguous receiver directory")
    path = Path.cwd() / path
    root = Path(path.anchor)
    for name in path.parts[1:]:
        root = child(root, name, directory=True)
    return root


def resolve_member(root, rel):
    parts = Path(rel).parts
    for name in parts[:-1]:
        root = child(root, name, directory=True)
    return child(root, parts[-1])


def file_sample(path, lengths, *, stream=False):
    """Read only bounded expected sizes. Return just a pin when streaming art."""
    def identity(info):
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                or getattr(info, "st_file_attributes", 0) & REPARSE_POINT):
            raise ValueError(f"linked or wrong-type receiver entry: {path.name}")
        return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns

    state = identity(path.lstat())
    if state[2] not in lengths:
        raise ValueError(f"wrong input size: {path.name}")
    with path.open("rb") as reader:
        if identity(os.fstat(reader.fileno())) != state:
            raise ValueError(f"input changed before reading: {path.name}")
        if stream:
            digest = hashlib.sha256()
            remaining = state[2]
            while remaining:
                block = reader.read(min(remaining, 65536))
                if not block:
                    raise ValueError(f"short input: {path.name}")
                remaining -= len(block)
                digest.update(block)
            data = {"bytes": state[2], "sha256": digest.hexdigest()}
        else:
            data = reader.read(state[2])
            if len(data) != state[2]:
                raise ValueError(f"short input: {path.name}")
        if reader.read(1) or identity(os.fstat(reader.fileno())) != state or identity(path.lstat()) != state:
            raise ValueError(f"input changed while reading: {path.name}")
    return data


def replay_pair(receiver, *, expect=None):
    """Return a metadata report and the two opposite locale streams in memory."""
    return _replay(receiver, load_contract(), expect)


def _replay(receiver, contract, expect):
    root = receiver_root(receiver)
    inputs = []
    for row in contract["mirrors"]:
        path = resolve_member(root, row["path"])
        raw = file_sample(path, {row["before"]["bytes"], row["after"]["bytes"]})
        pin = fingerprint(raw)
        state = next((s for s in ("before", "after") if pin == row[s]), None)
        if state is None:
            raise ValueError(f"unrecognized locale contents: {row['path']}")
        inputs.append((state, row, raw))
    states = {state for state, _, _ in inputs}
    if len(states) != 1:
        raise ValueError("mixed caption mirror states")
    state = states.pop()
    if expect is not None and state != expect:
        raise ValueError(f"expected receiver state {expect}, found {state}")

    art = contract["portrait"]
    pin = {key: art[key] for key in ("bytes", "sha256")}
    donor = resolve_member(root, art["source"])
    if file_sample(donor, {pin["bytes"]}, stream=True) != pin:
        raise ValueError("portrait donor pin differs")
    parts = Path(art["path"]).parts
    parent = root
    for name in parts[:-2]:
        parent = child(parent, name, directory=True)
    folder = child(parent, parts[-2], directory=True, optional=True)
    if state == "before":
        if folder is not None:
            raise ValueError("portrait destination is occupied in before state")
    else:
        if folder is None:
            raise ValueError("portrait is absent in after state")
        target = child(folder, parts[-1])
        if len(list(folder.iterdir())) != 1 or file_sample(target, {pin["bytes"]}, stream=True) != pin:
            raise ValueError("installed portrait scope or pin differs")

    inverse = state == "after"
    outputs = {}
    rows = []
    for _, row, raw in inputs:
        out = edit(raw, row, contract["offset"], inverse=inverse)
        if edit(out, row, contract["offset"], inverse=not inverse) != raw:
            raise ValueError("locale replay did not round-trip")
        outputs[row["path"]] = out
        rows.append({"path": row["path"], "input": fingerprint(raw), "output": fingerprint(out)})
    report = {
        "status": "VERIFIED_READ_ONLY",
        "main": contract["main"],
        "state": state,
        "direction": "inverse" if inverse else "forward",
        "offset": contract["offset"],
        "row_bytes": len(INSERT),
        "mirrors": rows,
        "portrait": {
            "source": art["source"], "path": art["path"], **pin,
            "target": "verified_present" if inverse else "verified_absent",
        },
    }
    return report, outputs


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receiver", type=Path, help="authorized receiver directory")
    parser.add_argument("--expect", choices=("before", "after"), help="require an explicit receiver state")
    args = parser.parse_args(argv)
    try:
        report, _ = replay_pair(args.receiver, expect=args.expect)
    except ValueError as exc:
        parser.exit(2, f"HOLD: {exc}\n")
    except OSError as exc:
        parser.exit(2, f"HOLD: receiver I/O failed ({exc.errno})\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    sys.exit(main())

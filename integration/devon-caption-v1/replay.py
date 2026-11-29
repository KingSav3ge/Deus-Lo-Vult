"""Verify the Devon display-only edit on the exact repository overlay mirrors."""

import argparse
import hashlib
import json
from pathlib import Path


PINS = json.loads(Path(__file__).with_name("PINS.json").read_bytes())
BOM = b"\xff\xfe"
ENCODING = "utf-16le"


def pin(raw):
    git_header = f"blob {len(raw)}\0".encode("ascii")
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob_sha1": hashlib.sha1(git_header + raw).hexdigest()}


def splice(raw, scope, controls, *, inverse=False):
    if not raw.startswith(BOM) or len(raw) % 2:
        raise ValueError("Expected an aligned UTF-16LE table with a BOM")
    rows = raw[len(BOM):].decode(ENCODING).splitlines(keepends=True)
    end = bytes.fromhex(scope["terminator"]).decode(ENCODING)
    old, new = scope["before"], scope["after"]
    if inverse:
        old, new = new, old
    target = {"key": scope["key"], "line": scope["line"], "value": old}
    for record in (target, *controls):
        anchor = "{" + record["key"] + "}"
        matches = [i for i, row in enumerate(rows) if row.startswith(anchor)]
        if matches != [record["line"] - 1] or rows[matches[0]] != anchor + record["value"] + end:
            raise ValueError(f"Wrong row, value or duplicate key for {record['key']}")

    row_start = len(BOM) + len("".join(rows[:scope["line"] - 1]).encode(ENCODING))
    anchor_size = len(("{" + scope["key"] + "}").encode(ENCODING))
    offset = row_start + anchor_size
    if offset != scope["value_offset"]:
        raise ValueError("Exact caption value offset differs")
    old_raw = old.encode(ENCODING)
    return raw[:offset] + new.encode(ENCODING) + raw[offset + len(old_raw):]


def verify_receiver(raw, receiver, scope, controls, *, inverse=False):
    start, finish = ("after", "before") if inverse else ("before", "after")
    if pin(raw) != receiver[start]:
        raise ValueError("Exact repository mirror input differs")
    result = splice(raw, scope, controls, inverse=inverse)
    if pin(result) != receiver[finish] or splice(result, scope, controls, inverse=not inverse) != raw:
        raise ValueError("Output pin or exact inverse differs")
    return result


def verify(root, *, inverse=False):
    root = root.absolute()
    if root.resolve(strict=True) != root or not root.is_dir():
        raise ValueError("Expected an unaliased repository root")
    results = {}
    for relative, receiver in PINS["repository_receivers"].items():
        path = root / relative
        if path.resolve(strict=True) != path or not path.is_file():
            raise ValueError(f"Expected an ordinary repository provider: {relative}")
        raw = path.read_bytes()
        result = verify_receiver(raw, receiver, PINS["scope"], PINS["controls"], inverse=inverse)
        results[relative] = {"input": pin(raw), "output": pin(result), "exact_inverse": True}
    return results


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("repository_root", type=Path)
    cli.add_argument("--inverse", action="store_true")
    args = cli.parse_args()
    try:
        mirrors = verify(args.repository_root, inverse=args.inverse)
    except (OSError, ValueError) as error:
        cli.exit(1, f"REFUSED: {error}\n")
    print(json.dumps({"status": "PASS_SOURCE_PREVIEW", "mirrors": mirrors}, indent=2))


if __name__ == "__main__":
    main()

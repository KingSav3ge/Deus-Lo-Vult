"""Replay the accepted Imperial Rum subtitle into a fresh scratch pair."""

import argparse
import hashlib
import json
from pathlib import Path
import re
from stat import FILE_ATTRIBUTE_REPARSE_POINT, S_ISLNK, S_ISREG


KEY = "IMPERIAL_CAMPAIGN_RUM_TITLE"
OLD = "Tīmūrīyān"
NEW = "Rum"
OFFSET = 24592
TABLES = ("data/text/campaign_descriptions.txt", "data/text/english/campaign_descriptions.txt")
SOURCE = "authoring/current-source36/"
SOURCE_PINS = {
    "source": (
        (170626, "fe5b3075b65378f7fde376e917390f9b09e30a1548a315743bf8d0046d166719"),
        (170614, "2b4db7918942fe2fb9c3dfe5578ea795d9f5b44654b72ccc542774cdd97bbb2f"),
    ),
    "source-after-poland": (
        (170604, "807d1d900b588be6ca39d2464e248423ce80e5c20e8371784a23484afa7a798f"),
        (170592, "428a58e516184ccdd56f7b2bacb9f5b2924369e42124f65d22c0cfe05a015697"),
    ),
}
INSTALLED_PIN = (170026, "24f47faf5e0fa7d658aa76d983c056b7e9330b8161f3efbf64120a2a4ce64e87")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pin(data):
    return len(data), hashlib.sha256(data).hexdigest()


def check_path(path):
    for node in (*path.parents, path):
        info = node.lstat()
        require(not S_ISLNK(info.st_mode) and not
                (getattr(info, "st_file_attributes", 0) & FILE_ATTRIBUTE_REPARSE_POINT),
                f"aliased path: {node}")
    return info


def title(data):
    require(data.startswith(b"\xff\xfe"), "expected UTF-16LE BOM")
    text = data[2:].decode("utf-16-le")
    matches = list(re.finditer(r"^\{" + KEY + r"\}([^\r\n]*)", text, re.M | re.I))
    require(len(matches) == 1 and matches[0][0].startswith("{" + KEY + "}"),
            "missing, ambiguous, or differently cased Imperial Rum key")
    match = matches[0]
    return 2 + len(text[:match.start(1)].encode("utf-16-le")), match[1]


def transform(data, profile, inverse):
    if profile == "installed-check":
        require(pin(data) == INSTALLED_PIN and title(data)[1] == NEW,
                "installed locale differs from the accepted post-Poland Rum receiver")
        return data

    before, after = SOURCE_PINS[profile]
    old, new = OLD, NEW
    if inverse:
        before, after = after, before
        old, new = new, old
    actual = pin(data)
    require(inverse or actual != after, f"Rum is already applied for {profile}")
    require(actual == before, f"wrong whole-file preimage for {profile}")
    require(title(data) == (OFFSET, old), "exact Imperial Rum value or byte offset differs")
    old_bytes, new_bytes = old.encode("utf-16-le"), new.encode("utf-16-le")
    result = data[:OFFSET] + new_bytes + data[OFFSET + len(old_bytes):]
    require(pin(result) == after and title(result) == (OFFSET, new), "postimage differs")
    require(result[:OFFSET] + old_bytes + result[OFFSET + len(new_bytes):] == data,
            "exact inverse differs")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--profile", choices=(*SOURCE_PINS, "installed-check"), required=True)
    parser.add_argument("--inverse", action="store_true")
    parser.add_argument("--output-new", help="fresh immediate child name in the working directory")
    args = parser.parse_args()
    try:
        installed = args.profile == "installed-check"
        require(not installed or (not args.inverse and args.output_new is None),
                "the installed profile is read-only")
        root = args.source_root.absolute()
        prefix = "" if installed else SOURCE
        outputs = {}
        for table in TABLES:
            relative = prefix + table
            path = root / relative
            require(S_ISREG(check_path(path).st_mode), f"expected a regular locale file: {path}")
            outputs[relative] = transform(path.read_bytes(), args.profile, args.inverse)
        require(len(set(outputs.values())) == 1, "locale mirrors differ")
        if args.output_new is not None:
            require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", args.output_new),
                    "expected a fresh immediate child name")
            cwd = Path.cwd()
            check_path(cwd)
            destination = cwd / args.output_new
            require(not destination.is_relative_to(root) and not root.is_relative_to(destination),
                    "output overlaps the input tree")
            destination.mkdir(exist_ok=False)
            for relative, data in outputs.items():
                output = destination / relative
                output.parent.mkdir(parents=True, exist_ok=True)
                with output.open("xb") as stream:
                    stream.write(data)
                require(output.read_bytes() == data, f"output readback differs: {relative}")
        print(json.dumps({"status": "ALREADY_COVERED" if installed else "VERIFIED_REPLAY",
                          "key": KEY, "profile": args.profile,
                          "written": args.output_new is not None,
                          "outputs": {name: dict(zip(("bytes", "sha256"), pin(data)))
                                      for name, data in outputs.items()}}, indent=2))
    except (ValueError, OSError) as error:
        parser.exit(2, f"Refused: {error}\n")


if __name__ == "__main__":
    main()

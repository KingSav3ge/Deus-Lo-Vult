"""Stage the established Imperial Ireland subtitle after Poland and Rum."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from stat import FILE_ATTRIBUTE_REPARSE_POINT, S_ISLNK, S_ISREG


TABLES = ("data/text/campaign_descriptions.txt", "data/text/english/campaign_descriptions.txt")
PREFIX = "authoring/current-source36/"
KEY = "IMPERIAL_CAMPAIGN_IRELAND_TITLE"
HISTORICAL = "HISTORICAL_CAMPAIGN_IRELAND_TITLE"
OLD = "        The Lordship of Ireland"
NEW = "        Ireland"
KEY_OFFSET = 172
BEFORE = (170592, "428a58e516184ccdd56f7b2bacb9f5b2924369e42124f65d22c0cfe05a015697")
AFTER = (170560, "83cbb6bf229abea9da5217d671e90e6f2e32b99e8f8188142f771bd55a181953")
INSTALLED = (170026, "24f47faf5e0fa7d658aa76d983c056b7e9330b8161f3efbf64120a2a4ce64e87")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def pin(body):
    return len(body), sha256(body).hexdigest()


def guarded_path(path):
    for part in (*path.parents, path):
        info = part.lstat()
        require(not S_ISLNK(info.st_mode) and not
                (getattr(info, "st_file_attributes", 0) & FILE_ATTRIBUTE_REPARSE_POINT),
                f"aliased path: {part}")
    return info


def caption(body, key):
    require(body.startswith(b"\xff\xfe"), "expected UTF-16LE BOM")
    text = body[2:].decode("utf-16-le")
    matches = list(re.finditer(r"^\{" + key + r"\}([^\r\n]*)\r\n", text, re.I | re.M))
    require(len(matches) == 1 and matches[0][0].startswith("{" + key + "}"),
            f"expected one exact CRLF caption for {key}")
    match = matches[0]
    return 2 + len(text[:match.start()].encode("utf-16-le")), match[1]


def title_row(value):
    return ("{" + KEY + "}" + value + "\r\n").encode("utf-16-le")


def transform(body, inverse=False):
    before, after = (AFTER, BEFORE) if inverse else (BEFORE, AFTER)
    old, new = (NEW, OLD) if inverse else (OLD, NEW)
    actual = pin(body)
    require(inverse or actual != after, "Ireland subtitle is already applied")
    require(actual == before, "unknown source mirror; run Poland then Rum first")
    require(caption(body, KEY) == (KEY_OFFSET, old), "Imperial Ireland anchor differs")
    require(caption(body, HISTORICAL)[1] == OLD, "Historical Ireland control differs")
    a, b = title_row(old), title_row(new)
    out = body[:KEY_OFFSET] + b + body[KEY_OFFSET + len(a):]
    require(pin(out) == after and caption(out, KEY) == (KEY_OFFSET, new), "output differs")
    require(out[:KEY_OFFSET] + a + out[KEY_OFFSET + len(b):] == body, "inverse differs")
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--installed-check", action="store_true")
    parser.add_argument("--inverse", action="store_true")
    parser.add_argument("--output-new", help="a fresh immediate child of the scratch working directory")
    args = parser.parse_args()
    try:
        installed = args.installed_check
        require(not installed or (not args.inverse and args.output_new is None), "installed check is read-only")
        root = args.source_root.absolute()
        paths = tuple(table if installed else PREFIX + table for table in TABLES)
        copies = {}
        for relative in paths:
            path = root / relative
            require(S_ISREG(guarded_path(path).st_mode), f"expected regular file: {path}")
            copies[relative] = path.read_bytes()
        require(len(set(copies.values())) == 1, "locale mirrors differ")
        if installed:
            body = copies[paths[0]]
            require(pin(body) == INSTALLED, "installed locale pin drift; no classification")
            offset, value = caption(body, KEY)
            require(value.strip() in ("Ireland", "The Lordship of Ireland"), "unexpected installed Ireland caption")
            print(json.dumps({"status": "ALREADY_CORRECT" if value.strip() == "Ireland" else "IMPERIAL_SUBTITLE_MISMATCH",
                              "key": KEY, "value": value, "key_offset": offset, "files": paths,
                              "pin": pin(body), "written": False}, indent=2))
            return
        outputs = {relative: transform(body, args.inverse) for relative, body in copies.items()}
        if args.output_new is not None:
            require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", args.output_new), "expected a fresh child name")
            guarded_path(Path.cwd())
            target = Path.cwd() / args.output_new
            require(not target.is_relative_to(root) and not root.is_relative_to(target), "output overlaps input")
            target.mkdir(exist_ok=False)
            for relative, body in outputs.items():
                path = target / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("xb") as stream:
                    stream.write(body)
                require(path.read_bytes() == body, f"scratch readback differs for {relative}")
        print(json.dumps({"status": "VERIFIED_SOURCE_REPLAY", "written": args.output_new is not None,
                          "outputs": {name: pin(body) for name, body in outputs.items()}}, indent=2))
    except (OSError, ValueError) as error:
        parser.exit(2, f"Refused: {error}\n")


if __name__ == "__main__":
    main()

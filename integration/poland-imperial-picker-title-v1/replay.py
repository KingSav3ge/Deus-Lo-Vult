"""Exact title-only replay for the Spring 1180 Poland picker subtitle."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from stat import FILE_ATTRIBUTE_REPARSE_POINT

HERE = Path(__file__).resolve().parent
KEY = "IMPERIAL_CAMPAIGN_POLAND_TITLE"
OLD = "The Kingdom and Duchy of Polska"
NEW = "Piast Principalities"
TABLES = ("data/text/campaign_descriptions.txt", "data/text/english/campaign_descriptions.txt")
PREFIX = {"installed": "", "source": "authoring/current-source36/"}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def safe(path):
    for node in (path, *path.parents):
        info = node.lstat()
        require(not node.is_symlink() and not
                (getattr(info, "st_file_attributes", 0) & FILE_ATTRIBUTE_REPARSE_POINT),
                f"aliased path: {node}")


def pin(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def keyed_value(body, key):
    require(body.startswith(b"\xff\xfe"), "expected UTF-16LE BOM")
    text = body[2:].decode("utf-16-le")
    matches = list(re.finditer(r"^\{(" + re.escape(key) + r")\}([^\r\n]*)",
                               text, flags=re.I | re.M))
    require(len(matches) == 1 and matches[0][1] == key, f"missing or ambiguous key: {key}")
    hit = matches[0]
    return 2 + len(text[:hit.start(2)].encode("utf-16-le")), text.count("\n", 0, hit.start()) + 1, hit[2]


def transform(body, record, inverse=False):
    first, last = ("after", "before") if inverse else ("before", "after")
    before, after = (NEW, OLD) if inverse else (OLD, NEW)
    require(pin(body) == record[first], f"{first} whole-file pin differs")
    offset, line, current = keyed_value(body, KEY)
    require((offset, line, current) == (record["offset"], record["line"], before),
            "exact Imperial title row differs")
    require(keyed_value(body, "HISTORICAL_CAMPAIGN_POLAND_TITLE")[2] == OLD,
            "historical control differs")
    a, b = (entry.encode("utf-16-le") for entry in (before, after))
    result = body[:offset] + b + body[offset + len(a):]
    require(pin(result) == record[last] and keyed_value(result, KEY) == (offset, line, after),
            f"{last} pin or keyed title differs")
    require(result[:offset] + a + result[offset + len(b):] == body, "exact inverse differs")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--profile", choices=PREFIX, required=True)
    parser.add_argument("--inverse", action="store_true")
    parser.add_argument("--output-new", help="fresh child folder under this work directory")
    args = parser.parse_args()
    try:
        source = args.source_root.absolute()
        evidence = json.loads((HERE / "PINS.json").read_bytes())
        require(evidence["key"] == KEY and set(evidence[args.profile]) == set(TABLES),
                "wrong replay contract")
        outputs = {}
        for table in TABLES:
            relative = PREFIX[args.profile] + table
            path = source / relative
            safe(path)
            outputs[relative] = transform(path.read_bytes(), evidence[args.profile][table], args.inverse)
        require(len(set(outputs.values())) == 1, "locale mirrors differ")
        if args.output_new:
            require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", args.output_new),
                    "expected a fresh immediate child name")
            safe(HERE)
            destination = HERE / args.output_new
            require(destination != source and not destination.is_relative_to(source)
                    and not source.is_relative_to(destination), "output collides with inputs")
            destination.mkdir(exist_ok=False)
            for path, data in outputs.items():
                target = destination / path
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open("xb") as stream:
                    stream.write(data)
                require(target.read_bytes() == data, f"output readback differs: {path}")
        print(json.dumps({"outputs": {path: pin(data) for path, data in outputs.items()},
                          "written": bool(args.output_new)}, indent=2))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(2, f"Refused: {exc}\n")


if __name__ == "__main__":
    main()

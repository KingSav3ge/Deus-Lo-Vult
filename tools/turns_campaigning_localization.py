"""Verify or stage reversible TurnsCampaigning localization in both DLVA VnV mirrors."""

import argparse
from codecs import BOM_UTF16_LE
from hashlib import sha256
import json
from pathlib import Path
import re
import tempfile


MIRRORS = (
    Path("data/text/export_VnVs.txt"),
    Path("data/text/english/export_VnVs.txt"),
)
LABELS = {
    "Campaigning_Less_than_a_Year": ("Inexperienced Campaigner", "Inexperienced Campaigner"),
    "Campaigning_One_Year": ("One Year Campaigning", "Practiced Campaigner"),
    "Campaigning_Three_Years": ("Three Years Campaigning", "Capable Campaigner"),
    "Campaigning_Five_Years": ("Five Years Campaigning", "Experienced Campaigner"),
    "Campaigning_Seven_Years": ("Seven Years Campaigning", "Seasoned Campaigner"),
    "Campaigning_Ten_Years": ("Ten Years Campaigning", "Veteran Campaigner"),
    "Campaigning_15_Years": ("Fifteen Years Campaigning", "Accomplished Campaigner"),
    "Campaigning_20_Years": ("Twenty Years Campaigning", "Distinguished Campaigner"),
    "Campaigning_25_Years": ("Twentyfive Years Campaigning", "Renowned Campaigner"),
}
KEYS_BY_CASE = {key.casefold(): key for key in LABELS}
HEADER = re.compile(r"(?m)^[ \t]*\{([^{}\r\n]+)\}([^\r\n]*)")
DESCRIPTION_LINES = {
    "Campaigning_One_Year_desc": (
        "A year's campaign experience has blessed this man with an eye for the subtleties of terrain.",
        "Campaign experience has given this man an eye for the subtleties of terrain.",
    ),
    "Campaigning_Three_Years_desc": (
        "Three years of hard campaigning have taught some valuable insights for the years ahead.",
        "Hard campaigning has taught this man lessons he can put to use on future campaigns.",
    ),
    "Campaigning_Five_Years_desc": (
        "With five years of campaigning, this man not only understands the lay of the land...he can put this knowledge to good use in the service of the crown.",
        "Campaigning has taught this man to read the lay of the land and put that knowledge to use in the service of the crown.",
    ),
    "Campaigning_Seven_Years_desc": (
        "Seven years campaigning... an itch or two perhaps, but this man is no less a survivor.",
        "Hard campaigning has left this man with an itch or two, but he is no less a survivor.",
    ),
    "Campaigning_Ten_Years_desc": (
        "With a decade of experience in the arts of war, this man knows how to turn the tables on his foe.",
        "His experience in the arts of war has taught this man how to turn the tables on his foe.",
    ),
    "Campaigning_15_Years_desc": (
        "Fifteen years in the saddle has taught this man how to rally men to battle.",
        "Long practice in the saddle has taught this man how to rally men to battle.",
    ),
    "Campaigning_20_Years_desc": (
        "Twenty years, anon?  Only a superb leader of men treads this noble path.",
        "Only a superb leader of men earns such distinction on campaign.",
    ),
    "Campaigning_25_Years_desc": (
        "What more could a man give than twenty-and-five long years in the service of his soverign?",
        "This renowned campaigner has given much in the service of his sovereign.",
    ),
}
DESCRIPTION_KEYS_BY_CASE = {key.casefold(): key for key in DESCRIPTION_LINES}
DESCRIPTION_RECORD = re.compile(r"\r?\n([ \t]*)([^\r\n]+)\r?\n")


def identity(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def description_spans(source, reverse):
    spans, seen = [], set()
    for header in HEADER.finditer(source):
        key, payload = header.groups()
        canonical = DESCRIPTION_KEYS_BY_CASE.get(key.strip().casefold())
        if canonical is None:
            continue
        if key != canonical or key in seen or payload.strip(" \t"):
            raise ValueError(f"ambiguous or duplicate description key: {key}")
        record = DESCRIPTION_RECORD.match(source, header.end())
        effect_header = None if record is None else HEADER.match(source, record.end())
        if effect_header is None or effect_header.group(1) != key.removesuffix("_desc") + "_effects_desc":
            raise ValueError(f"{key}: expected one-line description followed by its effect key")
        seen.add(key)
        old, new = DESCRIPTION_LINES[key]
        before, after = (new, old) if reverse else (old, new)
        if record.group(2).rstrip(" \t") != before:
            raise ValueError(f"{key}: description differs from the reviewed preimage")
        start = record.start(2)
        spans.append((start, start + len(before), after))
    if seen != DESCRIPTION_LINES.keys():
        raise ValueError("missing description keys: " + ", ".join(sorted(DESCRIPTION_LINES.keys() - seen)))
    return spans


def transform(raw, reverse=False, include_descriptions=False):
    if not raw.startswith(BOM_UTF16_LE):
        raise ValueError("expected the pinned UTF-16LE localization format with BOM")
    source = raw[len(BOM_UTF16_LE):].decode("utf-16-le")
    if "\x00" in source or "\r" in source.replace("\r\n", ""):
        raise ValueError("unexpected NUL or bare CR in localization")

    spans, seen = [], set()
    for header in HEADER.finditer(source):
        key, payload = header.groups()
        canonical = KEYS_BY_CASE.get(key.strip().casefold())
        if canonical is None:
            continue
        if key != canonical or key in seen:
            raise ValueError(f"ambiguous or duplicate display key: {key}")
        seen.add(key)
        before, after = LABELS[key]
        if reverse:
            before, after = after, before
        if payload.strip(" \t") != before:
            raise ValueError(f"{key}: display value differs from the reviewed preimage")
        if before != after:
            start = header.start(2) + len(payload) - len(payload.lstrip(" \t"))
            spans.append((start, start + len(before), after))
    if seen != LABELS.keys():
        raise ValueError("missing display keys: " + ", ".join(sorted(LABELS.keys() - seen)))
    if include_descriptions:
        spans.extend(description_spans(source, reverse))
        spans.sort()

    # Copy all bytes outside the display values straight from the input. Convert
    # character boundaries to encoded offsets so surrogate pairs stay intact.
    output = bytearray(BOM_UTF16_LE)
    previous_end = 0
    offset = len(BOM_UTF16_LE)
    for start, end, value in spans:
        prefix_size = len(source[previous_end:start].encode("utf-16-le"))
        value_size = len(source[start:end].encode("utf-16-le"))
        output.extend(raw[offset:offset + prefix_size])
        output.extend(value.encode("utf-16-le"))
        offset += prefix_size + value_size
        previous_end = end
    output.extend(raw[offset:])
    return bytes(output)


def whole_sha(value):
    if not re.fullmatch(r"[a-fA-F0-9]{64}", value):
        raise argparse.ArgumentTypeError("expected a 64-digit SHA-256")
    return value.lower()


def plan(root, before_hashes, reverse=False, result_hashes=None, include_descriptions=False):
    results, report = {}, {}
    paths = []
    for n, mirror in enumerate(MIRRORS):
        path = root / mirror
        if path.resolve(strict=True) != path or not path.is_file():
            raise ValueError(f"{mirror}: expected an unaliased regular file")
        if any(path.samefile(previous) for previous in paths):
            raise ValueError("both mirrors must identify separate files")
        paths.append(path)
        body = path.read_bytes()
        before = identity(body)
        if before["sha256"] != before_hashes[n]:
            raise ValueError(f"{mirror}: whole-file SHA-256 differs from supplied pin")
        try:
            result = transform(body, reverse, include_descriptions)
            if transform(result, not reverse, include_descriptions) != body:
                raise ValueError("byte-identical inverse failed")
        except ValueError as error:
            raise ValueError(f"{mirror}: {error}") from error
        after = identity(result)
        if result_hashes is not None and after["sha256"] != result_hashes[n]:
            raise ValueError(f"{mirror}: output SHA-256 differs from supplied pin")
        results[mirror] = result
        report[mirror.as_posix()] = {"before": before, "after": after, "inverse_matches_before": True}
    return results, report


def write_pair(output, results):
    """Publish the complete staging data directory into a new scratch root."""
    with tempfile.TemporaryDirectory(prefix=".turns-campaigning-", dir=output.parent) as directory:
        pending = Path(directory)
        for path, body in results.items():
            destination = pending / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(body)
            if destination.read_bytes() != body:
                raise ValueError(f"{path}: staged byte readback mismatch")
        output.mkdir(exist_ok=False)
        try:
            (pending / "data").rename(output / "data")
        except OSError:
            output.rmdir()
            raise


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("direction", choices=("forward", "reverse"))
    cli.add_argument("--input-root", required=True, type=Path, help="Root containing the two read-only mirrors")
    cli.add_argument("--before-sha256", required=True, type=whole_sha, nargs=2,
                     metavar=("PLAIN", "ENGLISH"))
    cli.add_argument("--result-sha256", type=whole_sha, nargs=2, metavar=("PLAIN", "ENGLISH"))
    cli.add_argument("--include-descriptions", action="store_true", help="Also update eight reviewed descriptions")
    cli.add_argument("--output-new", type=Path, help="Absent disjoint scratch root. Omit for a read-only plan.")
    args = cli.parse_args(argv)
    try:
        root = args.input_root.resolve(strict=True)
        output = args.output_new
        if output is not None:
            output = output.absolute()
            if (output.resolve() != output or output.exists()
                    or output.is_relative_to(root) or root.is_relative_to(output)):
                raise ValueError("output must be an absent unaliased scratch root disjoint from inputs")
        results, report = plan(root, args.before_sha256, args.direction == "reverse", args.result_sha256,
                               args.include_descriptions)
        if output is not None:
            write_pair(output, results)
    except (OSError, ValueError) as error:
        cli.exit(2, f"REFUSED: {error}\n")
    print(json.dumps({"direction": args.direction, "wrote_scratch_pair": output is not None,
                      "display_values_changed_per_mirror": 8,
                      "descriptions_changed_per_mirror": len(DESCRIPTION_LINES) if args.include_descriptions else 0,
                      "native": "NOT_RUN", "mirrors": report}, indent=2))


if __name__ == "__main__":
    main()

"""Replay or reverse a pinned dual-locale caption history without default writes."""
import argparse
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re


BASE = "6da313a841f0041e902dcc9595349ea8ae6d7a8a"
BASE_TREE = "5400d76b695400ae0c7af0155d78fecbe43c346f"
EVIDENCE = Path(__file__).with_name("EVIDENCE.json")
EVIDENCE_PIN = (34386, "b5c2c1af6e78c312de7d666c09acefa684444c153a351820d2cb2c72f99d8fe7")
SCHEMA = "dlva-installed-dual-locale-sparse-replay-evidence/1"
LOCALES = ("generic", "english")
TABLE = "imperial_campaign_regions_and_settlement_names.txt"
PATHS = {"generic": f"data/text/{TABLE}", "english": f"data/text/english/{TABLE}"}
ENCODING = "utf-16-le"
ROW = re.compile(r"^[ \t]*\{([^{}]+)\}([^\r\n]*)")
LINES = re.compile(r"[^\r\n]*(?:\r\n|\r|\n|$)")


@dataclass(frozen=True)
class Edit:
    key: str
    captions: tuple[str, str]
    line: int
    offsets: tuple[int, int]
    operands: tuple[bytes, bytes]
    relative: int


@dataclass(frozen=True)
class Step:
    identifier: str
    pins: tuple[tuple, tuple]
    edits: tuple[Edit, ...]


def require(valid, reason):
    if not valid:
        raise ValueError(reason)


def pin(body):
    return len(body), sha256(body).hexdigest()


def fingerprint(record):
    require(isinstance(record, list) and len(record) == 2, "Malformed whole-table pin")
    size, digest = record
    require(type(size) is int and size > 0 and size % 2 == 0 and
            isinstance(digest, str) and re.fullmatch(r"[0-9a-f]{64}", digest),
            "Malformed whole-table pin")
    return size, digest


def clean_caption(value, *, empty=False):
    require(isinstance(value, str) and (bool(value) or empty) and
            not any(mark in value for mark in ("\r", "\n", "\0", "\ufeff")),
            "Malformed caption or operand")
    return value


def parse_edit(row, span):
    require(isinstance(row, list) and len(row) == 3 and isinstance(span, list) and len(span) == 5,
            "Malformed caption row or span")
    key, old, new = row
    require(isinstance(key, str) and key and not any(mark in key for mark in "{}\r\n\0"),
            "Malformed caption key")
    captions = (clean_caption(old), clean_caption(new))
    require(old != new and old == old.strip(" \t") and new == new.strip(" \t"),
            "Caption row has unexpected boundary or no change")
    line, start, end, before, after = span
    require(type(line) is int and line > 0 and all(type(n) is int and n >= 0 and n % 2 == 0
                                                  for n in (start, end)),
            "Malformed line or UTF-16LE offset")
    before, after = clean_caption(before, empty=True), clean_caption(after, empty=True)
    require(before != after, "Operand is unchanged")
    offsets = [i for i in range(len(old) + 1) if old[i:i + len(before)] == before and
               old[:i] + after + old[i + len(before):] == new]
    require(len(offsets) == 1, f"Operand does not pinpoint the full caption change: {key}")
    return Edit(key, captions, line, (start, end), (before.encode(ENCODING), after.encode(ENCODING)),
                len(old[:offsets[0]].encode(ENCODING)))


def parse_evidence(body, *, expected_steps, expected_rows):
    data = json.loads(body)
    require(data["schema"] == SCHEMA and data["locale_paths"] == PATHS,
            "Unknown evidence schema or locale routes")
    require(data["step_count"] == len(data["steps"]) == expected_steps and
            data["rows_per_locale"] == expected_rows, "Unexpected replay counts")
    earliest = {locale: fingerprint(data["earliest"][locale]) for locale in LOCALES}
    terminal = {locale: fingerprint(data["terminal"][locale]) for locale in LOCALES}
    require(earliest["generic"] != earliest["english"] and terminal["generic"] != terminal["english"],
            "Expected distinct generic and English lineages")

    plans = {locale: [] for locale in LOCALES}
    prev = earliest.copy()
    step_ids = set()
    row_count = 0
    for step in data["steps"]:
        identifier = step["id"]
        require(isinstance(identifier, str) and bool(identifier) and identifier not in step_ids,
                "Missing or duplicate step identity")
        step_ids.add(identifier)
        rows = step["rows"]
        require(isinstance(rows, list) and bool(rows), f"No caption rows: {identifier}")
        row_count += len(rows)
        for locale in LOCALES:
            spec = step[locale]
            pre, post = fingerprint(spec["pre"]), fingerprint(spec["post"])
            require(pre == prev[locale] and pre != post, f"Broken {locale} pin chain: {identifier}")
            spans = spec["spans"]
            require(len(spans) == len(rows), f"Wrong span count for {locale}: {identifier}")
            edits = tuple(parse_edit(row, span) for row, span in zip(rows, spans))
            require(len({edit.key for edit in edits}) == len(edits), f"Duplicate key: {identifier}")
            displacement = 0
            previous_end = 0
            previous_line = 0
            for edit in edits:
                old_start, new_start = edit.offsets
                old_size, new_size = map(len, edit.operands)
                require(edit.line > previous_line and old_start >= previous_end and
                        old_start + old_size <= pre[0] and new_start + new_size <= post[0] and
                        new_start == old_start + displacement,
                        f"Invalid, unordered or overlapping spans: {locale} {identifier}")
                displacement += new_size - old_size
                previous_end = old_start + old_size
                previous_line = edit.line
            require(pre[0] + displacement == post[0], f"Wrong byte delta: {locale} {identifier}")
            plans[locale].append(Step(identifier, (pre, post), edits))
            prev[locale] = post
        require(prev["generic"] != prev["english"], f"Locale pins collapse: {identifier}")
    require(prev == terminal and row_count == expected_rows, "Terminal pins or row count differ")
    return plans


def verify_anchors(body, edits, side):
    require(len(body) % 2 == 0 and not body.startswith(b"\xfe\xff"), "Invalid UTF-16LE table")
    bom = 2 if body.startswith(b"\xff\xfe") else 0
    text = body[bom:].decode(ENCODING, errors="strict")
    require("\0" not in text, "NUL inside caption table")
    targets = {edit.key: edit for edit in edits}
    found = set()
    byte_pos = bom
    for number, part in enumerate(LINES.finditer(text), 1):
        line = part[0]
        row = ROW.match(line)
        if row and row[1] in targets:
            key, value = row.groups()
            edit = targets[key]
            require(key not in found and number == edit.line, f"Missing or misplaced unique key: {key}")
            leading = len(value) - len(value.lstrip(" \t"))
            require(value.strip(" \t") == edit.captions[side], f"Full caption preimage differs: {key}")
            caption_pos = byte_pos + len(line[:row.start(2) + leading].encode(ENCODING))
            require(caption_pos + edit.relative == edit.offsets[side], f"Operand is outside claimed caption: {key}")
            start = edit.offsets[side]
            operand = edit.operands[side]
            require(body[start:start + len(operand)] == operand, f"Literal operand differs: {key}")
            found.add(key)
        byte_pos += len(line.encode(ENCODING))
    require(found == targets.keys(), "Expected caption key is absent")


def apply_step(body, step, *, inverse):
    prior, following = (1, 0) if inverse else (0, 1)
    require(pin(body) == step.pins[prior], f"Whole-table preimage differs: {step.identifier}")
    verify_anchors(body, step.edits, prior)
    candidate = bytearray(body)
    for edit in reversed(step.edits):
        offset = edit.offsets[prior]
        operand = edit.operands[prior]
        candidate[offset:offset + len(operand)] = edit.operands[following]
    result = bytes(candidate)
    require(pin(result) == step.pins[following], f"Whole-table postimage differs: {step.identifier}")
    verify_anchors(result, step.edits, following)
    return result


def replay_pair(bodies, plans, *, inverse):
    outputs = {}
    for locale in LOCALES:
        current = bodies[locale]
        steps = plans[locale]
        for step in reversed(steps) if inverse else steps:
            try:
                current = apply_step(current, step, inverse=inverse)
            except ValueError as exc:
                raise ValueError(f"{locale} {step.identifier}: {exc}") from exc
        outputs[locale] = current
    return outputs


def read_table(path, expected, label):
    require(path.is_file() and path.stat().st_size == expected[0], f"Unexpected input size or type: {label}")
    body = path.read_bytes()
    require(pin(body) == expected, f"Wrong locale or input SHA-256: {label}")
    return body


def run(inputs, plans, *, inverse, output=None):
    require(not inputs["generic"].samefile(inputs["english"]), "Locales resolve to the same file")
    endpoint = 1 if inverse else 0
    bodies = {locale: read_table(inputs[locale], plans[locale][-1 if inverse else 0].pins[endpoint], locale)
              for locale in LOCALES}
    results = replay_pair(bodies, plans, inverse=inverse)
    restored = replay_pair(results, plans, inverse=not inverse)
    require(restored == bodies, "Round-trip did not restore both inputs")

    if output is not None:
        require(not output.is_symlink(), "Output must be an absent directory")
        output = output.resolve()
        require(not any(output.is_relative_to(path) or path.is_relative_to(output)
                        for path in inputs.values()), "Output overlaps an input")
        output.mkdir()
        created = []
        try:
            for locale in LOCALES:
                destination = output / f"{locale}.txt"
                with destination.open("xb") as stream:
                    created.append(destination)
                    stream.write(results[locale])
        except OSError:
            for destination in created:
                destination.unlink()
            output.rmdir()
            raise

    return {
        "status": "PASS_EXPLICIT_DUAL_LOCALE_REPLAY",
        "source_reference": BASE, "source_reference_tree": BASE_TREE,
        "direction": "inverse" if inverse else "forward",
        "evidence": EVIDENCE_PIN, "round_trip_exact": True,
        "locales": {locale: {"input": pin(bodies[locale]), "output": pin(results[locale]),
                             "steps": len(plans[locale]),
                             "rows": sum(len(step.edits) for step in plans[locale])}
                    for locale in LOCALES},
        "wrote_scratch_outputs": output is not None,
        "default_export_route": False, "native_qualified": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generic", type=Path, required=True)
    parser.add_argument("--english", type=Path, required=True)
    parser.add_argument("--direction", choices=("forward", "inverse"), required=True)
    parser.add_argument("--output-new", type=Path, help="Absent scratch directory for separate locale files")
    args = parser.parse_args()
    try:
        evidence = EVIDENCE.read_bytes()
        require(pin(evidence) == EVIDENCE_PIN, "Bundled sparse evidence differs")
        plans = parse_evidence(evidence, expected_steps=42, expected_rows=66)
        inputs = {locale: getattr(args, locale).resolve(strict=True) for locale in LOCALES}
        result = run(inputs, plans, inverse=args.direction == "inverse", output=args.output_new)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"HOLD: {exc}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

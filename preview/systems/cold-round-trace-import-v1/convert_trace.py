"""Convert sealed marker exports and independent control observations for the Cycle 5 oracle."""

import argparse
import hashlib
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import re


ORACLE_PATH = Path(__file__).resolve().parent.parent / "cold-round-trace-oracle-v1/test_trace_oracle.py"
_spec = spec_from_file_location("cycle5_trace_oracle", ORACLE_PATH)
_oracle = module_from_spec(_spec)
_spec.loader.exec_module(_oracle)

RECEIPT_SCHEMA = "dlva-cold-round-control-receipt/1"
ORACLE_SCHEMA = "dlva-cold-round-trace-oracle/1"
MAX_INPUT_BYTES = 16384
SHA256 = re.compile(r"[0-9a-f]{64}")
TOKEN = re.compile(r"[A-Za-z0-9_.-]{1,128}")
MARKER = re.compile(rf"{_oracle.PREFIX} (P[12]) ([A-Z_]+)((?: [A-Za-z0-9_.-]+)*)")
CONTROL_ANCHORS = (
    {"OPEN_CONTROL": "OPEN_RAW", "LOCAL_CONTROL": "RAW_TURN"},
    {"RESTORE_CONTROL": "RESTORE_EVENT", "LOCAL_CONTROL": "RAW_TURN"},
)
CONTROLS = set().union(*CONTROL_ANCHORS)


class TraceError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise TraceError(message)


def has_keys(value, *keys):
    return isinstance(value, dict) and value.keys() == set(keys)


def is_sha256(value):
    return isinstance(value, str) and SHA256.fullmatch(value) is not None


def is_token(value):
    return isinstance(value, str) and TOKEN.fullmatch(value) is not None


def unique_object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON key in control receipt")
    return obj


def read_receipt(body, native_receipt_sha256):
    if native_receipt_sha256 is not None:
        require(is_sha256(native_receipt_sha256), "expected a lowercase SHA-256 receipt pin")
        require(hashlib.sha256(body).hexdigest() == native_receipt_sha256,
                "native receipt bytes do not match the independently supplied pin")
    try:
        receipt = json.loads(body.decode("utf-8"), object_pairs_hook=unique_object)
    except TraceError:
        raise
    except (ValueError, RecursionError) as exc:
        raise TraceError("invalid UTF-8 JSON control receipt") from exc
    require(has_keys(receipt, "schema", "capture_kind", "epoch", "cold_exit",
                     "checkpoint", "captures"), "unexpected control receipt fields")
    require(receipt["schema"] == RECEIPT_SCHEMA, "unexpected control receipt schema")
    kind = "native" if native_receipt_sha256 is not None else "synthetic"
    require(receipt["capture_kind"] == kind, f"expected a {kind} control receipt")
    epoch = receipt["epoch"]
    if kind == "native":
        require(is_sha256(epoch), "native epoch must be an independently captured SHA-256 identity")
    else:
        require(epoch == _oracle.EPOCH, "synthetic receipt must use the oracle's fixture epoch")
    save = receipt["checkpoint"]
    require(has_keys(save, "name", "sha256") and is_token(save["name"])
            and save["name"] not in {".", ".."} and is_sha256(save["sha256"]),
            "invalid checkpoint pin")
    require(type(receipt["cold_exit"]) is int and receipt["cold_exit"] > 0,
            "invalid cold process exit")
    require(has_keys(receipt["captures"], "P1", "P2"), "expected both process captures")
    return receipt


def import_process(label, body, capture, anchors, receipt):
    require(has_keys(capture, "sha256", "process", "observations"),
            f"{label}: unexpected capture fields")
    require(capture["sha256"] == hashlib.sha256(body).hexdigest(),
            f"{label}: log bytes do not match the receipt")
    process = capture["process"]
    require(has_keys(process, "pid", "started", "build", "stage"), f"{label}: invalid process fields")
    require(all(type(process[key]) is int and process[key] > 0 for key in ("pid", "started")),
            f"{label}: invalid PID or process start")
    identity_check = is_sha256 if receipt["capture_kind"] == "native" else is_token
    require(all(identity_check(process[key]) for key in ("build", "stage")),
            f"{label}: invalid build or stage identity")

    try:
        lines = body.decode("ascii").replace("\r\n", "\n").split("\n")
    except UnicodeError as exc:
        raise TraceError(f"{label}: expected an ASCII marker export") from exc
    if lines[-1] == "":
        lines.pop()
    require(1 <= len(lines) <= 64, f"{label}: empty or oversized marker export")
    events = []
    for position, line in enumerate(lines, 1):
        match = MARKER.fullmatch(line)
        require(match is not None and match[1] == label,
                f"{label}:{position}: malformed or foreign marker")
        event = match[2]
        require(event not in CONTROLS,
                f"{label}:{position}: player control must come from the separate receipt")
        if event == "RESTORE_EPOCH":
            require(match[3] == " " + receipt["epoch"],
                    f"{label}:{position}: restored epoch does not match the receipt")
            lines[position - 1] = f"{_oracle.PREFIX} {label} RESTORE_EPOCH {_oracle.EPOCH}"
        events.append(event)

    observations = capture["observations"]
    require(has_keys(observations, *anchors), f"{label}: missing or unexpected control observations")
    inserts = {}
    for event, anchor in anchors.items():
        position = observations[event]
        require(type(position) is int and 1 <= position <= len(events)
                and position not in inserts and events[position - 1] == anchor,
                f"{label}: {event} is not anchored to {anchor}")
        inserts[position] = f"{_oracle.PREFIX} {label} {event}"
    trace = []
    for position, line in enumerate(lines, 1):
        trace.append(line)
        if position in inserts:
            trace.append(inserts[position])
    return process, trace


def convert(cold_log, reload_log, receipt_bytes, *, native_receipt_sha256=None):
    require(all(len(body) <= MAX_INPUT_BYTES for body in (cold_log, reload_log, receipt_bytes)),
            "input exceeds the 16 KiB limit")
    receipt = read_receipt(receipt_bytes, native_receipt_sha256)
    fixture = {
        "schema": ORACLE_SCHEMA,
        "native": "NOT_RUN",
        "processes": [],
        "cold_exit": receipt["cold_exit"],
        "checkpoint": receipt["checkpoint"],
        "trace": [],
        "controls": [],
    }
    for label, body, anchors in zip(("P1", "P2"), (cold_log, reload_log), CONTROL_ANCHORS):
        process, trace = import_process(label, body, receipt["captures"][label], anchors, receipt)
        fixture["processes"].append(process)
        fixture["trace"].extend(trace)
    result = _oracle.oracle(fixture, fixture["trace"])
    require(result == _oracle.MATCH, f"oracle refused trace: {result}")
    return fixture


def read_input(path):
    with path.open("rb") as stream:
        return stream.read(MAX_INPUT_BYTES + 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cold_log", type=Path)
    parser.add_argument("reload_log", type=Path)
    parser.add_argument("control_receipt", type=Path)
    parser.add_argument("--native-receipt-sha256", help="receipt SHA-256 from the trusted native capture handoff")
    args = parser.parse_args()
    try:
        fixture = convert(read_input(args.cold_log), read_input(args.reload_log),
                          read_input(args.control_receipt),
                          native_receipt_sha256=args.native_receipt_sha256)
    except (OSError, TraceError) as exc:
        parser.exit(2, f"{parser.prog}: {exc}\n")
    print(json.dumps(fixture, indent=2))


if __name__ == "__main__":
    main()

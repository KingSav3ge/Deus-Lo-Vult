"""Validate detached pip metadata. Reads only the two supplied JSON documents."""
import argparse
import hashlib
import json
from pathlib import Path
import re

BASE = {
    "commit": "4522aa5dcb246e6738b55109c4238a490b39de03",
    "tree": "aadef2775273d36ee90d0e54d8688d2301b09685",
}
REFERENCE_SHA = "70c40e129a3fdc5c5296cbd5c736569a402e0cf9167888746dd59961baa79433"
KEYS = ("catholic", "orthodox", "islam", "pagan", "heretic")
LIMIT = 65536


class Refusal(ValueError):
    pass


def need(ok, reason):
    if not ok:
        raise Refusal(reason)


def fields(value, names, label):
    need(type(value) is dict and set(value) == set(names.split()), f"unexpected {label} fields")


def is_sha(value):
    return type(value) is str and re.fullmatch(r"[a-f0-9]{64}", value) is not None


def pin(value, label):
    fields(value, "bytes sha256", label)
    need(type(value["bytes"]) is int and value["bytes"] > 0 and is_sha(value["sha256"]),
         f"invalid {label} size or SHA-256")


def decode(raw, sha, label):
    need(len(raw) <= LIMIT and is_sha(sha) and hashlib.sha256(raw).hexdigest() == sha,
         f"{label} hash or size mismatch")

    def unique(items):
        result = {}
        for key, value in items:
            need(key not in result, f"duplicate JSON key in {label}")
            result[key] = value
        return result

    def bad_constant(_):
        raise Refusal(f"non-finite JSON in {label}")

    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=bad_constant)


def loose_readback(value, historical_pin):
    fields(value, "state body", "loose readback")
    need(value["state"] in ("present", "absent", "unobserved"), "unsupported loose state")
    if value["state"] == "present":
        pin(value["body"], "loose body")
    else:
        need(value["body"] is None, "absent or unobserved loose file carries a body")
    return {
        **value,
        "matches_historical_body_pin": value["body"] == historical_pin
        if value["state"] == "present" else None,
    }


def receive(reference_bytes, receipt_bytes, receipt_sha):
    reference = decode(reference_bytes, REFERENCE_SHA, "reference")
    receipt = decode(receipt_bytes, receipt_sha, "receipt")
    fields(receipt, "schema review_base kind context rows", "receipt")
    need(receipt["schema"] == "dlva.assets.inherited-pip-provider-receipt/1", "wrong receipt schema")
    need(receipt["review_base"] == BASE, "wrong authoring review base")
    need(receipt["kind"] in ("supplied_metadata", "synthetic"), "invalid evidence kind")
    context = receipt["context"]
    fields(context, "receiver_sha256 config_sha256", "receiver context")
    need(all(is_sha(value) for value in context.values()), "invalid receiver or config identity")
    fields(receipt["rows"], " ".join(KEYS), "religion rows")
    results = {}
    containers = {}
    for key, literal, provider_path, size, hash_value in reference["pips"]:
        need(key in KEYS and provider_path == "data/" + literal, "invalid pinned reference row")
        historical_pin = {"bytes": size, "sha256": hash_value}
        row = receipt["rows"][key]
        fields(row, "lookup_path game_loose mod_loose packed_candidates", "religion row")
        need(row["lookup_path"] == provider_path, f"wrong exact lookup path for {key}")
        loose = {
            layer: loose_readback(row[layer + "_loose"], historical_pin)
            for layer in ("game", "mod")
        }
        choices = row["packed_candidates"]
        need(type(choices) is list and len(choices) <= 16, f"invalid packed candidate list for {key}")
        matches = []
        member_keys = set()
        for choice in choices:
            fields(choice, "layer pack_path pack_pin index_record_pin member_path member_pin", "packed candidate")
            layer = choice["layer"]
            pack_path = choice["pack_path"]
            need(layer in ("game", "mod"), "wrong packed provider layer")
            need(type(pack_path) is str and re.fullmatch(r"(?:[a-zA-Z0-9_-]+/)+[a-zA-Z0-9_-]+\.pack", pack_path),
                 "expected root-relative pack path")
            need(choice["member_path"] == provider_path, "wrong exact pack member path")
            for name in ("pack_pin", "index_record_pin", "member_pin"):
                pin(choice[name], name)
            container = (layer, pack_path.casefold())
            signature = (pack_path, choice["pack_pin"])
            need(containers.setdefault(container, signature) == signature,
                 "conflicting pack paths or pins in one receiver")
            need(container not in member_keys, "duplicate pack member candidate")
            member_keys.add(container)
            equal = choice["member_pin"] == historical_pin
            matches.append({**choice, "matches_historical_body_pin": equal})
        if not matches:
            comparison = "NO_PACK_MEMBER_EVIDENCE"
        elif len(matches) > 1:
            comparison = "MULTIPLE_PACK_MEMBER_CANDIDATES"
        elif matches[0]["matches_historical_body_pin"]:
            comparison = "PACK_MEMBER_METADATA_MATCHES_HISTORICAL_PIN"
        else:
            comparison = "PACK_MEMBER_METADATA_DIFFERS_FROM_HISTORICAL_PIN"
        results[key] = {
            "lookup_path": provider_path,
            "historical_body_pin": historical_pin,
            "loose_readback": loose,
            "packed_comparison": comparison,
            "packed_candidates": matches,
            "effective_provider": "UNPROVEN",
        }
    return {
        "review_base": BASE,
        "receipt_sha256": receipt_sha,
        "kind": receipt["kind"],
        "context": context,
        "status": "SYNTHETIC_ONLY" if receipt["kind"] == "synthetic" else "SUPPLIED_METADATA_JOIN_ONLY",
        "rows": results,
        "preview": "HELD",
        "native_lookup": "UNPROVEN",
        "rendering": "UNOBSERVED",
    }


def read_small(path):
    with path.open("rb") as file:
        return file.read(LIMIT + 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--receipt-sha256", required=True)
    args = parser.parse_args()
    try:
        result = receive(read_small(args.reference), read_small(args.receipt), args.receipt_sha256)
    except (ValueError, OSError, RecursionError) as exc:
        print(json.dumps({"status": "REFUSED", "reason": str(exc)}))
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

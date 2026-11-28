"""Replay the exact authoring-only picker v2 and Jerusalem wording spans."""

import codecs
import hashlib
import json
from pathlib import Path

PATHS = (
    Path("data/text/campaign_descriptions.txt"),
    Path("data/text/english/campaign_descriptions.txt"),
)
SPANS_SHA = "fd008c7ec51c7e986284032bdf8d1f661e33bf93298142af47962f9098b5c5c8"


def pin(body):
    return {"bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}


def stages():
    raw = Path(__file__).with_name("PICKER-SPANS.json").read_bytes()
    if pin(raw)["sha256"] != SPANS_SHA:
        raise ValueError("Picker span receipt differs from its reviewed pin")
    return json.loads(raw)


def apply_stage(body, stage, *, inverse=False):
    source, result = ("after", "before") if inverse else ("before", "after")
    if not body.startswith(codecs.BOM_UTF16_LE) or pin(body) != stage[source]:
        raise ValueError("Picker input does not match the exact authoring pin for this stage")
    position = 0
    output = bytearray()
    for span in stage["changes"]:
        start = span[source + "_byte"]
        old = span[source].encode("utf-16-le")
        new = span[result].encode("utf-16-le")
        end = start + len(old)
        if start < max(position, 2) or start % 2 or body[start:end] != old:
            raise ValueError(f"{span['key']}: reviewed picker span differs or overlaps")
        output.extend(body[position:start])
        if len(output) != span[result + "_byte"]:
            raise ValueError(f"{span['key']}: reviewed output offset differs")
        output.extend(new)
        position = end
    output.extend(body[position:])
    result_bytes = bytes(output)
    if pin(result_bytes) != stage[result]:
        raise ValueError("Picker result does not match its reviewed authoring pin")
    return result_bytes


def transform(body, *, jerusalem=False, inverse=False):
    receipts = stages()
    chain = ["picker_v2", "jerusalem"] if jerusalem else ["picker_v2"]
    for name in reversed(chain) if inverse else chain:
        body = apply_stage(body, receipts[name], inverse=inverse)
    return body

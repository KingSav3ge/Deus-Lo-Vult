"""Opt-in, exact/read-only preview for the two Le Puy display names."""

import argparse
import hashlib
import json
from pathlib import Path


NAME = "imperial_campaign_regions_and_settlement_names.txt"
INPUTS = {
    "generic": (488464, "55561a22255eceec24f7ed54a54d3987dd74f592f59581400ff10aa02142a098",
                "424f1b2582a5c991007dcdbf25a910f784148ab411821696e0d45922918200e4"),
    "english": (488334, "50d4475d8f3db13b5b5738193b6f48d411c3f273338bea90b925d5e61e8deb64",
                "50109f785896f68fc904b5c94559b6c193542d43b8950e448daa6fd77b2e7ce0"),
}
EDITS = (
    (412708, "Le_Puy_Province", "Region of Le Puy", "Le_Puy_Province"),
    (412756, "Le_Puy", "Le Puy", "Le_Puy"),
)


def patch(body, inverse=False):
    """Exact sparse transformation: only the two values, never their keys."""
    if body[:2] != b"\xff\xfe":
        raise ValueError("caption table lacks its UTF-16LE BOM")
    current = body
    for index, before, after, key in (EDITS if inverse else reversed(EDITS)):
        old, new = ((after, before) if inverse else (before, after))
        left = ("{" + key + "}").encode("utf-16le")
        old, new = old.encode("utf-16le"), new.encode("utf-16le")
        if current[index-len(left):index] != left or current[index:index+len(old)] != old:
            raise ValueError(f"unexpected keyed value for {key}")
        current = current[:index] + new + current[index+len(old):]
    return current


def verify(body, key, inverse=False):
    size, before, after = INPUTS[key]
    if inverse:
        size, before, after = size + 2, after, before
    def sha(content):
        return hashlib.sha256(content).hexdigest()
    if len(body) != size or sha(body) != before:
        raise ValueError(f"unexpected {key} receiver preimage")
    out = patch(body, inverse)
    if sha(out) != after or patch(out, not inverse) != body:
        raise ValueError(f"unexpected {key} postimage or inverse")
    return {"input": before, "output": after, "size_before": size, "size_after": len(out)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("text_folder", type=Path)
    p.add_argument("--inverse", action="store_true")
    a = p.parse_args()
    result = {}
    for key in INPUTS:
        f = ((a.text_folder if key == "generic" else a.text_folder / "english") / NAME).absolute()
        if f.resolve(strict=True) != f or not f.is_file():
            raise ValueError("caption provider must be an ordinary file")
        result[key] = verify(f.read_bytes(), key, a.inverse)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()


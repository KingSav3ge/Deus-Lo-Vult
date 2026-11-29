"""Replay only the exact Chester starting-garrison change on a scratch scene."""
import argparse
import hashlib
import json
from pathlib import Path

P = json.loads(Path(__file__).with_name("PATCH.json").read_text(encoding="utf-8"))

def fingerprint(raw):
    return [len(raw), hashlib.sha256(raw).hexdigest()]

def replay(raw, inverse=False):
    source, target = P["before"], P["after"]
    old, new = P["old"].encode("ascii"), P["new"].encode("ascii")
    if inverse:
        source, target, old, new = target, source, new, old
    at = P["offset"]
    if fingerprint(raw) != source or raw[at:at + len(old)] != old:
        raise ValueError("Exact Chester scene or unit token differs")
    if raw.count(b"\n", 0, at) + 1 != P["line"]:
        raise ValueError("Exact line differs")
    out = raw[:at] + new + raw[at + len(old):]
    if fingerprint(out) != target or out[:at] + old + out[at + len(new):] != raw:
        raise ValueError("Output or exact inverse differs")
    return out

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene", type=Path)
    parser.add_argument("--inverse", action="store_true")
    parser.add_argument("--output-new", type=Path)
    args = parser.parse_args()
    src = args.scene.absolute()
    if src.resolve(strict=True) != src or not src.is_file():
        parser.error("Expected exact source file")
    raw = src.read_bytes()
    result = replay(raw, args.inverse)
    if args.output_new:
        dest = args.output_new.absolute()
        if dest.resolve() != dest or "steamapps" in {part.casefold() for part in dest.parts}:
            parser.error("Expected fresh scratch destination outside Steam")
        with dest.open("xb") as output:
            output.write(result)
        if dest.read_bytes() != result:
            raise OSError("Output readback differs")
    if src.read_bytes() != raw:
        raise OSError("Source changed during replay")
    print(json.dumps({"input": fingerprint(raw), "output": fingerprint(result), "exact_inverse": True}))

if __name__ == "__main__":
    main()

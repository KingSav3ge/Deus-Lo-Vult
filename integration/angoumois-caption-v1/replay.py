"""Build an exact reversible Angoumois caption overlay outside the source checkout.

With no --output-new this performs a read-only source replay. The optional
output is a patch overlay, never an installer; the original source is unchanged.
"""
import argparse
import json
from pathlib import Path
import runpy

here = Path(__file__).resolve().parent
spec = runpy.run_path(str(here / "preview_source.py"))


def build(root, helper):
    outputs = {}
    review = spec["preview"](root, helper, outputs=outputs)
    return review, outputs


def stage(root, requested, review, outputs):
    parent = requested.parent
    if not parent.is_absolute() or parent.resolve(strict=True) != parent:
        raise ValueError("Output needs an ordinary absolute parent directory")
    if requested == root or requested.is_relative_to(root) or root.is_relative_to(requested):
        raise ValueError("Output must be separate from the source checkout")
    requested.mkdir(exist_ok=False)
    for path, body in outputs.items():
        outfile = requested / path
        outfile.parent.mkdir(parents=True, exist_ok=True)
        with outfile.open("xb") as f:
            f.write(body)
        if outfile.read_bytes() != body:
            raise OSError(f"Output readback failed: {path}")
    with (requested / "REPLAY-READY.json").open("x", encoding="utf-8", newline="\n") as f:
        json.dump(review, f, indent=2, sort_keys=True)
        f.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--helper", type=Path)
    parser.add_argument("--output-new", type=Path)
    args = parser.parse_args()
    try:
        root = args.root.resolve(strict=True)
        helper = args.helper or root / "integration/devon-caption-v1"
        helper = helper.resolve(strict=True)
        review, outputs = build(root, helper)
        if args.output_new is not None:
            stage(root, args.output_new.absolute(), review, outputs)
    except (OSError, ValueError) as error:
        parser.exit(1, f"REFUSED: {error}\n")
    print(json.dumps(review, sort_keys=True))


if __name__ == "__main__":
    main()

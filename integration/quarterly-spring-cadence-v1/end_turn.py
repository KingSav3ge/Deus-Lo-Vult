"""Stage the two exact DLVA End Turn localization deltas in a fresh scratch root."""

import argparse
import codecs
import hashlib
import json
from pathlib import Path
import re
import tempfile

# Approved for this sparse component only. The English input is the historical
# overlay provider, while the two destinations are relative to one DLVA mod.
PROVIDERS = {
    Path("data/text/strat.txt"): Path("data/text/strat.txt"),
    Path("runtime-overlay/files/data/text/english/strat.txt"): Path("data/text/english/strat.txt"),
}
BEFORE = (191458, "f078370f398688b6245bafb36b8395d949b8f41226eca3a4dc63a3199e55a5ae")
AFTER = (191432, "9792b9704bb3ed33c947a1faef38425311a67f17c22f0098da6ebcb5f235fd51")
MARKER = re.compile(r"(?im)^[ \t]*(\{SMT_END_TURN\})([^\r\n]*)")
OLD = "Pass Time: Six Months"
NEW = "End Turn"


def pin(body):
    return len(body), hashlib.sha256(body).hexdigest()


def replace_value(body, old, new):
    if not body.startswith(codecs.BOM_UTF16_LE):
        raise ValueError("Expected UTF-16LE localization with a BOM")
    text = body[len(codecs.BOM_UTF16_LE):].decode("utf-16-le")
    matches = list(MARKER.finditer(text))
    if len(matches) != 1:
        raise ValueError("Expected exactly one End Turn marker")
    match = matches[0]
    if match.group(1) != "{SMT_END_TURN}" or match.start(1) != match.start():
        raise ValueError("End Turn marker spelling or placement differs")
    if match.group(2) != old:
        raise ValueError("End Turn value differs from the exact preimage")

    start = len(codecs.BOM_UTF16_LE) + len(text[:match.start(2)].encode("utf-16-le"))
    end = start + len(old.encode("utf-16-le"))
    return body[:start] + new.encode("utf-16-le") + body[end:]


def transform(body, *, inverse=False):
    before, after = (AFTER, BEFORE) if inverse else (BEFORE, AFTER)
    old, new = (NEW, OLD) if inverse else (OLD, NEW)
    if pin(body) != before:
        raise ValueError("Input does not match the exact mirror pin for this direction")
    result = replace_value(body, old, new)
    if pin(result) != after:
        raise ValueError("Result does not match the exact projected mirror pin")
    if replace_value(result, new, old) != body:
        raise ValueError("Byte-exact mirror inverse failed")
    return result


def write_pair(output, bodies):
    with tempfile.TemporaryDirectory(prefix=".end-turn-", dir=output.parent) as scratch:
        staging = Path(scratch)
        for relative, raw in bodies.items():
            path = staging / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            if path.read_bytes() != raw:
                raise ValueError(f"Scratch mirror readback differs: {relative.as_posix()}")
        output.mkdir()
        try:
            # Only the owned staging directory moves, after both files pass.
            (staging / "data").rename(output / "data")
        except OSError:
            output.rmdir()
            raise


def run(root, output=None, *, inverse=False):
    root = root.absolute()
    if root.resolve(strict=True) != root or not root.is_dir():
        raise ValueError("Provider root must be an unaliased directory")
    bodies, routes, inputs = {}, [], []
    for provider, target in PROVIDERS.items():
        input_relative = target if inverse else provider
        source = root / input_relative
        if source.resolve(strict=True) != source or not source.is_file():
            raise ValueError(f"Expected an unaliased regular provider: {input_relative.as_posix()}")
        if any(source.samefile(previous) for previous in inputs):
            raise ValueError("Generic and English providers must be distinct files")
        inputs.append(source)
        try:
            body = source.read_bytes()
            result = transform(body, inverse=inverse)
        except ValueError as error:
            raise ValueError(f"{input_relative.as_posix()}: {error}") from error
        bodies[target] = result
        routes.append({"provider": input_relative.as_posix(), "mod_target": target.as_posix()})

    if len(set(bodies.values())) != 1:
        raise ValueError("Projected generic and English mirrors differ")
    if output is not None:
        output = output.absolute()
        if (output.resolve() != output or output.exists()
                or output.is_relative_to(root) or root.is_relative_to(output)):
            raise ValueError("Output must be a fresh unaliased directory outside the provider tree")
        write_pair(output, bodies)

    before, after = (AFTER, BEFORE) if inverse else (BEFORE, AFTER)
    return {
        "status": "PASS_OFFLINE_MIRROR_REPLAY",
        "direction": "inverse" if inverse else "forward",
        "routes": routes,
        "input_per_mirror": dict(zip(("bytes", "sha256"), before)),
        "result_per_mirror": dict(zip(("bytes", "sha256"), after)),
        "round_trip_exact": True,
        "wrote_scratch_pair": output is not None,
        "native_tested": False,
    }


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--provider-root", type=Path, required=True)
    cli.add_argument("--inverse", action="store_true")
    cli.add_argument("--output-new", type=Path, help="Fresh external scratch directory for the mod-relative pair")
    args = cli.parse_args(argv)
    try:
        result = run(args.provider_root, args.output_new, inverse=args.inverse)
    except (OSError, ValueError) as error:
        cli.exit(2, f"REFUSED: {error}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

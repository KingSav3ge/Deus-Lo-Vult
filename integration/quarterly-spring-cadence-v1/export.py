"""Run the canonical source exporter with optional quarterly runtime deltas."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import end_turn
import picker
import replay


MANIFEST = "reports/source36-sync/AUTHORING-INPUTS.json"
PROFILE = Path("authoring/current-source36")
SCENE_TARGET = replay.SCENE.relative_to(PROFILE)
OVERLAY = "runtime-overlay/OVERLAY.json"
RECEIPT = "QUARTERLY-OPT-IN.json"
EXPORTER = "tools/export_current_authoring_source.py"
OPTIONS = ("cadence", "end_turn", "picker_v2", "jerusalem")


def canonical_file(root, relative):
    path = root / relative
    if path.resolve(strict=True) != path or not path.is_file():
        raise ValueError(f"Expected an unaliased regular file: {Path(relative).as_posix()}")
    return path


def plan(root, flags):
    if "jerusalem" in flags and "picker_v2" not in flags:
        raise ValueError("--jerusalem requires --picker-v2")
    selected = json.loads(canonical_file(root, MANIFEST).read_bytes())["files"]
    bodies, restored = {}, {}
    details = {}
    seen = set()

    def add(provider, target, transform, *, selected_provider):
        path = canonical_file(root, provider)
        info = path.stat()
        identity = info.st_dev, info.st_ino
        if identity in seen:
            raise ValueError(f"Aliased provider: {provider.as_posix()}")
        seen.add(identity)
        raw = path.read_bytes()
        if selected_provider:
            expected = {**picker.pin(raw), "repository_path": provider.as_posix()}
            if selected.get(target.as_posix()) != expected:
                raise ValueError(f"Selected provider differs: {target.as_posix()}")
        elif target.as_posix() in selected:
            raise ValueError(f"Historic provider unexpectedly selected: {target.as_posix()}")
        result = transform(raw, inverse=False)
        if transform(result, inverse=True) != raw:
            raise ValueError(f"Exact inverse differs: {target.as_posix()}")
        if target in bodies:
            raise ValueError(f"Conflicting quarterly target: {target.as_posix()}")
        bodies[target] = result
        restored[target] = raw
        details[target.as_posix()] = {
            "provider": provider.as_posix(),
            "before": picker.pin(raw),
            "after": picker.pin(result),
        }

    if "cadence" in flags:
        add(replay.SCENE, SCENE_TARGET, replay.replay, selected_provider=True)
    if "end_turn" in flags:
        overlay = json.loads(canonical_file(root, OVERLAY).read_bytes())["files"]
        size, sha = end_turn.BEFORE
        if overlay.get("data/text/english/strat.txt") != {"bytes": size, "sha256": sha}:
            raise ValueError("English End Turn overlay provenance differs")
        for provider, target in end_turn.PROVIDERS.items():
            add(provider, target, end_turn.transform, selected_provider=False)
    if "picker_v2" in flags:
        def wording(body, *, inverse):
            return picker.transform(body, jerusalem="jerusalem" in flags, inverse=inverse)
        for target in picker.PATHS:
            add(PROFILE / target, target, wording, selected_provider=True)

    return bodies, restored, {
        "schema": "dlva-quarterly-opt-in/1",
        "options": [flag for flag in OPTIONS if flag in flags],
        "mod_relative_files": details,
        "native_tested_by_exporter": False,
    }


def disjoint_output(root, output, staged):
    output = output.absolute()
    inputs = (root,) if staged is None else (root, staged)
    if (output.resolve() != output or output.exists()
            or any(output.is_relative_to(item) or item.is_relative_to(output) for item in inputs)):
        raise ValueError("Output must be a fresh unaliased directory outside every input")
    return output


def canonical_export(root, output):
    exporter = canonical_file(root, EXPORTER)
    subprocess.run(
        [sys.executable, "-B", str(exporter), "--root", str(root), "--output-new", str(output)],
        check=True,
    )


def write_verified(root, relative, body):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as destination:
        destination.write(body)
    if path.read_bytes() != body:
        raise ValueError(f"Output readback differs: {relative.as_posix()}")


def stage(root, output, flags, *, reverse_export=None):
    root = root.absolute()
    if root.resolve(strict=True) != root or not root.is_dir():
        raise ValueError("Repository root must be an unaliased directory")
    if reverse_export is not None:
        reverse_export = reverse_export.absolute()
        if reverse_export.resolve(strict=True) != reverse_export or not reverse_export.is_dir():
            raise ValueError("Reverse input must be an unaliased export directory")
        if not flags:
            raise ValueError("Specify the exact original opt-in flags for the inverse")
    output = disjoint_output(root, output, reverse_export)

    if not flags:
        canonical_export(root, output)
        return

    bodies, restored, receipt = plan(root, flags)
    if reverse_export is not None:
        if json.loads(canonical_file(reverse_export, RECEIPT).read_bytes()) != receipt:
            raise ValueError("Export receipt differs from the exact component selection and pins")
        for relative, expected in bodies.items():
            raw = canonical_file(reverse_export, Path("runtime-delta") / relative).read_bytes()
            if raw != expected:
                raise ValueError(f"Staged delta differs from its exact postimage: {relative.as_posix()}")

    # Stage all content before making the final root visible. On an emission
    # failure the temporary directory is cleaned and the fresh destination stays absent.
    with tempfile.TemporaryDirectory(prefix=".quarterly-", dir=output.parent) as temp:
        pending = Path(temp) / "output"
        if reverse_export is None:
            canonical_export(root, pending)
            for relative, raw in bodies.items():
                write_verified(pending, Path("runtime-delta") / relative, raw)
            write_verified(pending, RECEIPT, (json.dumps(receipt, indent=2) + "\n").encode())
        else:
            pending.mkdir()
            for relative, raw in restored.items():
                write_verified(pending, relative, raw)

        # Exclusive reservation prevents overwriting an existing destination.
        output.mkdir()
        try:
            pending.rename(output)
        except FileExistsError:
            # Windows cannot rename a directory onto an existing empty directory.
            # The exclusively reserved destination accepts only owned staged entries.
            for child in pending.iterdir():
                child.rename(output / child.name)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output-new", type=Path, required=True)
    parser.add_argument("--reverse-export", type=Path)
    for flag in OPTIONS:
        parser.add_argument("--" + flag.replace("_", "-"), action="store_true")
    args = parser.parse_args(argv)
    flags = {flag for flag in OPTIONS if getattr(args, flag)}
    try:
        stage(args.root, args.output_new, flags, reverse_export=args.reverse_export)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        parser.exit(2, f"REFUSED: {error}\n")


if __name__ == "__main__":
    main()

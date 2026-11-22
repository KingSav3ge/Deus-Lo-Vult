"""Opt-in York and sovereign replay against the exact private authoring input."""

import argparse
import hashlib
import json
from pathlib import Path
import sys
from types import ModuleType


PINS = Path(__file__).with_name("PINS.json")
SOVEREIGN = "authoring/current-source36/opening-sovereign.json"
ROUTES = "reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json"
EXPORTER = "tools/export_current_authoring_source.py"
LOADER_ORDER = ("tools/current_authoring.py", "tools/opening_sovereign.py", EXPORTER)
ROGER = b"character\tRoger, general, male, age 30, x 2302, y 1168\narmy\n"
PEASANTS = b"unit\t\tPeasants\t\texp 0 armour 0 weapon_lvl 0\n"
MILITIA = b"unit\t\tTown Militia\t\texp 0 armour 0 weapon_lvl 0\n"
OFFSET = 40874


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pin(body):
    return [len(body), hashlib.sha256(body).hexdigest()]


def read_pinned(root, relative, expected):
    path = root / relative
    require(path.resolve(strict=True) == path and path.is_relative_to(root) and path.is_file(),
            f"Expected a plain input file inside the source root: {relative}")
    body = path.read_bytes()
    require(pin(body) == expected, f"Exact input pin differs: {relative}")
    return body


def load_exporter(bodies):
    """Load only the fingerprint-checked standard-library modules, with no bytecode writes."""
    saved = {}
    try:
        for name in LOADER_ORDER:
            key = Path(name).stem
            saved[key] = sys.modules.get(key)
            module = ModuleType(key)
            module.__file__ = name
            sys.modules[key] = module
            exec(compile(bodies[name], name, "exec"), module.__dict__)
        return module
    finally:
        for key, prior in saved.items():
            if prior is None:
                sys.modules.pop(key, None)
            else:
                sys.modules[key] = prior


def york_scene(scene, before_pin, after_pin):
    require(pin(scene) == before_pin, "Exact canonical Imperial scene input differs")
    prefix = ROGER + PEASANTS
    anchor = prefix + PEASANTS + b"\n"
    require(scene.count(ROGER) == 1 and scene.count(anchor) == 1
            and scene.index(anchor) + len(prefix) == OFFSET,
            "Yorkshire Roger second-company anchor differs")
    end = OFFSET + len(PEASANTS)
    result = scene[:OFFSET] + MILITIA + scene[end:]
    require(pin(result) == after_pin, "Exact York postimage differs")
    require(result[:OFFSET] + PEASANTS + result[OFFSET + len(MILITIA):] == scene,
            "York inverse is not byte-exact")
    return result


def compose(bodies, contract):
    scene_path = contract["scene"]
    canonical = bodies[scene_path]
    york = york_scene(canonical, contract["input_pins"][scene_path],
                      contract["outputs"]["york-only.scene"])
    exporter = load_exporter(bodies)
    composition_pin = exporter.current_authoring.pin(york)
    _, combined, route = exporter.render_opening_delta(
        bodies, campaigns_scene=york, campaigns_pin=composition_pin,
        opening_reference=contract["opening_reference"],
    )
    outputs = {"york-only.scene": york, "york-and-sovereign.scene": combined}
    output_pins = {name: pin(body) for name, body in outputs.items()}
    require(output_pins == contract["outputs"], "Opt-in output pin differs")
    receipt = {
        "schema": "dlva-york-campaigns-export-option/1",
        "status": "PASS_OPTIONAL_SOURCE_REPLAY",
        "staging_commit": contract["stage_commit"],
        "staging_tree": contract["stage_tree"],
        "exact_inputs": contract["input_pins"],
        "output_pins": output_pins,
        "exporter_route": route,
        "native_qualified": False,
    }
    return outputs, receipt


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_root", type=Path)
    parser.add_argument("--output-new", type=Path, help="Fresh scratch directory, separate from source")
    args = parser.parse_args(argv)
    try:
        root = args.source_root.resolve(strict=True)
        contract = json.loads(PINS.read_bytes())
        bodies = {name: read_pinned(root, name, expected) for name, expected in contract["input_pins"].items()}
        outputs, receipt = compose(bodies, contract)
        formatted = json.dumps(receipt, sort_keys=True, indent=2) + "\n"
        if args.output_new is not None:
            out = args.output_new.resolve()
            require(not out.is_relative_to(root) and not root.is_relative_to(out),
                    "Scratch output must be disjoint from the source root")
            out.mkdir()
            for name, body in outputs.items():
                with (out / name).open("xb") as stream:
                    stream.write(body)
            require({name: pin((out / name).read_bytes()) for name in outputs} == receipt["output_pins"],
                    "Scratch output readback differs")
            with (out / "OUTPUT-PINS.json").open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(formatted)
        print(formatted, end="")
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"HOLD: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

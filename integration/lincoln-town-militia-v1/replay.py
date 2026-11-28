"""Stage one Lincoln starting-garrison change with an exact inverse."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

BASE = "5db0c0a1c1b401312915e77ce95a6d85586bdcef"
SCENE = Path("data/world/maps/campaign/imperial_campaign/descr_strat.txt")
SELECTED = Path("authoring/current-source36") / SCENE
PROFILES = {
    "main": (SELECTED,
             (536304, "9d8abcdda65b9242aa9e8742cddcaba9b6596988fb5b92f42ae57798b0851dc5"),
             (536308, "1760f0563abbf8b2d24f5fcde0b0005216af742fec09d90f4c11429fe5aee514")),
    "msi": (SCENE,
            (536890, "00b1e0f2ead21db38bbecbfbfaf254a4608bc3f9b02b4e87028dfb1f10f9f96d"),
            (536894, "4f85f41d794583fc367c147eac45e7d5c1b8e1a0f32a00a8864b208e304519c4")),
}
ACTOR = b"\ncharacter\tRobert, general, male, age 30, x 2314, y 1156\narmy\n"
LINCOLN = (b"\nsettlement\n{\n\tlevel village\n\tregion Lincoln_Alt_Province\n\n"
        b"\tyear_founded 0\n\tpopulation 400\n\tplan_set default_set\n"
        b"\tfaction_creator england\n\n\tbuilding\n\t{\n"
        b"\t\ttype core_building wooden_pallisade\n\t}\n}\n")
PEASANTS, MILITIA = b"Peasants", b"Town Militia"
UNIT = b"unit\t\t%s\t\texp 0 armour 0 weapon_lvl 0\n\n"


def pin(body):
    return len(body), sha256(body).hexdigest()


def change_army(body, old, new):
    header = b"\nfaction england, balanced smith\n"
    if body.count(header) != 1:
        raise ValueError("Expected exactly one England opening faction block")
    start = body.index(header) + len(header) - 1
    end = body.index(b"\nfaction ", start + 1)
    block = body[start:end]
    if block.count(LINCOLN) != 1 or body.count(b"\n\tregion Lincoln_Alt_Province\n") != 1:
        raise ValueError("Lincoln_Alt settlement data or owner differs")
    if body.count(ACTOR) != 1 or block.count(ACTOR + (UNIT % old)) != 1:
        raise ValueError("Lincoln_Alt actor or single-company army differs")
    result = block.replace(ACTOR + (UNIT % old), ACTOR + (UNIT % new), 1)
    return body[:start] + result + body[end:]


def replay(body, profile, *, inverse=False):
    _, before, after = PROFILES[profile]
    old, new = PEASANTS, MILITIA
    if inverse:
        before, after = after, before
        old, new = new, old
    if pin(body) != before:
        raise ValueError("Exact scene input pin differs")
    result = change_army(body, old, new)
    if pin(result) != after or change_army(result, new, old) != body:
        raise ValueError("Scene output or exact inverse differs")
    return result


def read(root, relative):
    path = root / relative
    if path.resolve(strict=True) != path or not path.is_file():
        raise ValueError(f"Expected a regular unaliased file: {relative}")
    return path.read_bytes()


def check_providers(root, expected):
    for name, identity in expected.items():
        relative = Path(name)
        if relative.is_absolute() or ".." in relative.parts or not relative.parts or relative.parts[0] != "data":
            raise ValueError(f"Invalid provider path: {name}")
        if pin(read(root, relative)) != tuple(identity):
            raise ValueError(f"Exact provider pin differs: {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", required=True, choices=PROFILES)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--output-new", type=Path)
    parser.add_argument("--inverse", action="store_true")
    args = parser.parse_args()
    relative = PROFILES[args.profile][0]
    try:
        root = args.source_root.resolve(strict=True)
        body = read(root, relative)
        output = replay(body, args.profile, inverse=args.inverse)
        if args.profile == "msi" and not args.inverse:
            expected = json.loads(Path(__file__).with_name("PROVIDERS.json").read_bytes())
            check_providers(root, expected)
            display = re.compile(r"(?m)^[ \t]*\{Town_Militia\}[ \t]*Town Militia[ \t\r]*$")
            for name in ("data/text/export_units.txt", "data/text/english/export_units.txt"):
                if len(display.findall(read(root, Path(name)).decode("utf-16"))) != 1:
                    raise ValueError(f"English Town Militia display key differs: {name}")
        if args.output_new is not None:
            stage = args.output_new.absolute()
            if (stage.resolve() != stage or root == stage or root in stage.parents or stage in root.parents
                    or "steamapps" in {p.casefold() for p in stage.parts}):
                raise ValueError("Output must be in a new unaliased scratch tree outside input and Steam")
            stage.mkdir()
            target = stage / relative
            target.parent.mkdir(parents=True)
            with target.open("xb") as stream:
                stream.write(output)
            if target.read_bytes() != output:
                raise ValueError("Scratch output readback differs")
    except (OSError, ValueError) as error:
        parser.exit(1, f"HOLD: {error}\n")
    print(json.dumps({"target": relative.as_posix(), "input": pin(body), "output": pin(output)}, indent=2))


if __name__ == "__main__":
    main()

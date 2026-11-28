"""Stage one Schwerin starting-garrison change with an exact inverse."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

BASE = "1d4a321232238faefa8899104364f881ee11dd89"
SCENE = Path("data/world/maps/campaign/imperial_campaign/descr_strat.txt")
SELECTED = Path("authoring/current-source36") / SCENE
PROFILES = {
    "main": (SELECTED,
             (536304, "9d8abcdda65b9242aa9e8742cddcaba9b6596988fb5b92f42ae57798b0851dc5"),
             (536325, "4290e341e2547d8d87beb4d4c038e8789004f0ef1f2d31cff6f85781311383d8")),
    "msi": (SCENE,
            (536894, "4f85f41d794583fc367c147eac45e7d5c1b8e1a0f32a00a8864b208e304519c4"),
            (536915, "30c006d8d97517a9675094c47f2623c82934d8a7555a63176be5f08c2d6d8660")),
}
ACTOR = b"\ncharacter\tElberhard, general, male, age 20, x 2468, y 1163\narmy\n"
SCHWERIN = (b"\nsettlement castle\n{\n\tlevel village\n\tregion Schwerin_Province\n\n"
        b"\tyear_founded 0\n\tpopulation 400\n\tplan_set default_set\n"
        b"\tfaction_creator holy_roman_empire\n\n\tbuilding\n\t{\n"
        b"\t\ttype core_castle_building motte_and_bailey\n\t}\n}\n")
PEASANTS, MAIL_SPEARMEN = b"Peasants", b"DLVA 1180 Mail Spearmen Proxy"
UNIT = b"unit\t\t%s\t\texp 0 armour 0 weapon_lvl 0\n\n"


def pin(body):
    return len(body), sha256(body).hexdigest()


def change_army(body, old, new):
    header = b"\nfaction holy_roman_empire, balanced smith\n"
    if body.count(header) != 1:
        raise ValueError("Expected exactly one Holy Roman Empire opening faction block")
    start = body.index(header) + len(header) - 1
    end = body.index(b"\nfaction ", start + 1)
    block = body[start:end]
    if block.count(SCHWERIN) != 1 or body.count(b"\n\tregion Schwerin_Province\n") != 1:
        raise ValueError("Schwerin settlement data or owner differs")
    if body.count(ACTOR) != 1 or block.count(ACTOR + (UNIT % old)) != 1:
        raise ValueError("Schwerin actor or single-company army differs")
    result = block.replace(ACTOR + (UNIT % old), ACTOR + (UNIT % new), 1)
    return body[:start] + result + body[end:]


def replay(body, profile, *, inverse=False):
    _, before, after = PROFILES[profile]
    old, new = PEASANTS, MAIL_SPEARMEN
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
            display = re.compile(r"(?m)^[ \t]*\{DLVA_1180_Mail_Spearmen_Proxy\}[ \t]*Mail Spearmen[ \t\r]*$")
            for name in ("data/text/export_units.txt", "data/text/english/export_units.txt"):
                if len(display.findall(read(root, Path(name)).decode("utf-16"))) != 1:
                    raise ValueError(f"English Mail Spearmen display key differs: {name}")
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

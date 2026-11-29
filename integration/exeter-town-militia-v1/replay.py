"""Rehearse the Exeter starting garrison change with byte-exact rollback."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import struct

PINS_PATH = Path(__file__).with_name("PINS.json")
PINS = json.loads(PINS_PATH.read_bytes())
SCENE = Path("data/world/maps/campaign/imperial_campaign/descr_strat.txt")
SCENES = {"main": Path("authoring/current-source36") / SCENE, "msi": SCENE}
FACTION = b"\nfaction england, balanced smith\n"
TOWN = (b"\nsettlement\n{\n\tlevel village\n\tregion Devon_Province\n\n"
        b"\tyear_founded 0\n\tpopulation 400\n\tplan_set default_set\n"
        b"\tfaction_creator england\n\n\tbuilding\n\t{\n"
        b"\t\ttype core_building wooden_pallisade\n\t}\n}\n")
ACTOR = b"\ncharacter\tRoger, general, male, age 30, x 2289, y 1112\narmy\nunit\t\t"
NORWICH = b"\ncharacter\tHenry, general, male, age 30, x 2342, y 1146\narmy\nunit\t\t"
FIELDS = b"\t\texp 0 armour 0 weapon_lvl 0\n\n"
PEASANTS, MILITIA = b"Peasants", b"Town Militia"
PROVINCE_RGB = (27, 73, 45)


def pin(body):
    return [len(body), sha256(body).hexdigest()]


def locate(body, unit, norwich_unit):
    if body.count(FACTION) != 1:
        raise ValueError("England faction header missing or ambiguous")
    start = body.index(FACTION) + len(FACTION) - 1
    england = body[start:body.index(b"\nfaction ", start + 1)]
    if england.count(TOWN) != 1 or body.count(b"\n\tregion Devon_Province\n") != 1:
        raise ValueError("Exeter settlement owner, tier or building differs")
    if len(re.findall(rb"(?m)^character[^\n]*, x 2289, y 1112$", body)) != 1:
        raise ValueError("Exeter actor coordinate missing or ambiguous")
    record = ACTOR + unit + FIELDS
    if england.count(record) != 1:
        raise ValueError("Exeter actor or exact single-company army differs")
    if england.count(NORWICH + norwich_unit + FIELDS) != 1:
        raise ValueError("Receiving Norwich army differs")
    return start + england.index(record) + len(ACTOR)


def replay(body, profile, *, inverse=False):
    plan = PINS["profiles"][profile]
    before, after = plan["before"], plan["after"]
    old, new = PEASANTS, MILITIA
    if inverse:
        before, after, old, new = after, before, new, old
    if pin(body) != before:
        raise ValueError("Exact scene input pin differs")
    norwich = plan["norwich_unit"].encode("ascii")
    offset = locate(body, old, norwich)
    if offset != plan["offset"] or body.count(b"\n", 0, offset) + 1 != plan["line"]:
        raise ValueError("Exact Exeter token location differs")
    result = body[:offset] + new + body[offset + len(old):]
    undo = result[:offset] + old + result[offset + len(new):]
    if pin(result) != after or locate(result, new, norwich) != offset or undo != body:
        raise ValueError("Exact output or inverse differs")
    return result


def read_regular(root, relative):
    path = root / relative
    if path.resolve(strict=True) != path or not path.is_file():
        raise ValueError(f"Expected an unaliased regular file: {relative}")
    return path.read_bytes()


def verify_marker(body):
    if len(body) < 18:
        raise ValueError("Truncated region raster")
    width, height = struct.unpack_from("<HH", body, 12)
    start = 18 + body[0]
    if ((width, height) != (3400, 1540) or body[1:3] != b"\0\2"
            or body[16] != 24 or body[17] & 16 or len(body) < start + width * height * 3):
        raise ValueError("Region raster format differs")

    def rgb(x, y):
        row = height - 1 - y if body[17] & 32 else y
        at = start + 3 * (row * width + x)
        return tuple(body[at:at + 3][::-1])

    if rgb(2289, 1112) != (0, 0, 0):
        raise ValueError("Exeter city marker differs")
    if any(rgb(x, y) != PROVINCE_RGB for x, y in ((2288, 1112), (2290, 1112),
                                                 (2289, 1111), (2289, 1113))):
        raise ValueError("Exeter marker and adjacent Devon province colors disagree")


def verify_providers(root, expected):
    for name, identity in expected.items():
        body = read_regular(root, Path(name))
        if pin(body) != identity:
            raise ValueError(f"Exact provider pin differs: {name}")
        if name == "data/world/maps/base/map_regions.tga":
            verify_marker(body)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--profile", choices=SCENES, required=True)
    cli.add_argument("--source-root", type=Path, required=True)
    cli.add_argument("--output-new", type=Path)
    cli.add_argument("--inverse", action="store_true")
    args = cli.parse_args()
    relative = SCENES[args.profile]
    try:
        root = args.source_root.resolve(strict=True)
        body = read_regular(root, relative)
        result = replay(body, args.profile, inverse=args.inverse)
        providers = PINS["msi_providers"] if args.profile == "msi" and not args.inverse else {}
        verify_providers(root, providers)
        if args.output_new:
            stage = args.output_new.absolute()
            if (stage.resolve() != stage or stage == root or root in stage.parents
                    or stage in root.parents or "steamapps" in {part.casefold() for part in stage.parts}):
                raise ValueError("Output must be fresh scratch outside the receiver and Steam")
            stage.mkdir()
            out = stage / relative
            out.parent.mkdir(parents=True)
            with out.open("xb") as stream:
                stream.write(result)
            if out.read_bytes() != result:
                raise OSError("Scratch output readback differs")
    except (OSError, ValueError) as error:
        cli.exit(1, f"HOLD: {error}\n")
    print(json.dumps({
        "status": "PASS_EXACT_REPLAY", "profile": args.profile, "target": relative.as_posix(),
        "direction": "inverse" if args.inverse else "forward", "input": pin(body), "output": pin(result),
        "offset": PINS["profiles"][args.profile]["offset"], "provider_count": len(providers),
        "exact_inverse": True, "native_launch": False,
    }, indent=2))


if __name__ == "__main__":
    main()

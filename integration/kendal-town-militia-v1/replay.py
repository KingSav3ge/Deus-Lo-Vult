"""Stage Kendal on the exact post-Exeter 1180 campaign scene."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import struct

PINS = json.loads(Path(__file__).with_name("PINS.json").read_bytes())
SCENE = Path("data/world/maps/campaign/imperial_campaign/descr_strat.txt")
FACTION = b"\nfaction england, balanced smith\n"
TOWN = (b"\nsettlement\n{\n\tlevel village\n\tregion Westmorland_Province\n\n"
        b"\tyear_founded 0\n\tpopulation 400\n\tplan_set default_set\n"
        b"\tfaction_creator england\n\n\tbuilding\n\t{\n"
        b"\t\ttype core_building wooden_pallisade\n\t}\n}\n")
KENDAL = b"\ncharacter\tHenry, general, male, age 30, x 2277, y 1184\narmy\nunit\t\t"
NORWICH = b"\ncharacter\tHenry, general, male, age 30, x 2342, y 1146\narmy\nunit\t\t"
EXETER = b"\ncharacter\tRoger, general, male, age 30, x 2289, y 1112\narmy\nunit\t\t"
FIELDS = b"\t\texp 0 armour 0 weapon_lvl 0\n\n"
PEASANTS, MILITIA = b"Peasants", b"Town Militia"


def pin(body):
    return [len(body), sha256(body).hexdigest()]


def locate(body, unit):
    if body.count(FACTION) != 1:
        raise ValueError("England faction header missing or ambiguous")
    start = body.index(FACTION) + len(FACTION) - 1
    england = body[start:body.index(b"\nfaction ", start + 1)]
    if england.count(TOWN) != 1 or body.count(b"\n\tregion Westmorland_Province\n") != 1:
        raise ValueError("Kendal settlement owner, tier or building differs")
    if len(re.findall(rb"(?m)^character[^\n]*, x 2277, y 1184$", body)) != 1:
        raise ValueError("Kendal actor coordinate missing or ambiguous")
    record = KENDAL + unit + FIELDS
    if england.count(record) != 1:
        raise ValueError("Kendal actor or single-company army differs")
    for label, roster in (("Norwich", NORWICH), ("Exeter", EXETER)):
        if england.count(roster + MILITIA + FIELDS) != 1:
            raise ValueError(f"Protected {label} starting roster differs")
    return start + england.index(record) + len(KENDAL)


def replay(body, *, inverse=False):
    before, after = PINS["virtual_after_exeter"], PINS["kendal_candidate"]
    old, new = PEASANTS, MILITIA
    if inverse:
        before, after, old, new = after, before, new, old
    if pin(body) != before:
        raise ValueError("Exact scene input pin differs")
    offset = locate(body, old)
    if offset != PINS["token_offset"] or body.count(b"\n", 0, offset) + 1 != PINS["line"]:
        raise ValueError("Kendal token location differs")
    result = body[:offset] + new + body[offset + len(old):]
    if (pin(result) != after or locate(result, new) != offset
            or result[:offset] + old + result[offset + len(new):] != body):
        raise ValueError("Kendal output or exact inverse differs")
    return result


def verify_marker(raw):
    if len(raw) < 18:
        raise ValueError("Truncated region raster")
    w, h = struct.unpack_from("<HH", raw, 12)
    start = 18 + raw[0]
    if ((w, h) != (3400, 1540) or raw[1:3] != b"\0\2" or raw[16] != 24
            or raw[17] & 16 or len(raw) < start + w * h * 3):
        raise ValueError("Region raster format differs")

    def rgb(x, y):
        row = h - 1 - y if raw[17] & 32 else y
        at = start + 3 * (row * w + x)
        return tuple(raw[at:at + 3][::-1])

    neighbors = ((2276, 1184), (2278, 1184), (2277, 1183), (2277, 1185))
    if rgb(2277, 1184) != (0, 0, 0) or any(rgb(x, y) != (170, 41, 57) for x, y in neighbors):
        raise ValueError("Kendal marker or adjacent Westmorland province color differs")


def verify_providers(root, expected):
    for name, desired in expected.items():
        path = root / name
        if path.resolve(strict=True) != path or not path.is_file():
            raise ValueError(f"Expected exact regular provider: {name}")
        raw = path.read_bytes()
        if pin(raw) != desired:
            raise ValueError(f"Exact provider pin differs: {name}")
        if name == "data/world/maps/base/map_regions.tga":
            verify_marker(raw)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--scene", type=Path, required=True, help="Exact input descr_strat.txt")
    cli.add_argument("--mod-readset", type=Path, help="Provider root for forward verification")
    cli.add_argument("--output-new", type=Path, help="Fresh scratch output file, outside Steam")
    cli.add_argument("--inverse", action="store_true")
    args = cli.parse_args()
    try:
        scene = args.scene.absolute()
        if scene.resolve(strict=True) != scene or not scene.is_file():
            raise ValueError("Expected an unaliased scene file")
        body = scene.read_bytes()
        result = replay(body, inverse=args.inverse)
        providers = {} if args.inverse else PINS["providers"]
        root = args.mod_readset.resolve(strict=True) if args.mod_readset else None
        if providers and root is None:
            raise ValueError("--mod-readset is required for forward verification")
        if providers:
            verify_providers(root, providers)
        if args.output_new:
            output = args.output_new.absolute()
            if (output.resolve() != output or "steamapps" in {p.casefold() for p in output.parts}
                    or (root is not None and (output == root or root in output.parents))):
                raise ValueError("Output must be a fresh file outside Steam and the provider root")
            with output.open("xb") as stream:
                stream.write(result)
            if output.read_bytes() != result:
                raise OSError("Scratch output readback differs")
        if scene.read_bytes() != body:
            raise OSError("Input scene changed during verification")
    except (OSError, ValueError) as error:
        cli.exit(1, f"HOLD: {error}\n")
    print(json.dumps({"input": pin(body), "output": pin(result), "provider_count": len(providers),
                      "direction": "inverse" if args.inverse else "forward", "exact_inverse": True},
                     indent=2))


if __name__ == "__main__":
    main()

"""Verify the virtual post-Exeter Eberhard placement. Writes no files."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct

MANIFEST_SHA = "60ed9eab806c84c2ccb709f4de745f3f34eae0af2824a9e5585c5f06024b5f82"
BASE = "data/world/maps/base/"
OLD = b"character\tEberhard, general, male, age 20, x 2396, y 1136\n"
NEW = OLD.replace(b"2396", b"2416")
ARMY = b"army\nunit\t\tPeasants\t\texp 0 armour 0 weapon_lvl 0\n"
FACTION = re.compile(rb"(?m)^faction[ \t]+([^,\s]+),[^\n]*$")
POSITION = re.compile(rb"\bx\s+(\d+)\s*,\s*y\s+(\d+)\b")
MAP_SHAPE = {"logical": (3400, 1540), "doubled": (6801, 3081)}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def manifest():
    body = Path(__file__).with_name("PATCH.json").read_bytes()
    need(pin(body)["sha256"] == MANIFEST_SHA, "wrong patch identity")
    return json.loads(body)


def block_faction(raw, pos):
    result = None
    for match in FACTION.finditer(raw, 0, pos):
        result = match[1]
    return result


def owner(raw, region):
    identifier = rb"(?m)^[ \t]*region[ \t]+" + re.escape(region) + rb"[ \t]*$"
    rows = list(re.finditer(identifier, raw))
    need(len(rows) == 1, "nonunique scene province")
    return block_faction(raw, rows[0].start())


def apply(raw, patch, inverse=False):
    first, second = ("after", "before") if inverse else ("before", "after")
    direction = "inverse" if inverse else "forward"
    old, new = (NEW, OLD) if inverse else (OLD, NEW)
    need(pin(raw) == patch[first], "wrong exact scene preimage")
    need(raw.count(old + ARMY) == 1 and raw.count(new) == 0, "wrong Eberhard/army preimage")
    start = raw.index(old + ARMY)
    need(block_faction(raw, start) == b"holy_roman_empire", "Eberhard in wrong faction")
    edit = patch[direction]
    index = old.index(b", x ") + len(b", x ")
    at = start + index
    need(at == edit["offset"], "wrong coordinate offset")
    old_x = edit["expect_ascii"].encode("ascii")
    new_x = edit["replace_ascii"].encode("ascii")
    need(old_x == old[index:index+4] and new_x == new[index:index+4], "wrong coordinate edit")
    updated = raw[:at] + new_x + raw[at+4:]
    need(updated.count(new + ARMY) == 1, "postimage actor or army differs")
    need(updated[:at] + old_x + updated[at+4:] == raw, "inverse differs")
    need(pin(updated) == patch[second], "wrong exact scene postimage")
    return updated


def occupants(raw, x, y, radius=1):
    found = []
    for line in raw.splitlines():
        line = line.partition(b";")[0].strip()
        match = POSITION.search(line)
        if line.startswith((b"resource ", b"fort ", b"watchtower ")):
            match = match or re.search(rb"(?:^|,|\s)(\d+)\s*,\s*(\d+)\s*$", line)
        if match and max(abs(int(match[1])-x), abs(int(match[2])-y)) <= radius:
            found.append(line)
    return found


def window(raw, shape, centre, radius):
    width, height = MAP_SHAPE[shape]
    expected = struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0, width, height, 24, 0)
    need(raw[:18] == expected and len(raw) == 18 + width*height*3, "wrong TGA layout")
    x, y = centre
    return {raw[18+3*(j*width+i):21+3*(j*width+i)].hex()
            for j in range(y-radius, y+radius+1) for i in range(x-radius, x+radius+1)}


def check_map(root, patch, original):
    slices = {}
    wanted = {"map_regions.tga", "map_features.tga", "map_trade_routes.tga",
              "map_heights.tga", "map_ground_types.tga", "map_heights.hgt", "RUNTIME-REGION-CROSSWALK.json"}
    for relative, expected in patch["protected"].items():
        path = root/relative
        if path.name in wanted:
            body = path.read_bytes()
            need(pin(body) == expected, f"map input differs: {relative}")
            slices[path.name] = body
        else:
            with path.open("rb") as f:
                actual = {"bytes": path.stat().st_size, "sha256": hashlib.file_digest(f, "sha256").hexdigest()}
            need(actual == expected, f"protected input differs: {relative}")

    for region, expected in ((b"Utrecht_Province", b"flanders"),
                             (b"Siatutanda_Province", b"holy_roman_empire")):
        need(owner(original, region) == expected, "scene ownership differs")
    x, y = 2416, 1136
    need(not occupants(original, x, y), "occupied destination or neighbouring tile")
    rows = json.loads(slices["RUNTIME-REGION-CROSSWALK.json"])
    need(sum((row.get("region"), row.get("city_game_xy"), row.get("owner")) ==
             ("Utrecht_Province", [2396, 1136], "holy_roman_empire") for row in rows) == 1,
         "Utrecht authoring/scene distinction differs")
    need(sum((row.get("region"), row.get("rgb"), row.get("city_game_xy"), row.get("index")) ==
             ("Siatutanda_Province", [218, 188, 23], [2429, 1134], 724) for row in rows) == 1,
         "Siatutanda region binding differs")
    need(window(slices["map_regions.tga"], "logical", (2396, 1136), 0) == {"000000"},
         "Utrecht marker differs")
    need(window(slices["map_regions.tga"], "logical", (x, y), 1) == {"17bcda"}, "foreign host or marker")
    for layer in ("map_features.tga", "map_trade_routes.tga"):
        need(window(slices[layer], "logical", (x, y), 1) == {"000000"}, f"destination intersects {layer}")
    centre = (2*x+1, 2*y+1)
    need(window(slices["map_heights.tga"], "doubled", centre, 3) == {"010101"}, "non-land legacy height")
    need(window(slices["map_ground_types.tga"], "doubled", centre, 3) == {"007c65", "808000"},
         "unexpected ground in destination footprint")
    hgt = slices["map_heights.hgt"]
    need(hgt[:8] == struct.pack("<II", 6801, 3081), "wrong HGT layout")
    raw_heights = {struct.unpack_from("<f", hgt, 8+4*(6801*j+i))[0]
                   for j in range(centre[1]-3, centre[1]+4)
                   for i in range(centre[0]-3, centre[0]+4)}
    need(raw_heights == {37.29910659790039}, "unexpected relief in destination footprint")
    return {"host": "Siatutanda_Province", "owner": "holy_roman_empire", "authored_objects_in_window": 0,
            "same_host_tiles": 9, "flat_dry_hgt_samples": 49, "hgt": 37.29910659790039,
            "protected_files_verified": len(patch["protected"])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mod_root", type=Path)
    args = parser.parse_args()
    try:
        patch = manifest()
        original = (args.mod_root/patch["target"]).read_bytes()
        candidate = apply(original, patch)
        need(apply(candidate, patch, inverse=True) == original, "inverse failed")
        changes = [i for i, pair in enumerate(zip(original, candidate)) if pair[0] != pair[1]]
        need(changes == [64066, 64067], "some other scene byte changed")
        proof = check_map(args.mod_root, patch, original)
        print(json.dumps({"status": "PASS_OFFLINE", "native": "NOT_RUN", "changed_offsets": changes,
                          "input": pin(original), "output": pin(candidate), "inverse_exact": True,
                          "static_destination": proof}, indent=2))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"REFUSED: {exc}\n")


if __name__ == "__main__":
    main()

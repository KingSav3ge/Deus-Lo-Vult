"""Replay the four qualified port moves on the exact selected Main source."""
import argparse
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from


BASE = "731c4dda192b9d50ec9cd9d404535b10645e4239"
BASE_TREE = "a9ba34409641b3beeff80acf94ee77f07f7e4e89"
MSI_RECEIPT = (4280, "52ba8d0f965f7d0e56921a3356713a325e34ec8c00d3e3165676d93bbef306f5")
PROFILE = "authoring/current-source36"
MANIFEST = Path("reports/source36-sync/AUTHORING-INPUTS.json")
MAP = "data/world/maps/base/map_regions.tga"
REGIONS = "data/world/maps/base/descr_regions.txt"
CROSSWALK = "RUNTIME-REGION-CROSSWALK.json"
MAP_BEFORE = (15708018, "411617c7178f2902503d744585d2e603da745d464da8a2da66c837799924f5e7")
MAP_AFTER = (15708018, "285da211a7635c3ca8f44bb1105dacd965ad20f82d22e0f33275a0b3b487a4ff")
CROSSWALK_BEFORE = (1096498, "2ff14bfaf732423d78d0412df0fca894049aa1274f654e8a6745570bf5db5283")
CROSSWALK_AFTER = (1096498, "240600b32b0bc670ab3308614b49f19c5fa33d07969eafa9a7f3aa678c4bbb09")
REGIONS_PIN = (473920, "f7ef914f8dc8a77733356791dc3a00c5ca4cb22a2c545e73f536896cfa51fc82")
HEADER = bytes.fromhex("000002000000000000000000480d04061800")
FRAME = "USER_CROP_3400x1540_GAME_BOTTOM_LEFT"
PORT = bytes.fromhex("ffffff")
SEA = bytes.fromhex("e98c29")
CARDINAL = ((-1, 0), (1, 0), (0, -1), (0, 1))


@dataclass(frozen=True)
class PortMove:
    index: int
    ordinal: int
    region: str
    settlement: str
    old: tuple[int, int]
    new: tuple[int, int]
    host: bytes
    receipt_offsets: tuple[int, int]


MOVES = (
    PortMove(231, 231, "Pskov_Province", "Pskov", (2593, 1220), (2592, 1221),
             bytes.fromhex("5fb13a"), (12451797, 12461994)),
    PortMove(989, 989, "Agacale_Lu_province", "Bimini_settlement", (1188, 714), (1189, 714),
             bytes.fromhex("798191"), (7286382, 7286385)),
    PortMove(1118, 1118, "Mazahua_Milli_province", "Mexica_Altepetl_settlement", (1039, 551), (1040, 551),
             bytes.fromhex("12a228"), (5623335, 5623338)),
    PortMove(1864, 1800, "DLVA9_Islands_Bahamas_Region", "DLVA9_Islands_Bahamas_Centre",
             (1263, 664), (1262, 664), bytes.fromhex("f3269e"), (6776607, 6776604)),
)


def require(valid, reason):
    if not valid:
        raise ValueError(reason)


def pin(body):
    return len(body), sha256(body).hexdigest()


def checked(body, expected, label):
    require(pin(body) == expected, f"Unexpected {label} size or SHA-256")
    return body


def offset_reader(body):
    require(body[:18] == HEADER, "Unexpected selected raster header")
    width, height, depth, descriptor = unpack_from("<HHBB", body, 12)
    stride = depth // 8
    start = 18 + body[0]
    require(len(body) == start + width * height * stride, "Unexpected selected raster extent")

    def offset(cell):
        x, y = cell
        require(0 <= x < width and 0 <= y < height, f"Out-of-range logical cell: {cell}")
        column = width - 1 - x if descriptor & 0x10 else x
        row = height - 1 - y if descriptor & 0x20 else y
        return start + (row * width + column) * stride

    return offset


def validate_hosts(definitions):
    lines = definitions.decode("cp1252").splitlines()
    for move in MOVES:
        hits = [i for i, line in enumerate(lines) if line == move.region]
        require(len(hits) == 1, f"Ambiguous native region: {move.region}")
        seat = hits[0] + 1
        if lines[seat].strip().startswith("legion:"):
            seat += 1
        rgb = list(map(int, lines[seat + 3].split()))
        require(lines[seat].strip() == move.settlement and bytes(reversed(rgb)) == move.host,
                f"Native settlement or palette changed: {move.region}")


def encode_crosswalk(rows):
    return (json.dumps(rows, ensure_ascii=False, indent=2) + "\n").encode()


def move_crosswalk(body, *, inverse):
    rows = json.loads(body)
    require(encode_crosswalk(rows) == body, "Crosswalk serialization changed")
    for move in MOVES:
        old, new = (move.new, move.old) if inverse else (move.old, move.new)
        targets = [row for row in rows if row["index"] == move.index or row["region"] == move.region]
        require(len(targets) == 1, f"Ambiguous crosswalk host: {move.region}")
        row = targets[0]
        require(row["index"] == move.index and row["region"] == move.region and
                row["settlement"] == move.settlement and row["native_definition_ordinal"] == move.ordinal and
                row["active"] is True and row["current_coordinate_frame"] == FRAME and
                row["rgb"] == list(move.host[::-1]) and row["ports_game_xy"] == [list(old)],
                f"Crosswalk host or port preimage differs: {move.region}")
        require(sum(list(old) in value["ports_game_xy"] for value in rows) == 1 and
                not any(list(new) in value["ports_game_xy"] for value in rows) and
                not any(value.get("city_game_xy") in [list(old), list(new)] for value in rows),
                f"Port move would overlap a marker: {move.region}")
        row["ports_game_xy"] = [list(new)]
    return encode_crosswalk(rows)


def patch_map(body, *, inverse):
    to_offset = offset_reader(body)
    output = bytearray(body)
    changes = []

    def color(image, cell):
        at = to_offset(cell)
        return image[at:at + 3]

    def neighbors(image, cell):
        x, y = cell
        return [color(image, (x + dx, y + dy)) for dx, dy in CARDINAL]

    for move in MOVES:
        require(tuple(map(to_offset, (move.old, move.new))) == move.receipt_offsets,
                f"Receipt offset differs for {move.region}")
        old, new = (move.new, move.old) if inverse else (move.old, move.new)
        require(color(body, old) == PORT and color(body, new) == move.host,
                f"Raster preimage differs: {move.region}")
        require(move.host in neighbors(body, old) and SEA in neighbors(body, old) and
                SEA in neighbors(body, new),
                f"Port change is not on the authored coast: {move.region}")
        for cell, before, after in ((old, PORT, move.host), (new, move.host, PORT)):
            at = to_offset(cell)
            output[at:at + 3] = after
            changes.append({"logical_xy": cell, "offset": at, "before_bgr": before.hex(),
                            "after_bgr": after.hex(), "host_id": move.index})
        adjacent = neighbors(output, new)
        require(move.host in adjacent and SEA in adjacent, f"New marker lacks coast or host: {move.region}")

    require(len({row["offset"] for row in changes}) == 8, "Overlapping port edits")
    return bytes(output), sorted(changes, key=lambda row: row["offset"])


def replay(raster, crosswalk, definitions, *, inverse=False):
    prior_map, next_map = (MAP_AFTER, MAP_BEFORE) if inverse else (MAP_BEFORE, MAP_AFTER)
    prior_crosswalk, next_crosswalk = ((CROSSWALK_AFTER, CROSSWALK_BEFORE) if inverse
                                       else (CROSSWALK_BEFORE, CROSSWALK_AFTER))
    checked(raster, prior_map, "source raster preimage")
    checked(crosswalk, prior_crosswalk, "source crosswalk preimage")
    validate_hosts(checked(definitions, REGIONS_PIN, "native definitions"))
    result_map, changes = patch_map(raster, inverse=inverse)
    result_crosswalk = move_crosswalk(crosswalk, inverse=inverse)
    checked(result_map, next_map, "source raster postimage")
    checked(result_crosswalk, next_crosswalk, "source crosswalk postimage")
    restored_map, _ = patch_map(result_map, inverse=not inverse)
    restored_crosswalk = move_crosswalk(result_crosswalk, inverse=not inverse)
    require((restored_map, restored_crosswalk) == (raster, crosswalk), "Exact inverse failed")
    return result_map, result_crosswalk, {
        "source_reference": BASE, "source_reference_tree": BASE_TREE,
        "mode": "inverse" if inverse else "forward", "header_hex": HEADER.hex(),
        "msi_sparse_receipt": MSI_RECEIPT, "raster_before": prior_map, "raster_after": next_map,
        "crosswalk_before": prior_crosswalk, "crosswalk_after": next_crosswalk,
        "changed_words": changes, "crosswalk_ports_game_xy_ids": [move.index for move in MOVES],
        "native_qualified": False,
    }


def source_read(root, relative):
    target = (root / relative).resolve(strict=True)
    require(target.is_relative_to(root), f"Input escapes source root: {relative}")
    return target.read_bytes()


def source_inputs(root):
    entries = json.loads(source_read(root, MANIFEST))["files"]
    bodies = []
    for target, physical, expected in ((MAP, f"{PROFILE}/{MAP}", MAP_BEFORE),
                                       (CROSSWALK, CROSSWALK, CROSSWALK_BEFORE),
                                       (REGIONS, f"{PROFILE}/{REGIONS}", REGIONS_PIN)):
        record = entries.get(target, {})
        require(record.get("repository_path") == physical and
                (record.get("bytes"), record.get("sha256")) == expected,
                f"Selected authoring provider changed: {target}")
        bodies.append(checked(source_read(root, physical), expected, physical))
    return bodies


def overlaps(first, second):
    return first.is_relative_to(second) or second.is_relative_to(first)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True, help="Hydrated exact selected source tree")
    parser.add_argument("--restore-from", type=Path, help="Previously staged forward output directory")
    parser.add_argument("--output-new", type=Path, help="Absent output directory outside the source tree")
    args = parser.parse_args()
    try:
        root = args.source_root.resolve(strict=True)
        raster, crosswalk, definitions = source_inputs(root)
        restore = args.restore_from.resolve(strict=True) if args.restore_from else None
        if restore is not None:
            require(restore.is_dir() and not overlaps(root, restore), "Inverse input must be separate from the source")
            raster = source_read(restore, Path(MAP).name)
            crosswalk = source_read(restore, CROSSWALK)
        result_map, result_crosswalk, receipt = replay(raster, crosswalk, definitions, inverse=restore is not None)
        if args.output_new is not None:
            require(not args.output_new.is_symlink(), "Output must be a new directory")
            output = args.output_new.resolve()
            require(not overlaps(output, root) and (restore is None or not overlaps(output, restore)),
                    "Output must be separate from all inputs")
            output.mkdir()
            for basename, body in ((Path(MAP).name, result_map), (CROSSWALK, result_crosswalk)):
                with (output / basename).open("xb") as stream:
                    stream.write(body)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(2, f"HOLD: {exc}\n")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()

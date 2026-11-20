"""Dry-run a paired, four-node Ashdown Forest terrain correction. Writes no files."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import stat
import struct
import sys


CORE = ((4672, 2238), (4673, 2238), (4672, 2239), (4673, 2239))
FLANKS = ((4672, 2235), (4673, 2235), (4672, 2243), (4673, 2243))
SHORE = ((2331, 1114, 1115), (2335, 1114, 1115), (2339, 1113, 1114))
CENTRE = (4673, 2239)
SEA = bytes((233, 140, 41))
ZERO = bytes(3)
MARKERS = (ZERO, bytes((255, 255, 255)))
NEIGHBORS = tuple((dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy)
PAIRS = ("hgt", "height")
TABLE = tuple(struct.pack("<f", code * 9511.272 / 255) for code in range(256))
FROM_FLOAT = {word: code for code, word in enumerate(TABLE)}
PROFILE_SHA256 = "b1ab63e4a7bcba4b193f26f69882c88605b59cb0ac80da421ffbe6ef61a7565c"
INPUTS = {
    "hgt": ("map_heights.hgt", (6801, 3081), 8, 4, "511ad7797945ef16fe4f440e44d09af7a9d93cea9d2373e0fb9a23542f3962f8"),
    "height": ("map_heights.tga", (6801, 3081), 18, 3, "7ccb989aee87553242568b56745fc33a1bec495c4398357d8cdcbc350128bde4"),
    "regions": ("map_regions.tga", (3400, 1540), 18, 3, "eed30b49f4492f9afbdf032c7d2034bc0a955d015d6fd52ec5fdbf1637c9fa14"),
    "features": ("map_features.tga", (3400, 1540), 18, 3, "d6964d2bc92323e607d3c8ef971953f536edbe283b96822fe5e38f5302cca676"),
}


class Hold(ValueError):
    """The fixed candidate has no eligible edit with these inputs."""


def need(condition, reason):
    if not condition:
        raise Hold(reason)


def rgb(code):
    return bytes((code, code, code))


def span(points, margin):
    xs, ys = zip(*points)
    return ((x, y) for y in range(min(ys)-margin, max(ys)+margin+1)
            for x in range(min(xs)-margin, max(xs)+margin+1))


def mask_guard(read):
    for x, sea_y, land_y in SHORE:
        wet, dry = read("regions", x, sea_y), read("regions", x, land_y)
        need(wet == SEA and dry != SEA and dry not in MARKERS,
             f"South-coast land/water bracket disagrees at logical x={x}")
    incident = {(i, j) for x, y in CORE
                for i in range((x-1)//2, x//2+1)
                for j in range((y-1)//2, y//2+1)}
    predicted_host = read("regions", *min(incident))
    need(predicted_host != SEA and predicted_host not in MARKERS, "Core is not ordinary land")
    guarded = tuple(span(incident, 3))
    for x, y in guarded:
        need(read("regions", x, y) == predicted_host,
             f"Sea, marker or region boundary in protected logical halo {(x, y)}")
        need(read("features", x, y) == ZERO, f"Authored feature in protected logical halo {(x, y)}")
    return {"host_bgr_hex": predicted_host.hex(), "guarded_logical_tiles": len(guarded),
            "regional_shore_brackets_passed": len(SHORE)}


def land_codes(read, xy):
    hgt, tga = (read(layer, *xy) for layer in PAIRS)
    primary = FROM_FLOAT.get(hgt, 0)
    need(primary > 0 and tga[0] > 0 and tga == rgb(tga[0]),
         f"Nonpositive or noncanonical HGT/TGA land support at high node {xy}")
    return primary, tga[0]


def connected(points):
    pending = set(points)
    queue = [min(pending)]
    pending.remove(queue[0])
    for x, y in queue:
        for xy in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            if xy in pending:
                pending.remove(xy)
                queue.append(xy)
    return not pending


def design(read):
    masks = mask_guard(read)
    before = {xy: land_codes(read, xy) for xy in set(span(CORE, 2)) | set(FLANKS)}
    ridge_min = [min(before[xy][i] for xy in CORE) for i in range(2)]
    flank_max = [max(before[xy][i] for xy in FLANKS) for i in range(2)]
    need(any(a <= b for a, b in zip(ridge_min, flank_max)), "Both terrain inputs already express the ridge")
    after = {}
    for xy in CORE:
        old = before[xy]
        proposed = max(*old, max(flank_max) + 1)
        need(proposed <= min(old) + 1 and proposed <= 9,
             f"Paired ridge restoration exceeds the one-code low-relief limit at {xy}")
        after[xy] = (proposed, proposed)
    changed = {xy for xy in CORE if before[xy] != after[xy]}
    need(len(changed) >= 2 and CENTRE in changed and connected(changed),
         "No connected relief improvement that includes the logical tile centre")
    worst_pre, worst_post = [0, 0], [0, 0]
    for x, y in changed:
        xy = (x, y)
        for dx, dy in NEIGHBORS:
            neighbor = (x+dx, y+dy)
            for i in range(2):
                old_edge = abs(before[xy][i] - before[neighbor][i])
                new_edge = abs(after[xy][i] - after.get(neighbor, before[neighbor])[i])
                need(new_edge <= max(old_edge, 1), f"Sharper terrain edge {(xy, neighbor)} in {PAIRS[i]}")
                worst_pre[i] = max(worst_pre[i], old_edge)
                worst_post[i] = max(worst_post[i], new_edge)
    need(min(after[xy][0] for xy in CORE) > max(flank_max), "Postimage no longer expresses the ridge")
    edits = {layer: [] for layer in PAIRS}
    for x, y in CORE:
        xy = (x, y)
        for i, layer in enumerate(PAIRS):
            if before[xy][i] == after[xy][i]:
                continue
            old = read(layer, x, y)
            code = after[xy][i]
            new = TABLE[code] if layer == "hgt" else rgb(code)
            edits[layer].append({"raw_bottom_xy": [x, y], "offset": offset(layer, x, y),
                                 "before_hex": old.hex(), "after_hex": new.hex(),
                                 "delta_code": after[xy][i] - before[xy][i]})
    return {
        "mask_screen": masks,
        "flank_nodes_unchanged_raw_bottom": [{"xy": list(xy), "codes_hgt_tga": before[xy]} for xy in FLANKS],
        "core_nodes_raw_bottom": [{"xy": list(xy), "before_codes_hgt_tga": before[xy],
                                   "after_codes_hgt_tga": after[xy]} for xy in CORE],
        "changed_high_nodes_union": sorted(changed),
        "ridge_min_minus_flank_max_codes_before_hgt_tga": [a-b for a, b in zip(ridge_min, flank_max)],
        "ridge_min_minus_flank_max_codes_after_hgt_tga": [
            min(after[xy][i] for xy in CORE)-flank_max[i] for i in range(2)],
        "largest_incident_edge_codes_before_hgt_tga": worst_pre,
        "largest_incident_edge_codes_after_hgt_tga": worst_post,
        "positive_signs_preserved": True,
        "all_four_core_postimage_pairs_exact": True,
        "edits": edits,
    }


def offset(layer, x, y):
    _, (w, h), start, size, _ = INPUTS[layer]
    need(0 <= x < w and 0 <= y < h, "Read leaves native raster frame")
    return start + (y*w+x)*size


def file_pin(body):
    return {"bytes": len(body), "sha256": sha256(body).hexdigest()}


def read_input(root, entry):
    name, (w, h), start, stride, digest = entry
    path = root / name
    info = path.lstat()
    need(stat.S_ISREG(info.st_mode) and not getattr(info, "st_file_attributes", 0) & 0x400
         and info.st_size == start + w*h*stride, f"Wrong file type, link or size: {name}")
    with path.open("rb") as fh:
        body = fh.read()
    need(sha256(body).hexdigest() == digest, f"Exact Alpha 1.0 SHA-256 mismatch: {name}")
    header = struct.pack("<II", w, h) if start == 8 else (
        bytes((0, 0, 2)) + bytes(9) + struct.pack("<HHBB", w, h, 24, 0))
    need(body.startswith(header), f"Unexpected raster format or origin: {name}")
    return body


def replay(body, edits, reverse=False):
    result = bytearray(body)
    end = 0
    for entry in sorted(edits, key=lambda item: item["offset"]):
        a, b = "before_hex", "after_hex"
        if reverse:
            a, b = b, a
        position = entry["offset"]
        old, new = bytes.fromhex(entry[a]), bytes.fromhex(entry[b])
        need(len(old) == len(new) and bool(old) and old != new
             and end <= position <= len(body) - len(old), "Invalid or overlapping edit span")
        end = position + len(old)
        need(body[position:end] == old, f"Stale byte span at {position}")
        result[position:end] = new
    return result


def check_inverse_and_scope(before, after, edits):
    require_end = 0
    for entry in sorted(edits, key=lambda item: item["offset"]):
        position = entry["offset"]
        need(memoryview(before)[require_end:position] == memoryview(after)[require_end:position],
             f"Unlisted byte difference before {position}")
        require_end = position + len(bytes.fromhex(entry["before_hex"]))
    need(memoryview(before)[require_end:] == memoryview(after)[require_end:], "Unlisted trailing byte difference")
    need(replay(after, edits, reverse=True) == before, "Exact inverse failed")


def run(root, profile):
    need(file_pin(profile.read_bytes())["sha256"] == PROFILE_SHA256, "Public terrain profile pin mismatch")
    bodies = {layer: read_input(root, entry) for layer, entry in INPUTS.items()}

    def read(layer, x, y):
        at = offset(layer, x, y)
        return bodies[layer][at:at+INPUTS[layer][3]]

    proposal = design(read)
    outputs = {}
    for layer, edits in proposal["edits"].items():
        result = replay(bodies[layer], edits)
        check_inverse_and_scope(bodies[layer], result, edits)
        outputs[INPUTS[layer][0]] = {"input": file_pin(bodies[layer]), "output": file_pin(result),
                                     "inverse_returns_exact_input": True}
    return {
        "status": "CANDIDATE_DRY_RUN_VERIFIED_ON_PINNED_ALPHA_1_0",
        "plan_only": True, "native": "NOT_RUN",
        "dem_profile_sha256": PROFILE_SHA256,
        "source_only_untouched": {INPUTS[k][0]: file_pin(bodies[k]) for k in ("regions", "features")},
        "paired_outputs": outputs, **proposal,
        "other_height_pairs": "Input differences outside listed spans are preserved, including prior mismatches.",
        "roughness": "No roughness write or compatibility claim. Review compiled terrain and retained roughness on the isolated candidate.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True, help="Authorized isolated A data/world/maps/base; read only")
    args = parser.parse_args()
    profile = Path(__file__).resolve().with_name("DEM-PROFILE.json")
    try:
        receipt = run(args.base, profile)
    except (Hold, OSError) as exc:
        print(json.dumps({"status": "HOLD", "error": str(exc), "wrote_files": False}))
        return 2
    print(json.dumps(receipt, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Read-only Harz terrain shortlist for the pinned installed map inputs."""

import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import struct


FRAME = "USER_CROP_3400x1540_GAME_BOTTOM_LEFT"
BLOCK = (2459, 1124, 2485, 1140)
CORE = (2465, 1130, 2479, 1134)
# Includes the 3x3 incident high nodes per core tile and one extra node around them.
HIGH_WINDOW = (4929, 2259, 4961, 2271)
SCENES = ("imperial_campaign", "Ascendance_Editing")
CAMPAIGNS = Path("data/world/maps/campaign")
BASE = Path("data/world/maps/base")
REGIONS, FEATURES, HGT, TGA = "map_regions.tga", "map_features.tga", "map_heights.hgt", "map_heights.tga"
CROSSWALK = "RUNTIME-REGION-CROSSWALK.json"
PINS = {
    REGIONS: "29a1f6b854112214476d4966e633636e3f7b87b6558736525acfdc4870a2b5a5",
    FEATURES: "d6964d2bc92323e607d3c8ef971953f536edbe283b96822fe5e38f5302cca676",
    HGT: "69c3427ef4538eb7623c54a5a62c723357e8351d102dc2e2539395d518e1c578",
    TGA: "7ccb989aee87553242568b56745fc33a1bec495c4398357d8cdcbc350128bde4",
    "map_ground_types.tga": "2698ef89cda9676f0c9562ecee1f19a74d7fd948365ac5f4091405a39f99f6cd",
    "map_climates.tga": "6d372cb44801ac57ff5160fe8cf81cca13797f445cf821387e475887fa38a68e",
    "map_roughness.tga": "9249f0ac8eceef44592c61e59c42e5b2f3a132659a2f2249a5510106693d9e70",
    "descr_terrain.txt": "12a1399b0fd6dc3fb3934fc9f82ac1ec315683bb0d140bcd9e458ed829386716",
    CROSSWALK: "69ef16814fdf342767b1491993ad8ada3ffa3969adfb718ab5ff6d489daf5abb",
}
SHAPES = {
    REGIONS: (3400, 1540), FEATURES: (3400, 1540),
    HGT: (6801, 3081), TGA: (6801, 3081), "map_ground_types.tga": (6801, 3081),
    "map_climates.tga": (6801, 3081), "map_roughness.tga": (6800, 3080),
}
WINDOWS = {REGIONS: BLOCK, FEATURES: BLOCK, HGT: HIGH_WINDOW, TGA: HIGH_WINDOW}
CLASSES = ("roads", "passes_crossings_and_alternates", "settlement_port_approaches", "river_floodplain")
ROUTE_METHODS = {"REGISTERED_NATIVE_TILE_EXPORT", "REGISTERED_SAME_BUILD_OBSERVATION"}
SCHEMA = "dlva-harz-route-review/1"
DELTA_SCHEMA = "dlva-harz-height-delta/1"
STAGING_BASELINE = "8854a202a38c710904e1ddd79a5a530b8ef3c671"
CORE_HOSTS = {196, 702, 890}
BLACK, WHITE, SEA, BLUE = map(bytes.fromhex, ("000000", "ffffff", "e98c29", "ff0000"))
RIVER = {(2484, y) for y in range(1135, 1141)} | {(2485, 1135)}
TOWN = (2472, 1127)
ANCHORS = {"Tulisurgium #890": TOWN, "east river south": (2484, 1135), "east river north": (2484, 1140)}
ARCHIVE_REGION_WINDOW = "d8b9ff024d9a75b67bb9901b4b685ee4a40bb78b6e2d0103adc8c0edc3a39b67"
FEATURE_WINDOW = "14dd54201e7c4600de2ef89f90d7f519d7d868f28ce0e0ec240609040f7f5064"
XY = re.compile(r"\bx\s+(-?\d+)\s*,\s*y\s+(-?\d+)\b")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) and value != "0" * 64


def cells(bounds):
    x0, y0, x1, y1 = bounds
    return {(x, y) for y in range(y0, y1+1) for x in range(x0, x1+1)}


def around(point, radius):
    x, y = point
    return cells((x-radius, y-radius, x+radius, y+radius))


def row_major(points):
    return sorted(points, key=lambda xy: (xy[1], xy[0]))


def no_duplicate_fields(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "Duplicate JSON field")
    return result


def verified_body(path, expected, limit=4 * 1024 * 1024):
    require(path.is_file() and not path.is_symlink(), f"Missing regular file {path.name}")
    with path.open("rb") as f:
        raw = f.read(limit + 1)
    require(len(raw) <= limit and digest(expected) and sha256(raw).hexdigest() == expected,
            f"Size or SHA-256 differs: {path.name}")
    return raw


def layer_layout(name):
    shape = SHAPES.get(name)
    if not shape:
        return b"", 245, 0
    w, h = shape
    stride = 4 if name == HGT else 3
    header = (struct.pack("<II", w, h) if name == HGT else
              bytes((0, 0, 2)) + bytes(9) + struct.pack("<HHBB", w, h, 24, 0))
    return header, len(header) + w*h*stride, stride


def read_layer(path, expected, *, window=None):
    name = path.name
    require(path.is_file() and not path.is_symlink(), f"Missing regular layer {name}")
    header, size, stride = layer_layout(name)
    raster = {}
    with path.open("rb") as f:
        before = os.fstat(f.fileno())
        require(before.st_size == size and f.read(len(header)) == header, f"Size, dimensions or origin differs: {name}")
        hasher = sha256(header)
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            hasher.update(chunk)
        require(hasher.hexdigest() == expected, f"SHA-256 differs: {name}")
        sample_window = window if window is not None else WINDOWS.get(name)
        if sample_window is not None:
            w, h = SHAPES[name]
            x0, y0, x1, y1 = sample_window
            require(0 <= x0 <= x1 < w and 0 <= y0 <= y1 < h, f"Window is outside {name}")
            for y in range(y0, y1+1):
                f.seek(len(header) + stride * (w*y + x0))
                span = f.read(stride * (x1-x0+1))
                require(len(span) == stride * (x1-x0+1), f"Incomplete sampled window: {name}")
                for x in range(x0, x1+1):
                    i = stride * (x - x0)
                    raster[x, y] = span[i:i+stride]
        after = os.fstat(f.fileno())
        require((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns),
                f"Layer changed during read: {name}")
    return raster


def expand(runs, expected, label):
    require(type(runs) is list and len(runs) <= len(expected), f"Malformed runs: {label}")
    points = set()
    for run in runs:
        require(type(run) is list and len(run) == 3 and all(type(v) is int for v in run),
                f"Malformed inclusive [y,x0,x1] run: {label}")
        y, x0, x1 = run
        require(BLOCK[1] <= y <= BLOCK[3] and BLOCK[0] <= x0 <= x1 <= BLOCK[2],
                f"Run outside Harz coverage: {label}")
        segment = {(x, y) for x in range(x0, x1+1)}
        require(not points & segment, f"Duplicate or overlapping run: {label}")
        points.update(segment)
    return points


def review_exclusions(review):
    require(review["schema"] == SCHEMA and review["frame"] == FRAME
            and review["bounds"] == list(BLOCK) and review["input_sha256"] == PINS,
            "Route review references another extent, frame or installed input set")
    require(review["basis"] == "SAME_BUILD_COORDINATE_REGISTERED_ROUTE_OBSERVATION"
            and review["movement_scene"] == "imperial_campaign"
            and all(digest(review[k]) for k in ("engine_sha256", "map_rwm_sha256")),
            "Registered imperial route observation with engine and cache identity is required")
    scene_hashes = review["scene_sha256"]
    require(set(scene_hashes) == set(SCENES) and all(digest(v) for v in scene_hashes.values()),
            "Exactly both 1180 scene file hashes are required")
    require(review["anchors"] == {k: list(v) for k, v in ANCHORS.items()},
            "Route observation coordinate anchors disagree")
    groups = review["groups"]
    require(set(groups) == set(CLASSES), "Required route evidence classes are incomplete or unexpected")
    expected = cells(BLOCK)
    exclusions = {}
    for name in CLASSES:
        group = groups[name]
        require(digest(group["observation_sha256"]), f"Missing observation digest: {name}")
        allowed = ROUTE_METHODS | ({"REGISTERED_HYDROLOGY_REVIEW"} if name == "river_floodplain" else set())
        require(group["method"] in allowed and type(group["method_detail"]) is str
                and group["method_detail"].strip(), f"Missing or unsupported observation method: {name}")
        require(type(group["unknown"]) is list and not group["unknown"], f"Ambiguous path or coverage: {name}")
        blocked = expand(group["exclude"], expected, name + " exclusions")
        clear = expand(group["clear"], expected, name + " clear")
        require(not blocked & clear, f"Contradictory clear and exclusion coverage: {name}")
        require(blocked | clear == expected, f"Incomplete tile coverage: {name}")
        require(blocked or (type(group.get("none_observed_reason")) is str
                            and group["none_observed_reason"].strip()),
                f"Empty exclusions need an observation-backed reason: {name}")
        exclusions[name] = blocked
    return exclusions


def scene_geometry(body, name):
    lines = [line.partition(";")[0].strip() for line in body.decode("cp1252").splitlines()]
    require([line.split() for line in lines if line.startswith("campaign ")] == [["campaign", name]]
            and [line.split() for line in lines if line.startswith("start_date ")] == [["start_date", "1180", "summer"]],
            f"Exact Summer 1180 scene required: {name}")
    require(sum(line.split() == ["region", "Tulisurgium_Province"] for line in lines) == 1,
            f"Tulisurgium scene join missing or duplicated: {name}")
    footprint = set()
    for line in lines:
        fields = line.split(maxsplit=1)
        if not fields or fields[0] not in ("character", "fort", "watchtower", "resource"):
            continue
        if fields[0] == "resource":
            match = re.fullmatch(r"resource\s+[^,]+,\s*(-?\d+),\s*(-?\d+)\s*", line)
        else:
            match = XY.search(line)
        require(match is not None, f"Unparsed placed record in {name}: {fields[0]}")
        point = tuple(map(int, match.groups()))
        if point in BLOCK_CELLS:
            footprint.add(point)
    return footprint


BLOCK_CELLS = cells(BLOCK)


def crosswalk_geometry(raw):
    rows = json.loads(raw, object_pairs_hook=no_duplicate_fields)
    require(type(rows) is list and all(type(row) is dict for row in rows), "Malformed runtime crosswalk")
    colors, markers, ids = {}, {}, set()
    for row in rows:
        if row["active"] is not True:
            continue
        idx = row["index"]
        require(type(idx) is int and idx not in ids, "Duplicate or invalid active region ID")
        ids.add(idx)
        color = bytes(reversed(row["rgb"]))
        require(len(color) == 3 and color not in colors and color not in (BLACK, WHITE, SEA),
                "Duplicate or reserved active region color")
        colors[color] = idx
        for marker, coords in ((BLACK, [row.get("city_game_xy")]), (WHITE, row["ports_game_xy"])):
            for xy in coords:
                if xy is None:
                    continue
                require(type(xy) is list and len(xy) == 2 and all(type(v) is int for v in xy),
                        "Malformed crosswalk marker")
                point = tuple(xy)
                if point in BLOCK_CELLS:
                    require(row["current_coordinate_frame"] == FRAME and point not in markers,
                            "Ambiguous crosswalk marker or frame")
                    markers[point] = (marker, idx, row["region"])
    return colors, markers


def crop_digest(raster):
    return sha256(b"".join(raster[xy] for xy in row_major(raster))).hexdigest()


def screen(samples, colors, markers, placed, exclusions):
    regions, features = samples[REGIONS], samples[FEATURES]
    require(set(regions) == set(features) == BLOCK_CELLS, "Incomplete region or feature window")
    require(crop_digest(regions) == ARCHIVE_REGION_WINDOW, "Live region window differs from reviewed Harz footprint")
    require(crop_digest(features) == FEATURE_WINDOW, "Live Harz feature window differs")
    require(markers.get(TOWN) == (BLACK, 890, "Tulisurgium_Province"), "Tulisurgium marker join differs")
    require({p: word for p, word in regions.items() if word in (BLACK, WHITE)} ==
            {p: v[0] for p, v in markers.items()}, "Region pixels disagree with crosswalk markers")
    require(all(word in colors or word in (BLACK, WHITE, SEA) for word in regions.values()),
            "Unclassified region color in Harz")
    require({p for p, word in features.items() if word != BLACK} == RIVER
            and all(features[p] == BLUE for p in RIVER), "Known east-river footprint differs")
    fixed = set(markers) | placed | RIVER | {p for p, rgb in regions.items() if rgb == SEA}
    eligible, blocked = [], []
    for point in row_major(cells(CORE)):
        x, y = point
        color = regions[point]
        two_tile = around(point, 2)
        reasons = [name for name in CLASSES if two_tile & exclusions[name]]
        if two_tile & fixed:
            reasons.append("town_port_river_water_or_placed_record_buffer")
        if colors.get(color) not in CORE_HOSTS or any(regions[p] != color for p in around(point, 1)):
            reasons.append("ordinary_land_and_same_host_halo")
        support = cells((2*x-1, 2*y-1, 2*x+3, 2*y+3))
        hgt = [struct.unpack("<f", samples[HGT][p])[0] for p in support]
        if (not all(math.isfinite(v) and v > 0 for v in hgt)
                or not all(b[0] == b[1] == b[2] > 0 for b in (samples[TGA][p] for p in support))):
            reasons.append("positive_height_support_in_both_layers")
        if reasons:
            blocked.append({"xy": list(point), "reasons": reasons})
        else:
            eligible.append(list(point))
    return eligible, blocked


def delta_words(layer, entries):
    header, _, stride = layer_layout(layer)
    w, h = SHAPES[layer]
    require(type(entries) is list and 0 < len(entries) <= len(cells(HIGH_WINDOW)),
            f"Empty or oversized Harz delta: {layer}")
    edits = {}
    for entry in entries:
        require(type(entry) is dict and set(entry) == {"raw_xy", "before_hex", "after_hex"},
                f"Expected one edit per complete high node: {layer}")
        xy = entry["raw_xy"]
        require(type(xy) is list and len(xy) == 2 and all(type(v) is int for v in xy),
                f"Expected bottom-left integer high-node XY: {layer}")
        x, y = xy
        require(0 <= x < w and 0 <= y < h, f"High node is outside {layer}: {xy}")
        offset = len(header) + stride * (w*y + x)
        require(offset not in edits, f"Duplicate high node: {layer} {xy}")
        words = (entry["before_hex"], entry["after_hex"])
        require(all(isinstance(word, str) and re.fullmatch(r"[0-9a-f]+", word)
                    and len(word) == 2*stride for word in words) and words[0] != words[1],
                f"Expected distinct complete encoded words: {layer} {xy}")
        edits[offset] = (tuple(xy), *(bytes.fromhex(word) for word in words))
    return edits


def verify_delta_postimage(path, postimage, edits, *, sample_offsets=()):
    layer = path.name
    header, size, stride = layer_layout(layer)
    require(path.is_file() and not path.is_symlink(), f"Missing regular layer {layer}")
    require(digest(postimage), f"Expected exact candidate postimage SHA-256: {layer}")
    before, after = sha256(header), sha256(header)
    wanted = set(sample_offsets)
    samples = {}
    with path.open("rb") as f:
        require(os.fstat(f.fileno()).st_size == size and f.read(len(header)) == header,
                f"Size, dimensions or origin differs: {layer}")
        # Sample from the same byte stream used for both hashes.
        for offset in (*sorted(edits.keys() | wanted), size):
            while f.tell() < offset:
                count = min(offset - f.tell(), 1024 * 1024)
                raw = f.read(count)
                require(len(raw) == count, f"Incomplete base layer: {layer}")
                before.update(raw)
                after.update(raw)
            if offset != size:
                raw = f.read(stride)
                require(len(raw) == stride, f"Incomplete base word: {layer}")
                revised = raw
                if offset in edits:
                    xy, old, revised = edits[offset]
                    require(raw == old, f"Preimage word differs: {layer} {xy}")
                if offset in wanted:
                    samples[offset] = raw
                before.update(raw)
                after.update(revised)
        require(not f.read(1), f"Trailing bytes in base layer: {layer}")
    require(before.hexdigest() == PINS[layer], f"Delta base SHA-256 differs: {layer}")
    require(after.hexdigest() == postimage, f"Delta postimage SHA-256 differs: {layer}")
    return samples


def hgt_neighbor_steps(path, postimage, edits):
    """Measure absolute encoded height steps on the eight-neighbor delta halo."""
    w, h = SHAPES[HGT]
    header, _, stride = layer_layout(HGT)
    replacements = {xy: new for xy, _, new in edits.values()}
    edges = set()
    for x, y in replacements:
        for a in range(max(0, x-1), min(w, x+2)):
            for b in range(max(0, y-1), min(h, y+2)):
                if (a, b) != (x, y):
                    edges.add(tuple(sorted(((x, y), (a, b)))))
    points = set(replacements)
    points.update(point for edge in edges for point in edge)
    offsets = {xy: len(header) + stride*(w*xy[1] + xy[0]) for xy in points}
    words = verify_delta_postimage(path, postimage, edits, sample_offsets=offsets.values())
    heights = {}
    for xy in row_major(points):
        word = words[offsets[xy]]
        values = struct.unpack("<f", word)[0], struct.unpack("<f", replacements.get(xy, word))[0]
        require(all(map(math.isfinite, values)), f"Non-finite HGT height in delta or halo: {xy}")
        heights[xy] = values
    steps = {}
    for edge in sorted(edges):
        first, second = edge
        steps[edge] = tuple(abs(a-b) for a, b in zip(heights[first], heights[second]))

    def maximum(metric):
        edge = max(steps, key=lambda pair: metric(*steps[pair]))
        return {"value": metric(*steps[edge]), "edge_raw_xy": [list(xy) for xy in edge]}

    return {"units": "absolute_hgt_height_difference", "neighborhood": "eight_connected",
            "edge_count": len(steps), "halo_node_count": len(points) - len(replacements),
            "raster_boundary_clipped": any(x in (0, w-1) or y in (0, h-1) for x, y in replacements),
            "max_before": maximum(lambda before, after: before),
            "max_after": maximum(lambda before, after: after),
            "max_after_minus_before": maximum(lambda before, after: after-before)}


def incident_tiles(x, y):
    """All logical tiles whose 3×3 high-node support contains this raw node."""
    return cells(((x-1)//2, (y-1)//2, x//2, y//2))


def check_height_delta(root, proposal, review_pin, eligible, blocked):
    require(proposal["schema"] == DELTA_SCHEMA and proposal["frame"] == FRAME
            and proposal["staging_commit"] == STAGING_BASELINE
            and proposal["review_sha256"] == review_pin,
            "Height delta references another schema, frame, staging commit or route review")
    layers = proposal["layers"]
    require(type(layers) is dict and layers and layers.keys() <= {HGT, TGA},
            "Specify a sparse HGT or height TGA delta, or both")
    eligible = {tuple(xy) for xy in eligible}
    blocked = {tuple(row["xy"]): row["reasons"] for row in blocked}
    conflicts, checked_layers = [], {}
    for layer, spec in sorted(layers.items()):
        require(spec["before_sha256"] == PINS[layer], f"Wrong declared delta preimage: {layer}")
        edits = delta_words(layer, spec["changes"])
        path = root / BASE / layer
        checked_layers[layer] = {"changed_nodes": len(edits), "before_sha256": PINS[layer],
                                 "after_sha256": spec["after_sha256"]}
        if layer == HGT:
            checked_layers[layer]["neighbor_steps"] = hgt_neighbor_steps(path, spec["after_sha256"], edits)
        else:
            verify_delta_postimage(path, spec["after_sha256"], edits)
        for xy, _, _ in (edits[offset] for offset in sorted(edits)):
            collisions = [{"xy": list(tile), "reasons": blocked.get(tile, ["outside_reviewed_core"])}
                          for tile in row_major(incident_tiles(*xy) - eligible)]
            if collisions:
                conflicts.append({"layer": layer, "raw_xy": list(xy), "tiles": collisions})
    return {"status": "HOLD_PROTECTED_HEIGHT_DELTA" if conflicts else "CLEAR_OF_REVIEWED_FOOTPRINTS",
            "layers": checked_layers, "conflicts": conflicts,
            "post_edit_height_and_slope": "NOT_CHECKED", "native_pathfinding": "NOT_RUN"}


def preflight(root, crosswalk, receipt, receipt_pin, delta=None, delta_pin=None):
    if delta is not None or delta_pin is not None:
        require(delta is not None and digest(delta_pin), "Supply the height delta and its verified SHA-256")
    review = json.loads(verified_body(receipt, receipt_pin), object_pairs_hook=no_duplicate_fields)
    exclusions = review_exclusions(review)
    placed = set()
    for name in SCENES:
        folder = root / CAMPAIGNS / name
        for layer in PINS.keys() - {CROSSWALK}:
            require(not (folder / layer).exists(), f"Competing campaign provider: {name}/{layer}")
        placed.update(scene_geometry(verified_body(folder / "descr_strat.txt", review["scene_sha256"][name]), name))
    colors, markers = crosswalk_geometry(verified_body(crosswalk, PINS[CROSSWALK]))
    samples = {}
    for name, expected in PINS.items():
        if name != CROSSWALK:
            samples[name] = read_layer(root / BASE / name, expected)
    eligible, blocked = screen(samples, colors, markers, placed, exclusions)
    result = {"status": "ELIGIBLE_FOR_OFFLINE_REVIEW" if eligible else "HOLD_NO_ELIGIBLE_CELLS",
            "bounds": list(BLOCK), "core": list(CORE), "eligible_count": len(eligible),
            "eligible_logical_xy": eligible, "blocked": blocked, "verified_input_sha256": PINS,
            "review_sha256": receipt_pin, "movement_scene": review["movement_scene"],
            "observed_engine_sha256": review["engine_sha256"], "observed_map_rwm_sha256": review["map_rwm_sha256"],
            "writes": 0, "native": "NOT_RUN"}
    if delta is not None:
        proposal = json.loads(verified_body(delta, delta_pin, limit=256 * 1024),
                              object_pairs_hook=no_duplicate_fields)
        result["height_delta"] = check_height_delta(root, proposal, receipt_pin, eligible, blocked)
        result["height_delta"]["proposal_sha256"] = delta_pin
        result["status"] = result["height_delta"]["status"]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mod-root", required=True, type=Path)
    parser.add_argument("--runtime-crosswalk", required=True, type=Path)
    parser.add_argument("--review", type=Path)
    parser.add_argument("--review-sha256")
    parser.add_argument("--height-delta", type=Path)
    parser.add_argument("--height-delta-sha256")
    args = parser.parse_args()
    try:
        require(args.review is not None and digest(args.review_sha256), "Supply a route review and its verified SHA-256")
        result = preflight(args.mod_root, args.runtime_crosswalk, args.review, args.review_sha256,
                           args.height_delta, args.height_delta_sha256)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, struct.error, IndexError) as exc:
        result = {"status": "HOLD", "reason": str(exc), "eligible_count": 0,
                  "eligible_logical_xy": [], "writes": 0, "native": "NOT_RUN"}
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0 if result["status"] in ("ELIGIBLE_FOR_OFFLINE_REVIEW", "CLEAR_OF_REVIEWED_FOOTPRINTS") else 2


if __name__ == "__main__":
    raise SystemExit(main())

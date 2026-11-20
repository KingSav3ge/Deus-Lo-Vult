"""Replay the public DEM footprint and conditional frame; reads files only."""

import argparse
from functools import cache
from hashlib import sha256
import json
import math
from pathlib import Path
import struct

from PIL import Image
from pyproj import CRS, Transformer


HERE = Path(__file__).resolve().parent


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def load(path, expected=None):
    body = path.read_bytes()
    if expected:
        require(sha256(body).hexdigest() == expected, f"Digest mismatch: {path.name}")
    return json.loads(body)


def frame_mapper(projection, crop):
    origin_x, origin_y = projection["projected_top_left_edge"]
    step = projection["metres_per_projected_pixel"] / 2 * (20 / 17)
    x_offset, bottom_offset = crop["crop_native_bottom_offset"]
    top_offset = crop["crop_physical_IMAGE_offset"][1]
    last_row = crop["height"] - 1
    crs = CRS.from_proj4(projection["proj_string"])
    forward = Transformer.from_crs(4326, crs, always_xy=True)
    inverse = Transformer.from_crs(crs, 4326, always_xy=True)
    swiss = Transformer.from_crs(4326, 2056, always_xy=True)

    def to_raw(lon, lat):
        east, north = forward.transform(lon, lat)
        return ((east - origin_x) / step - x_offset,
                last_row + top_offset - (origin_y - north) / step)

    def to_swiss(x, y):
        ll = inverse.transform(origin_x + step * (x + x_offset),
                               origin_y - step * (last_row + top_offset - y))
        return swiss.transform(*ll)

    return to_raw, to_swiss, (x_offset, bottom_offset), last_row, step


def tile_reader(rows, tile_roots):
    data = {}
    for row in rows:
        key = tuple(row["key_LV95_km"])
        name = f"{row['item']}_2m.tif"
        path = next((root / name for root in tile_roots if (root / name).is_file()), None)
        require(path is not None, f"Missing pinned tile: {name}")
        raw = path.read_bytes()
        digest = sha256(raw).hexdigest()
        require((len(raw), digest, "1220" + digest) ==
                (row["bytes"], row["sha256"], row["provider_multihash"]),
                f"Tile pin mismatch: {name}")
        with Image.open(path) as im:
            e, n = key
            geokeys = im.tag_v2[34735]
            require(im.size == (500, 500) and im.mode == "F"
                    and im.tag_v2[33550] == (2., 2., 0.)
                    and im.tag_v2[33922] == (0., 0., 0., 1000.*e, 1000.*(n+1), 0.)
                    and any(tuple(geokeys[i:i+4]) == (1025, 0, 1, 1)
                            for i in range(4, len(geokeys), 4)),
                    f"Unexpected DEM tile geometry: {name}")
            data[key] = im.copy()

    @cache
    def tap(x, y):
        e, n = x // 1000, y // 1000
        col, row = (x - 1000*e - 1)//2, (1000*(n+1) - y - 1)//2
        value = data[e, n].getpixel((col, row))
        require(math.isfinite(value) and 0 < value < 5000, "Invalid DEM tap")
        return value

    return tap


def bilinear(easting, northing, tap):
    x = int(2 * math.floor((easting - 1)/2) + 1)
    y = int(2 * math.floor((northing - 1)/2) + 1)
    u, v = (easting - x)/2, (northing - y)/2
    taps = (tap(x, y), tap(x+2, y), tap(x, y+2), tap(x+2, y+2))
    weights = ((1-u)*(1-v), u*(1-v), (1-u)*v, u*v)
    return math.fsum(value * weight for value, weight in zip(taps, weights))


def summarize(samples):
    ordered = sorted(samples)

    def percentile(p):
        t = (len(ordered) - 1) * p
        i = math.floor(t)
        return (1-t+i)*ordered[i] + (t-i)*ordered[math.ceil(t)]

    stats = {"min": ordered[0], "p10": percentile(.1), "p50": percentile(.5),
             "p90": percentile(.9), "max": ordered[-1], "mean": math.fsum(samples)/len(samples)}
    return {key: round(value, 4) for key, value in stats.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--projection", type=Path, required=True)
    parser.add_argument("--crop", type=Path, required=True)
    parser.add_argument("--tiles", type=Path, action="append", required=True)
    args = parser.parse_args()
    closure = load(HERE / "MSI-READBACK.json")
    evidence = closure["derived_evidence"]
    frame = load(HERE / "FRAME-CONTROLS.json", evidence["FRAME-CONTROLS.json"]["sha256"])
    dem = load(HERE / "DEM-FOOTPRINT.json", evidence["DEM-FOOTPRINT.json"]["sha256"])
    projection = load(args.projection, frame["inputs"]["projection_sha256"])
    crop = load(args.crop, frame["inputs"]["crop_reference_sha256"])
    to_raw, to_swiss, (dx, dy), last_row, step = frame_mapper(projection, crop)
    require(step == dem["projected_step_m"], "Projection step mismatch")
    for item in [frame["sion_model_self_check"], *frame["delta"]]:
        raw = to_raw(*item["wgs84_lon_lat"])
        require(math.dist(raw, item["a_continuous_raw_bottom"]) < 1e-9, "Frame coordinate mismatch")
        x, y = map(round, raw)
        require([x+dx, y+dy] == item["r12_nearest_raw_bottom"]
                and [x, last_row-y] == item["a_nearest_image_top"], "Orientation or crop mismatch")
    receiver = closure["local_readback"]
    centre = struct.unpack("<f", bytes.fromhex(receiver["centre_hgt_le_float32_hex"]))[0]
    require(centre == receiver["centre_encoded_value"], "Attested centre word mismatch")

    tap = tile_reader(dem["tile_pins"], args.tiles)
    count = 0
    for rows in dem["footprints"].values():
        for row in rows:
            cx, cy = row["centre_A_continuous_raw_xy"]
            n = row["midpoints_per_axis"]
            grid = [to_swiss(cx+(j+.5)/n-.5, cy+(i+.5)/n-.5)
                    for i in range(n) for j in range(n)]
            samples = [bilinear(*point, tap) for point in grid]
            audit_samples = [[round(x,6), round(y,6), round(h,8)]
                             for (x,y), h in zip(grid, samples)]
            body = json.dumps(audit_samples, separators=(",", ":")).encode()
            require(n*n == row["samples"] and summarize(samples) == row["elevations_m_LN02"],
                    "Footprint statistics mismatch")
            require(sha256(body).hexdigest() == row["sample_list_json_sha256"],
                    "Footprint sample digest mismatch")
            count += 1
    require(tap.cache_info().currsize == dem["unique_2m_taps_read"], "Unexpected tap count")
    print(f"PASS: {len(dem['tile_pins'])} tile pins, {count} footprint summaries and digests, "
          f"{tap.cache_info().currsize} distinct DEM taps, three frame controls, attested centre word")


if __name__ == "__main__":
    main()

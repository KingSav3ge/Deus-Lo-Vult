#!/usr/bin/env python3
"""Verify optional Etna/Eryri ledgers; emit three files only to a new directory.

Uses the standard library and the pinned observed1180 physical source. This is
an optional component, not a runnable mod, installer, native test or replacement
for the observed profile. Default execution is read-only. No fetch or launch.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import struct
import sys
from uuid import uuid4

RECIPE = Path(__file__).resolve().parents[1] / "profiles/1180-observed/components/terrain-details-v1.json"
RECIPE_SHA256 = "bdf11b0ef201fd395122da29e0fd2ebd4bdbb743f0db7056924e616d55c698ca"
BASE = "data/world/maps/base/"
HGT, HEIGHT, ROUGH = (BASE + n for n in ("map_heights.hgt", "map_heights.tga", "map_roughness.tga"))
FEATURE, TERRAIN, REGIONS = (BASE + n for n in ("map_features.tga", "descr_terrain.txt", "map_regions.tga"))
CROSSWALK = "RUNTIME-REGION-CROSSWALK.json"
OUTPUTS = (HGT, HEIGHT, ROUGH)
W, H, RW, RH, LW, LH = 6801, 3081, 6800, 3080, 3400, 1540
REPARSE = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)


class Refusal(ValueError):
    pass


def need(value, message):
    if not value:
        raise Refusal(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def unique(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, "Duplicate JSON key: " + key)
        result[key] = value
    return result


def decode(raw):
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique,
                      parse_constant=lambda x: (_ for _ in ()).throw(Refusal("Nonfinite JSON: " + x)))


def plain(path):
    for node in reversed((path, *path.parents)):
        try:
            info = node.lstat()
        except FileNotFoundError:
            continue
        need(not node.is_symlink() and not getattr(info, "st_file_attributes", 0) & REPARSE,
             "Symlink/reparse path is outside this component: " + str(node))


def safe_child(root, name):
    need(type(name) is str and name and "\\" not in name and ":" not in name
         and all(p and p not in (".", "..") and not p.endswith((" ", ".")) for p in name.split("/"))
         and not name.startswith("/"), "Unsafe component path")
    result = root.joinpath(*name.split("/"))
    plain(result)
    return result


def read_exact(root, name, expected):
    path = safe_child(root, name)
    need(path.is_file(), "Missing ordinary input: " + name)
    with path.open("rb") as stream:
        before = os.fstat(stream.fileno())
        need(before.st_size == expected["bytes"], "Input length differs: " + name)
        raw = stream.read(expected["bytes"] + 1)
        after = os.fstat(stream.fileno())
    need((before.st_size, before.st_mtime_ns, before.st_ino) ==
         (after.st_size, after.st_mtime_ns, after.st_ino), "Input changed during read: " + name)
    need(len(raw) == expected["bytes"] and sha(raw) == expected["sha256"], "Input identity differs: " + name)
    return raw


def load_recipe():
    plain(RECIPE.absolute())
    raw = RECIPE.read_bytes()
    need(sha(raw) == RECIPE_SHA256, "Bundled terrain recipe identity differs")
    result = decode(raw)
    validate_recipe(result)
    return result


def validate_recipe(recipe):
    need(recipe.get("schema") == "dlva-1180-terrain-components/1"
         and recipe.get("scope") == "optional_three_file_component_not_runnable_mod"
         and recipe.get("native_test") == "UNRUN", "Wrong component scope/schema")
    need(recipe.get("observed_manifest_sha256") == "47dbd282efcd2c62ec917c427b9d37cc37c41f339f73286c02a427efdf5db080",
         "Wrong observed profile")
    need(set(recipe["components"]) == {"etna", "eryri"}
         and set(recipe["inputs"]) == {HGT, HEIGHT, ROUGH, FEATURE, TERRAIN}, "Wrong component/input set")
    need(recipe["frame"]["logical"] == [LW, LH] and recipe["frame"]["height"] == [W, H]
         and recipe["frame"]["roughness"] == [RW, RH], "Wrong coordinate frame")
    used = {name: set() for name in OUTPUTS}
    for label, component in recipe["components"].items():
        need(set(component["edits"]) == set(OUTPUTS), "Wrong output set")
        counts = (42, 122) if label == "etna" else (65, 198)
        need(component["height_nodes"] == counts[0] and component["roughness_samples"] == counts[1], "Wrong component counts")
        need(component["water_roughness_policy"] == ("zero_within_relief_support" if label == "etna" else "preserve"), "Wrong water roughness policy")
        for name, edits in component["edits"].items():
            need(len(edits) == counts[name == ROUGH], "Incomplete ledger")
            width, height, unit, start = (W, H, 4, 8) if name == HGT else ((W, H, 3, 18) if name == HEIGHT else (RW, RH, 3, 18))
            prior = -1
            for row in edits:
                need(set(row) == {"offset", "image_xy", "before_hex", "after_hex"}, "Unexpected ledger fields")
                x, y = row["image_xy"]
                need(type(x) is int and type(y) is int and 0 <= x < width and 0 <= y < height,
                     "Out-of-frame ledger point")
                offset = start + unit * ((height - 1 - y) * width + x)
                need(type(row["offset"]) is int and row["offset"] == offset and offset > prior,
                     "Unordered or wrong native offset")
                prior = offset
                for field in ("before_hex", "after_hex"):
                    need(type(row[field]) is str and re.fullmatch("[0-9a-f]{" + str(unit * 2) + "}", row[field]),
                         "Wrong byte span")
                need(row["before_hex"] != row["after_hex"], "No-op edit")
                span = set(range(offset, offset + unit))
                need(not used[name] & span, "Overlapping component spans")
                used[name] |= span
        hg = {tuple(e["image_xy"]) for e in component["edits"][HGT]}
        need(hg == {tuple(e["image_xy"]) for e in component["edits"][HEIGHT]}, "Unpaired height coordinates")


def selected_names(components):
    need(type(components) in (list, tuple) and components and len(set(components)) == len(components)
         and set(components) <= {"etna", "eryri"}, "Select each supported component once")
    return tuple(name for name in ("etna", "eryri") if name in components)


def patch_bytes(raw, edits):
    result = bytearray(raw)
    used = set()
    for edit in edits:
        offset = edit["offset"]
        before, after = bytes.fromhex(edit["before_hex"]), bytes.fromhex(edit["after_hex"])
        span = set(range(offset, offset + len(before)))
        need(len(before) == len(after) and before and not used & span
             and offset >= 0 and offset + len(before) <= len(raw), "Invalid/overlapping byte span")
        need(raw[offset:offset + len(before)] == before, "Stale or repeated ledger preimage")
        result[offset:offset + len(before)] = after
        used |= span
    inverse = bytearray(result)
    for edit in edits:
        before = bytes.fromhex(edit["before_hex"])
        inverse[edit["offset"]:edit["offset"] + len(before)] = before
    need(bytes(inverse) == raw, "Exact whole-file inverse failed")
    return bytes(result)


def tga(raw, width, height):
    need(len(raw) == 18 + 3 * width * height and raw[:12] == bytes([0, 0, 2]) + bytes(9)
         and struct.unpack_from("<HHBB", raw, 12) == (width, height, 24, 0),
         "Unsupported TGA dimensions/encoding/origin")


def hval(raw, x, y):
    need(0 <= x < W and 0 <= y < H, "Height support leaves frame")
    return struct.unpack_from("<f", raw, 8 + 4 * ((H - 1 - y) * W + x))[0]


def pixel(raw, width, height, x, y):
    need(0 <= x < width and 0 <= y < height, "Pixel support leaves frame")
    offset = 18 + 3 * ((height - 1 - y) * width + x)
    return raw[offset:offset + 3]


def full_pair_check(hgt, height):
    need(len(hgt) == 8 + 4 * W * H and struct.unpack_from("<II", hgt) == (W, H), "Wrong HGT frame")
    tga(height, W, H)
    land = [struct.unpack("<f", struct.pack("<f", x * 9511.272 / 255))[0] for x in range(256)]
    sea = [struct.unpack("<f", struct.pack("<f", -3122.256 * (255 - x) / 255))[0] for x in range(256)]
    for (b, g, r), (value,) in zip(struct.iter_unpack("BBB", memoryview(height)[18:]), struct.iter_unpack("<f", memoryview(hgt)[8:])):
        need(value == (land[r] if r > 0 else sea[b]), "Native height-pair mismatch")
    return W * H


def marker_guard(rows):
    need(type(rows) is list and len(rows) == 1879, "Wrong crosswalk set")
    guard, towns, ports = set(), 0, 0
    for row in rows:
        if not row["active"]:
            continue
        city = row.get("city_game_xy")
        points = ([city] if city else []) + row.get("ports_game_xy", [])
        towns += bool(city)
        ports += len(row.get("ports_game_xy", []))
        for x, y in points:
            need(type(x) is int and type(y) is int and 0 <= x < LW and 0 <= y < LH, "Invalid current marker")
            px, py = 2 * x + 1, 2 * (LH - 1 - y) + 1
            guard.update((px + dx, py + dy) for dx in range(-2, 3) for dy in range(-2, 3))
    need((towns, ports) == (1677, 570), "Current marker set changed")
    return guard, towns + ports


def recompute_roughness(old, new, rough, component_changes, guard):
    cache = {}
    def scalar(x, y, after):
        key = (x, y, after)
        if key not in cache:
            source = new if after else old
            values = [hval(source, 2 * (x + dx) + 1, 2 * (y + dy) + 1)
                      for dx in range(-2, 3) for dy in range(-2, 3)]
            values = [v for v in values if v > 0]
            cache[key] = min(47., (max(values) - min(values)) / 40) if hval(source, 2*x+1, 2*y+1) > 0 else 0.
        return cache[key]
    domains = {}
    for label, changed in component_changes.items():
        centers = {(x // 2, y // 2) for x, y in changed if x % 2 and y % 2}
        support = {(x + dx, y + dy) for x, y in centers for dx in range(-2, 3) for dy in range(-2, 3)}
        delta = {p for p in support if scalar(*p, True) != scalar(*p, False)}
        domains[label] = {(2*x+dx, 2*y+dy) for x, y in delta for dx in range(-1, 3) for dy in range(-1, 3)}
    rr = set().union(*domains.values())
    expected = {}
    for x, y in rr:
        need(0 <= x < RW and 0 <= y < RH, "Roughness support leaves frame")
        if (x, y) in guard:
            continue
        wet = hval(new, 2*(x//2)+1, 2*(y//2)+1) <= 0
        if wet and (x, y) not in domains.get("etna", set()):
            continue
        u, v = x/2-.25, y/2-.25
        ix, iy, fx, fy = math.floor(u), math.floor(v), u-math.floor(u), v-math.floor(v)
        predictions = [round((1-fy)*((1-fx)*scalar(ix, iy, a)+fx*scalar(ix+1, iy, a))
                             + fy*((1-fx)*scalar(ix, iy+1, a)+fx*scalar(ix+1, iy+1, a))) for a in (False, True)]
        before = pixel(rough, RW, RH, x, y)
        need(before[0] == before[1] == before[2], "Non-grayscale roughness preimage")
        value = max(0, min(47, before[0] + predictions[1] - predictions[0]))
        if wet:
            value = 0
        if value != before[0]:
            expected[x, y] = bytes([value] * 3)
    return expected


def transform(inputs, recipe, components):
    validate_recipe(recipe)
    selected = selected_names(components)
    for name, expected in recipe["inputs"].items():
        need(len(inputs[name]) == expected["bytes"] and sha(inputs[name]) == expected["sha256"], "Physical source identity differs: " + name)
    tga(inputs[ROUGH], RW, RH)
    tga(inputs[FEATURE], LW, LH)
    full_pair_check(inputs[HGT], inputs[HEIGHT])
    guards = recipe["map_crosswalk_guard_pairs"]
    chosen = [p for p in guards if sha(inputs[REGIONS]) == p["map_sha256"] and sha(inputs[CROSSWALK]) == p["crosswalk_sha256"]]
    need(len(chosen) == 1, "Map/crosswalk guard pair differs or is mixed")
    tga(inputs[REGIONS], LW, LH)
    guard, marker_count = marker_guard(decode(inputs[CROSSWALK]))
    edits = {name: sorted([e for component in selected for e in recipe["components"][component]["edits"][name]], key=lambda e:e["offset"]) for name in OUTPUTS}
    out = {name: patch_bytes(inputs[name], edits[name]) for name in OUTPUTS}
    expected_out = recipe["postimages"]["+".join(selected)]
    for name in OUTPUTS:
        need(len(out[name]) == expected_out[name]["bytes"] and sha(out[name]) == expected_out[name]["sha256"], "Terrain postimage differs: " + name)
    changes = {tuple(e["image_xy"]) for e in edits[HGT]}
    rough_changes = {tuple(e["image_xy"]) for e in edits[ROUGH]}
    need(not (changes | rough_changes) & guard, "Terrain write touches a current town/port pad")
    for label in selected:
        for edit in recipe["components"][label]["edits"][HGT]:
            x, y = edit["image_xy"]
            value = hval(out[HGT], x, y)
            rgb = pixel(out[HEIGHT], W, H, x, y)
            need(value > 0 and rgb[0] == rgb[1] == rgb[2]
                 and struct.pack("<f", rgb[2] * 9511.272 / 255) == struct.pack("<f", value), "Changed height is wet or unpaired")
            need(all(hval(inputs[HGT], xx, yy) > 0 for xx in range(x-2, x+3) for yy in range(y-2, y+3)), "Changed height touches a water neighborhood")
            allowed = {bytes(3), bytes([0, 0, 255])} if label == "etna" else {bytes(3)}
            need(all(pixel(inputs[FEATURE], LW, LH, xx, yy) in allowed
                     for xx in range(x//2-1, x//2+2) for yy in range(y//2-1, y//2+2)), "Changed terrain touches a protected river/crossing/cliff feature")
    by_component = {label:{tuple(e["image_xy"]) for e in recipe["components"][label]["edits"][HGT]} for label in selected}
    recomputed = recompute_roughness(inputs[HGT], out[HGT], inputs[ROUGH], by_component, guard)
    listed = {tuple(e["image_xy"]):bytes.fromhex(e["after_hex"]) for e in edits[ROUGH]}
    need(recomputed == listed, "Roughness ledger is incomplete or differs from paired relief")
    slope = max(math.degrees(math.atan(abs(hval(out[HGT], x, y)-hval(out[HGT], xx, yy))/(recipe["frame"]["cell_spacing_m"]/2)))
                for x,y in changes for xx,yy in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)))
    need(slope < 35, "Changed-edge offline slope guard failed")
    report = {"schema":"dlva-1180-terrain-component-receipt/1", "status":"STATIC_PASS_NATIVE_UNRUN", "recipe_sha256":RECIPE_SHA256,
              "reviewed_source_commit":recipe["source_commit_reviewed"], "selected":list(selected), "guard_pair":chosen[0]["name"],
              "height_nodes":len(changes), "roughness_samples":len(rough_changes), "current_marker_pads_preserved":marker_count,
              "height_pairs_preserved":W*H, "height_pair_proof":"All baseline pairs checked; exact unchanged bytes plus every changed pair checked.",
              "max_changed_edge_slope_degrees":slope, "water_signs_preserved":True, "exact_inverse":True,
              "water_roughness_policies":{label:recipe["components"][label]["water_roughness_policy"] for label in selected},
              "water_roughness_samples_changed":sum(hval(inputs[HGT], 2*(x//2)+1, 2*(y//2)+1) <= 0 for x,y in rough_changes),
              "outputs":expected_out, "native_test":"UNRUN", "limits":recipe["limits"]}
    return report, out


def require_base_terrain_providers(source):
    """Require the guarded providers to come from the single base map."""
    maps = safe_child(source, "data/world/maps")
    if not maps.is_dir():
        return
    provider_names = {Path(name).name.casefold()
                      for name in (*OUTPUTS, FEATURE, TERRAIN, REGIONS)}
    for campaign_root in maps.iterdir():
        if campaign_root.name.casefold() != "campaign":
            continue
        plain(campaign_root)
        for campaign in campaign_root.iterdir():
            plain(campaign)
            if campaign.is_dir():
                for entry in campaign.iterdir():
                    need(entry.name.casefold() not in provider_names,
                         "Campaign-local terrain provider outside the verified base readset: "
                         + entry.relative_to(source).as_posix())


def verify(source_root, components):
    source = Path(source_root).absolute()
    plain(source)
    source = source.resolve(strict=True)
    need(source.is_dir(), "Source must be an existing ordinary directory")
    require_base_terrain_providers(source)
    recipe = load_recipe()
    inputs = {name:read_exact(source, name, expected) for name, expected in recipe["inputs"].items()}
    inputs[REGIONS] = read_guard(source, REGIONS, {p["map_sha256"] for p in recipe["map_crosswalk_guard_pairs"]}, 18+3*LW*LH)
    inputs[CROSSWALK] = read_guard(source, CROSSWALK, {p["crosswalk_sha256"] for p in recipe["map_crosswalk_guard_pairs"]}, 1096290)
    report, out = transform(inputs, recipe, components)
    require_base_terrain_providers(source)
    report["source_root"] = str(source)
    report["input_hashes"] = {name:sha(raw) for name,raw in inputs.items()}
    return source, report, out


def read_guard(source, name, hashes, size):
    path = safe_child(source, name)
    need(path.is_file() and path.stat().st_size == size, "Guard missing or wrong size: " + name)
    raw = path.read_bytes()
    need(len(raw) == size and sha(raw) in hashes, "Guard identity differs: " + name)
    return raw


def prepare_output(source, target):
    source = Path(source).absolute()
    plain(source)
    source = source.resolve(strict=True)
    need(source.is_dir(), "Source must be an existing ordinary directory")
    target = Path(target).absolute()
    plain(target)
    target = target.resolve(strict=False)
    need(not target.is_relative_to(source) and not source.is_relative_to(target), "Source/output must be disjoint")
    need(not target.exists() and target.parent.is_dir(), "Output must be new with an existing parent")
    return target


def output_identity(target):
    plain(target)
    info = target.lstat()
    need(stat.S_ISDIR(info.st_mode) and info.st_ino != 0,
         "Output directory has no usable identity: " + str(target))
    return info.st_dev, info.st_ino


def require_output_identity(target, expected):
    need(output_identity(target) == expected, "Output directory identity changed: " + str(target))


def publish_receipt(target, identity, pending, receipt, staged):
    require_output_identity(target, identity)
    need(os.path.samestat(staged, pending.lstat()), "Completion receipt staging file changed")
    if os.name == "nt":
        # Windows rename refuses an existing destination.
        os.rename(pending, receipt)
    else:
        need(all(hasattr(os, flag) for flag in ("O_DIRECTORY", "O_NOFOLLOW")),
             "Filesystem-safe receipt publication is unavailable")
        fd = os.open(target, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            opened = os.fstat(fd)
            need((opened.st_dev, opened.st_ino) == identity,
                 "Output directory identity changed: " + str(target))
            require_output_identity(target, identity)
            current = os.stat(pending.name, dir_fd=fd, follow_symlinks=False)
            need(os.path.samestat(staged, current), "Completion receipt staging file changed")
            os.link(pending.name, receipt.name, src_dir_fd=fd, dst_dir_fd=fd, follow_symlinks=False)
            # Keep unrelated staging entries intact. Both names are relative to
            # the opened directory, even if the output path has been replaced.
            try:
                current = os.stat(pending.name, dir_fd=fd, follow_symlinks=False)
                if os.path.samestat(staged, current):
                    os.unlink(pending.name, dir_fd=fd)
            except OSError as exc:
                print(f"Completion receipt published. Staging cleanup failed at {pending}: {exc}",
                      file=sys.stderr)
        finally:
            os.close(fd)
    require_output_identity(target, identity)


def emit(source, target, report, out):
    target = prepare_output(source, target)
    target.mkdir(exist_ok=False)
    identity = None
    try:
        identity = output_identity(target)
        for name in OUTPUTS:
            require_output_identity(target, identity)
            path = safe_child(target, name)
            path.parent.mkdir(parents=True, exist_ok=True)
            require_output_identity(target, identity)
            with path.open("xb") as stream:
                stream.write(out[name])

        # Reopen after all writers close: some filesystems defer mtime updates.
        mtimes = {}
        for name in OUTPUTS:
            require_output_identity(target, identity)
            path = safe_child(target, name)
            expected = report["outputs"][name]
            with path.open("rb") as stream:
                before = os.fstat(stream.fileno())
                raw = stream.read(expected["bytes"] + 1)
                after = os.fstat(stream.fileno())
            need((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns)
                 and len(raw) == expected["bytes"] and sha(raw) == expected["sha256"],
                 "Emitted postimage readback failed: " + name)
            mtimes[name] = after.st_mtime_ns

        signed, legacy = mtimes[HGT], mtimes[HEIGHT]
        relationship = "equal"
        if signed > legacy:
            relationship = "signed_newer"
        elif legacy > signed:
            relationship = "legacy_newer"
        report = dict(
            report, emitted_utc=datetime.now(timezone.utc).isoformat(),
            output_root=str(target), payload_files_written=len(OUTPUTS),
            height_provider_timestamps={
                "signed_hgt_mtime_ns": signed,
                "legacy_tga_mtime_ns": legacy,
                "relationship": relationship,
                "recheck_after_copy": True,
            },
        )
        require_output_identity(target, identity)
        receipt = target / "TERRAIN-COMPONENT-RECEIPT.json"
        pending = receipt.with_name(f".{receipt.name}.{uuid4().hex}.pending")
        raw_receipt = json.dumps(report, indent=2, sort_keys=True) + "\n"
        with pending.open("x", encoding="utf-8", newline="\n") as stream:
            need(stream.write(raw_receipt) == len(raw_receipt), "Short completion receipt write")
            staged = os.fstat(stream.fileno())
            need(stat.S_ISREG(staged.st_mode) and staged.st_ino != 0,
                 "Completion receipt staging file has no usable identity")
        require_output_identity(target, identity)
        need(pending.read_bytes() == raw_receipt.encode("utf-8"), "Completion receipt readback failed")
        publish_receipt(target, identity, pending, receipt, staged)
    except (OSError, ValueError, KeyError, TypeError, NotImplementedError) as exc:
        try:
            retained = identity is not None and output_identity(target) == identity
        except (OSError, Refusal):
            retained = False
        if retained:
            raise Refusal(f"Partial component output retained at {target}: {exc}") from exc
        raise Refusal(f"Output directory identity could not be confirmed at {target}: {exc}") from exc
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True, help="Generated observed1180 build, or repository profiles/1180-observed/payload")
    parser.add_argument("--component", action="append", required=True, choices=("etna", "eryri"))
    parser.add_argument("--emit-to", type=Path, help="Optional new disjoint component directory; three files only, not a full mod")
    args = parser.parse_args()
    try:
        source, report, out = verify(args.source_root, args.component)
        if args.emit_to is not None:
            report = emit(source, args.emit_to, report, out)
        else:
            report["payload_files_written"] = 0
        print(json.dumps(report, indent=2, sort_keys=True))
    except (Refusal, OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, "REFUSED: " + str(exc) + "\n")


if __name__ == "__main__":
    main()

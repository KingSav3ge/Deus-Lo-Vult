"""Print a Harz preview or audit as SVG/JSON. Reads game providers only."""

import argparse
from collections import Counter
from html import escape
import json
import math
from pathlib import Path
from statistics import median
import struct
import sys

import harz_preflight as p


X0, Y0, X1, Y1 = p.BLOCK
WIDTH, HEIGHT = X1 - X0 + 1, Y1 - Y0 + 1
HIGH = (2 * X0, 2 * Y0, 2 * (X1 + 1), 2 * (Y1 + 1))
CORE = p.cells(p.CORE)
CODE = 9511.272 / 255
GUARD_RADIUS = 2
ARCHIVE = {
    p.REGIONS: "411617c7178f2902503d744585d2e603da745d464da8a2da66c837799924f5e7",
    p.CROSSWALK: "2ff14bfaf732423d78d0412df0fca894049aa1274f654e8a6745570bf5db5283",
    p.FEATURES: p.PINS[p.FEATURES],
}
ARCHIVE_SCENES = (
    "afd192ccb19fcbd810ff0eaf3513cb812f8f6995b484611030cb7a4406643a22",
    "0de1582081d44153ef80f0810cfb8c85d402b32ec18a52b7cd0d7cbaea539fa8",
)


def tile_high(point):
    x, y = point
    return p.cells((2*x, 2*y, 2*x+2, 2*y+2))


def incident_tiles(point):
    x, y = point
    return {(a, b) for a in {(x-1)//2, x//2} for b in {(y-1)//2, y//2}}


def checked_geometry(regions, features, colors, markers, placed):
    p.require(set(regions) == set(features) == p.BLOCK_CELLS, "Incomplete Harz logical extent")
    p.require(p.crop_digest(regions) == p.ARCHIVE_REGION_WINDOW, "Harz region window differs")
    p.require(p.crop_digest(features) == p.FEATURE_WINDOW, "Harz feature window differs")
    p.require(markers.get(p.TOWN) == (p.BLACK, 890, "Tulisurgium_Province"), "Tulisurgium join differs")
    p.require({xy: rgb for xy, rgb in regions.items() if rgb in (p.BLACK, p.WHITE)} ==
              {xy: item[0] for xy, item in markers.items()}, "Marker pixels and crosswalk disagree")
    river = {xy for xy, rgb in features.items() if rgb != p.BLACK}
    p.require(river == p.RIVER and all(features[xy] == p.BLUE for xy in river), "River footprint differs")
    water = {xy for xy, rgb in regions.items() if rgb == p.SEA}
    p.require(all(rgb in colors or rgb in (p.BLACK, p.WHITE, p.SEA) for rgb in regions.values()),
              "Unknown region colour")
    fixed = set(markers) | placed | river | water
    protected = set().union(*(p.around(xy, GUARD_RADIUS) for xy in fixed)) & p.BLOCK_CELLS
    static_core = {xy for xy in CORE - protected if colors.get(regions[xy]) in p.CORE_HOSTS
                   and all(regions[other] == regions[xy] for other in p.around(xy, 1))}
    return protected, static_core


def sculpt(hgt_words, tga_words, static_core):
    p.require(set(hgt_words) == set(tga_words) == p.cells(HIGH), "Incomplete Harz high-grid extent")
    before = {xy: struct.unpack("<f", raw)[0] for xy, raw in hgt_words.items()}
    p.require(all(math.isfinite(z) for z in before.values()), "Nonfinite HGT sample")
    after = before.copy()
    candidates = set().union(*(tile_high(xy) for xy in static_core))
    for xy in p.row_major(candidates):
        incident = incident_tiles(xy)
        if not incident <= static_core:
            continue
        support = p.around(xy, 2)
        if not all(before[other] > 0 and (c := tga_words[other])[0] == c[1] == c[2] > 0
                   for other in support):
            continue
        relief = (before[xy] - median(before[other] for other in support)) * .20
        if relief <= 0:
            continue
        # Inner taper keeps edits away from the outline of each static component.
        # A shallow diagnostic lift sharpens already raised ground without raising flats.
        taper = 1.0 if all(incident_tiles(other) <= static_core for other in p.around(xy, 1)) else .5
        value = before[xy] + taper * min(.5 * CODE, relief)
        after[xy] = struct.unpack("<f", struct.pack("<f", value))[0]
    return before, after


def tile_values(heights):
    return {xy: heights[2*xy[0]+1, 2*xy[1]+1] for xy in p.BLOCK_CELLS}


def audit(mod, crosswalk, scene_pins, *, archive_mask=False, archive_layers=None):
    layer_names = (p.REGIONS, p.FEATURES) if archive_mask else (p.REGIONS, p.FEATURES, p.HGT, p.TGA)
    pins = ARCHIVE if archive_mask else {k: p.PINS[k] for k in (*layer_names, p.CROSSWALK)}
    for name in p.SCENES:
        folder = mod / p.CAMPAIGNS / name
        for layer in (p.REGIONS, p.FEATURES, p.HGT, p.TGA):
            path = folder / layer
            p.require(not (path.exists() or path.is_symlink()), f"Competing campaign provider: {name}/{layer}")
    scene_bodies = {name: p.verified_body(mod / p.CAMPAIGNS / name / "descr_strat.txt", digest_value)
                    for name, digest_value in zip(p.SCENES, scene_pins, strict=True)}
    placed = set().union(*(p.scene_geometry(raw, name) for name, raw in scene_bodies.items()))
    colors, markers = p.crosswalk_geometry(p.verified_body(crosswalk, pins[p.CROSSWALK]))
    paths = archive_layers or {name: mod / p.BASE / name for name in layer_names}
    samples = {name: p.read_layer(paths[name], pins[name],
                                  window=HIGH if name in (p.HGT, p.TGA) else p.BLOCK)
               for name in layer_names}
    protected, static_core = checked_geometry(samples[p.REGIONS], samples[p.FEATURES], colors, markers, placed)
    result = {
        "status": "ARCHIVED_MASK_ONLY" if archive_mask else "FROZEN_INPUTS_RELIEF_PREVIEW_ONLY",
        "frame": p.FRAME, "bounds": list(p.BLOCK), "high_bounds_inclusive": list(HIGH),
        "verified_sha256": pins, "scene_sha256": dict(zip(p.SCENES, scene_pins, strict=True)),
        "known_river_xy": p.row_major(p.RIVER), "tulisurgium_xy": list(p.TOWN),
        "scene_placement_xy": p.row_major(placed), "core_xy": p.row_major(CORE),
        "protected_xy": p.row_major(protected), "static_preview_support_xy": p.row_major(static_core),
        "route_approach_status": "UNKNOWN_ALL_459_TILES", "admitted_cells": 0, "writes": 0, "native": "NOT_RUN",
    }
    if not archive_mask:
        before, after = sculpt(samples[p.HGT], samples[p.TGA], static_core)
        edited = {xy for xy in before if after[xy] != before[xy]}
        guard_nodes = set().union(*(tile_high(xy) for xy in protected))
        p.require(not edited & guard_nodes and all(incident_tiles(xy) <= static_core for xy in edited),
                  "A preview node escaped the protected perimeter")
        result["changed_preview_nodes"] = len(edited)
        result["max_delta_height_units"] = max((after[xy] - before[xy] for xy in edited), default=0)
        result["relief_high"] = [[list(xy), before[xy], after[xy]] for xy in p.row_major(before)]
    return result


def screen_xy(point, xoff, yoff, cell):
    return xoff + cell * (point[0] - X0), yoff + cell * (Y1 - point[1])


def svg(result):
    """A north-up diagram with the same scale for before and after."""
    relief = result.get("relief_high")
    data = {tuple(xy): (a, b) for xy, a, b in relief or []}
    panels = ("Before", "After · preview only", "Delta") if relief else ("Registered coverage · archived town and river",)
    all_values = [z for pair in data.values() for z in pair]
    low, high = (min(all_values), max(all_values)) if all_values else (0, 0)
    max_delta = max((b-a for a, b in data.values()), default=0)
    protected = {tuple(xy) for xy in result["protected_xy"]}
    cell, gap, top = 16, 46, 97
    plot_width = WIDTH * cell
    width = max(830, 64 + len(panels) * (plot_width + gap))
    height = 479
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
           '<defs><pattern id="unknown" width="8" height="8" patternUnits="userSpaceOnUse"><path d="M-2 2L2-2M0 8L8 0M6 10L10 6" stroke="#edf0f4" stroke-width=".7" opacity=".40"/></pattern></defs>',
           f'<rect width="{width}" height="{height}" fill="#151b23"/>',
           '<g font-family="system-ui,sans-serif" fill="#f1f4f7">',
           '<text x="40" y="32" font-size="21" font-weight="700">Harz · 27 × 17 logical tiles</text>',
           f'<text x="40" y="56" font-size="13">{"Held: routes and approaches unverified; zero admitted cells." if relief else "No relief shown: frozen height and region inputs unavailable."}</text>']
    for panel, title in enumerate(panels):
        left = 40 + panel * (plot_width + gap)
        out.append(f'<text x="{left}" y="85" font-size="15" font-weight="600">{escape(title)}</text>')
        if relief:
            clip = f"extent-{panel}"
            out.append(f'<clipPath id="{clip}"><rect x="{left}" y="{top}" width="{plot_width}" height="{HEIGHT*cell}"/></clipPath>')
            out.append(f'<g clip-path="url(#{clip})">')
            for (hx, hy), (a, b) in data.items():
                x = left + (hx-HIGH[0])*cell/2 - cell/4
                y = top + (HIGH[3]-hy)*cell/2 - cell/4
                factor = (b-a)/max_delta if panel == 2 and max_delta else 0
                if panel < 2:
                    factor = ((a, b)[panel]-low)/(high-low) if high != low else .5
                shade = int(48 + 150*factor)
                fill = f'rgb({shade},{shade},{shade + 20})'
                out.append(f'<rect x="{x}" y="{y}" width="{cell/2}" height="{cell/2}" fill="{fill}"/>')
            out.append('</g>')
        for xy in p.row_major(p.BLOCK_CELLS):
            x, y = screen_xy(xy, left, top, cell)
            fill = "none" if relief else "#674863" if xy in protected else "#303e4c"
            if xy in p.RIVER:
                fill = "#35a6dc"
            out.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" fill="{fill}" stroke="#19232d" stroke-width=".45"/>')
            if xy in protected and relief:
                out.append(f'<rect x="{x+.5}" y="{y+.5}" width="{cell-1}" height="{cell-1}" fill="none" stroke="#fa8de0" stroke-width=".8"/>')
        out.append(f'<rect x="{left}" y="{top}" width="{plot_width}" height="{HEIGHT*cell}" fill="url(#unknown)"/>')
        cx, cy = screen_xy((p.CORE[0], p.CORE[3]), left, top, cell)
        out.append(f'<rect x="{cx}" y="{cy}" width="{15*cell}" height="{5*cell}" fill="none" stroke="#f6c959" stroke-width="2"/>')
        tx, ty = screen_xy(p.TOWN, left, top, cell)
        out.append(f'<circle cx="{tx+cell/2}" cy="{ty+cell/2}" r="5" fill="#fff" stroke="#151b23" stroke-width="1.5"/>')
        out.append(f'<text x="{left}" y="{top+HEIGHT*cell+21}" font-size="11">X {X0}–{X1} · Y {Y0}–{Y1} · north up</text>')
    out += ['<text x="40" y="422" font-size="13">Gold outline: 75-cell core · Blue: seven river cells · White dot: Tulisurgium #890</text>',
            '<text x="40" y="443" font-size="13">Purple: precaution around known features/placements · Hatching: routes and approaches unverified</text>']
    if relief:
        out.append(f'<text x="40" y="463" font-size="12">Shared height scale {low:.2f}–{high:.2f} · High-node delta 0–{max_delta:.2f} encoded height units</text>')
    return "\n".join(out + ["</g></svg>", ""])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mod-root", type=Path, required=True)
    parser.add_argument("--runtime-crosswalk", type=Path, required=True)
    parser.add_argument("--imperial-sha256")
    parser.add_argument("--editing-sha256")
    parser.add_argument("--archive-mask", action="store_true", help="Show only the exact archived geometry mask")
    parser.add_argument("--archive-regions", type=Path)
    parser.add_argument("--archive-features", type=Path)
    parser.add_argument("--format", choices=("svg", "json"), default="svg")
    args = parser.parse_args(argv)
    try:
        scene_pins = ARCHIVE_SCENES if args.archive_mask else (args.imperial_sha256, args.editing_sha256)
        p.require(all(p.digest(h) for h in scene_pins), "Supply both independently verified scene SHA-256s")
        archive_layers = None
        if args.archive_regions is not None or args.archive_features is not None:
            p.require(args.archive_mask and args.archive_regions is not None and args.archive_features is not None,
                      "Separate archive layers require archive-mask mode and both exact paths")
            p.require(args.archive_regions.name == p.REGIONS and args.archive_features.name == p.FEATURES,
                      "Use the exact archive layer basenames")
            archive_layers = {p.REGIONS: args.archive_regions, p.FEATURES: args.archive_features}
        result = audit(args.mod_root, args.runtime_crosswalk, scene_pins, archive_mask=args.archive_mask,
                       archive_layers=archive_layers)
    except (OSError, ValueError, TypeError, KeyError, struct.error) as error:
        print(json.dumps({"status": "HOLD", "reason": str(error), "admitted_cells": 0, "writes": 0}), file=sys.stderr)
        return 2
    print(svg(result) if args.format == "svg" else json.dumps(result, indent=2, allow_nan=False), end="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Verify the pinned host5 component; optionally emit two files and a receipt.

The default is read-only. Only the bundled Runtime47 five-site recipe is
accepted by run()/the CLI. An emitted component is optional and unplayed, not
a runnable mod or a replacement observed47 profile. No terrain, cache, scenario,
consumer inventory, source mutation, or native launch is performed.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import sys

MAP = "data/world/maps/base/map_regions.tga"
CW = "RUNTIME-REGION-CROSSWALK.json"
RECEIPT = "HOST5-COMPONENT-RECEIPT.json"
CONTRACT = Path(__file__).resolve().parents[1] / "recipes" / "host5-v1.json"
CONTRACT_SHA256 = "e7c362329466caeb1a66cbb643ce86da530252e27667d1f804834390d058b938"
BASELINE = {"profile": "1180-observed/runtime47",
            "observed_manifest_sha256": "47dbd282efcd2c62ec917c427b9d37cc37c41f339f73286c02a427efdf5db080",
            "observed_file_map_sha256": "58331d83898bbee3483235a9ec574d7cffbf1a6f2ee523f6a54bb5fc695d0fe7",
            "observed_target_token": "2c7131193e1c450f9291f5b8f8d9f2d0",
            "reviewed_source_repository_commit": "29801a3c66efa8a56ee4a3efc535db6bd7fbf82d"}
MARKERS = {b"\0\0\0": "town", b"\xff\xff\xff": "port"}


def _need(value, message):
    if not value:
        raise ValueError(message)


def _keys(value, expected, label):
    _need(type(value) is dict and set(value) == set(expected), "Unexpected or missing " + label + " fields")


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _hash(value):
    return type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _unique(pairs):
    result = {}
    for key, value in pairs:
        _need(key not in result, "Duplicate JSON key: " + key)
        result[key] = value
    return result


def _json(raw):
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=_unique,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError("Nonfinite JSON: " + value)))


def _point(value, width, height):
    return (type(value) is list and len(value) == 2 and all(type(n) is int for n in value)
            and 0 <= value[0] < width and 0 <= value[1] < height)


def _rgb(value):
    return type(value) is list and len(value) == 3 and all(type(n) is int and 0 <= n <= 255 for n in value)


def _validate_contract(contract):
    _keys(contract, {"schema", "component_id", "scope", "baseline", "map", "crosswalk", "sites",
                     "expected_shared_edge_changes", "excluded_site_ids", "native_retest"}, "contract")
    _need(contract["schema"] == "dlva-host5-component/1" and contract["component_id"] == "host5-v1"
          and contract["scope"] == "isolated_component_not_a_runnable_mod", "Wrong component schema or scope")
    _need(contract["baseline"] == BASELINE and contract["native_retest"] == "UNRUN", "Wrong observed47 baseline binding")
    m, cw = contract["map"], contract["crosswalk"]
    _keys(m, {"path", "width", "height", "bytes", "source_sha256", "postimage_sha256", "edits"}, "map")
    _keys(cw, {"path", "rows", "bytes", "source_sha256", "postimage_sha256", "changes"}, "crosswalk")
    _need(m["path"] == MAP and cw["path"] == CW, "Unsupported component file path")
    _need(all(type(m[k]) is int and m[k] > 0 for k in ("width", "height", "bytes"))
          and m["bytes"] == 18 + 3*m["width"]*m["height"] and m["bytes"] <= 36*1024*1024,
          "Wrong map dimensions/length")
    _need(all(type(cw[k]) is int and cw[k] > 0 for k in ("rows", "bytes")), "Wrong crosswalk dimensions")
    for desc in (m, cw):
        _need(_hash(desc["source_sha256"]) and _hash(desc["postimage_sha256"])
              and desc["source_sha256"] != desc["postimage_sha256"], "Invalid before/after identity")
    _need(type(cw["changes"]) is list and cw["changes"], "Empty crosswalk ledger")
    changes = {}
    for row in cw["changes"]:
        _keys(row, {"id", "region", "rgb", "field", "before", "after"}, "crosswalk change")
        _need(type(row["id"]) is int and row["id"] not in changes and type(row["region"]) is str
              and row["region"] and _rgb(row["rgb"]) and row["field"] == "candidate_tiles"
              and all(type(row[k]) is int and row[k] > 0 for k in ("before", "after"))
              and row["before"] != row["after"], "Unapproved crosswalk operation")
        _need(bytes(row["rgb"][::-1]) not in MARKERS and row["rgb"] != [41, 140, 233], "Protected marker or water colour")
        changes[row["id"]] = row
    _need(len({tuple(r["rgb"]) for r in changes.values()}) == len(changes), "Duplicate affected region colour")
    _need(type(contract["sites"]) is list and contract["sites"], "Empty supported site set")
    sites = {}
    for site in contract["sites"]:
        _keys(site, {"name", "id", "region", "town_game_xy", "changed_region_cells"}, "site")
        _need(type(site["id"]) is int and site["id"] in changes and site["id"] not in sites
              and site["region"] == changes[site["id"]]["region"] and type(site["name"]) is str
              and site["name"] and _point(site["town_game_xy"], m["width"], m["height"])
              and type(site["changed_region_cells"]) is int and site["changed_region_cells"] > 0,
              "Invalid supported site")
        sites[site["id"]] = site
    _need(type(contract["excluded_site_ids"]) is list
          and all(type(n) is int for n in contract["excluded_site_ids"])
          and len(set(contract["excluded_site_ids"])) == len(contract["excluded_site_ids"])
          and not set(contract["excluded_site_ids"]) & set(changes), "Held site included or malformed")
    _need(type(m["edits"]) is list and m["edits"], "Empty pixel ledger")
    offsets, transfers, hosts = set(), {n: 0 for n in changes}, {n: 0 for n in sites}
    for edit in m["edits"]:
        _keys(edit, {"site_id", "image_xy", "game_xy", "from_id", "to_id", "offset", "before", "after"}, "pixel edit")
        _need(type(edit["site_id"]) is int and edit["site_id"] in sites and edit["to_id"] == edit["site_id"]
              and type(edit["from_id"]) is int and edit["from_id"] in changes and edit["from_id"] != edit["to_id"], "Unsupported pixel region transfer")
        _need(_point(edit["game_xy"], m["width"], m["height"])
              and edit["image_xy"] == [edit["game_xy"][0], m["height"]-1-edit["game_xy"][1]], "Pixel coordinate/origin mismatch")
        x, y = edit["game_xy"]
        tx, ty = sites[edit["site_id"]]["town_game_xy"]
        _need(max(abs(x-tx), abs(y-ty)) == 1, "Pixel is not in supported town ring")
        _need(type(edit["offset"]) is int and edit["offset"] == 18+3*(y*m["width"]+x)
              and edit["offset"] not in offsets, "Duplicate or unaligned native offset")
        offsets.add(edit["offset"])
        for key, region in (("before", edit["from_id"]), ("after", edit["to_id"])):
            _need(type(edit[key]) is str and re.fullmatch(r"[0-9a-f]{6}", edit[key]) is not None
                  and bytes.fromhex(edit[key]) == bytes(changes[region]["rgb"][::-1]), "BGR/RGB region binding mismatch")
        transfers[edit["from_id"]] -= 1
        transfers[edit["to_id"]] += 1
        hosts[edit["site_id"]] += 1
    _need(set(changes) == {e[k] for e in m["edits"] for k in ("from_id", "to_id")}, "Unrelated crosswalk row included")
    _need(all(row["after"]-row["before"] == transfers[n] for n, row in changes.items()), "Crosswalk count delta differs from pixel ledger")
    _need(all(hosts[n] == site["changed_region_cells"] for n, site in sites.items()), "Site transfer count mismatch")
    _need(type(contract["expected_shared_edge_changes"]) is list, "Invalid edge-change ledger")
    pairs = set()
    for edge in contract["expected_shared_edge_changes"]:
        _keys(edge, {"region_pair", "before", "after"}, "edge change")
        pair = edge["region_pair"]
        _need(type(pair) is list and len(pair) == 2 and all(type(n) is int and n in changes for n in pair)
              and pair[0] < pair[1] and tuple(pair) not in pairs
              and all(type(edge[k]) is int and edge[k] > 0 for k in ("before", "after"))
              and edge["before"] != edge["after"], "Invalid shared-edge change")
        pairs.add(tuple(pair))


def load_contract():
    raw = CONTRACT.read_bytes()
    _need(_digest(raw) == CONTRACT_SHA256, "Bundled five-site recipe hash differs")
    contract = _json(raw)
    _validate_contract(contract)
    return contract


def _patch(raw, edits):
    result, inverse, position, output_position = [], [], 0, 0
    for edit in sorted(edits, key=lambda row: row["offset"]):
        offset, before, after = edit["offset"], bytes.fromhex(edit["before"]), bytes.fromhex(edit["after"])
        _need(offset >= position and offset+len(before) <= len(raw), "Overlapping or out-of-bounds byte edit")
        _need(raw[offset:offset+len(before)] == before, "Exact byte preimage differs at " + str(offset))
        unchanged = raw[position:offset]
        result.extend((unchanged, after))
        output_position += len(unchanged)
        inverse.append({"offset": output_position, "before": after.hex(), "after": before.hex()})
        output_position += len(after)
        position = offset+len(before)
    result.append(raw[position:])
    return b"".join(result), inverse


def _read_input(root, relative, expected):
    path = (root / relative).resolve(strict=True)
    _need(path.is_relative_to(root) and path.is_file(), "Missing or escaping input: " + relative)
    with path.open("rb") as stream:
        before = os.fstat(stream.fileno())
        _need(before.st_size == expected["bytes"], "Input size differs: " + relative)
        raw = stream.read(expected["bytes"]+1)
        after = os.fstat(stream.fileno())
    identity = lambda stat: (stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns)
    _need(identity(before) == identity(after) == identity(path.stat()), "Input changed during read: " + relative)
    _need(len(raw) == expected["bytes"] and _digest(raw) == expected["source_sha256"], "Input source hash differs: " + relative)
    return raw


def _ws(text, pos):
    while pos < len(text) and text[pos] in " \t\r\n":
        pos += 1
    return pos


def _field_span(text, start, field, decoder):
    pos = _ws(text, start+1)
    while text[pos] != "}":
        key, pos = decoder.raw_decode(text, pos)
        pos = _ws(text, pos)
        _need(text[pos] == ":", "Invalid crosswalk separator")
        a = _ws(text, pos+1)
        _, b = decoder.raw_decode(text, a)
        if key == field:
            return a, b
        pos = _ws(text, b)
        if text[pos] == "}":
            break
        _need(text[pos] == ",", "Invalid crosswalk delimiter")
        pos = _ws(text, pos+1)
    raise ValueError("Missing direct crosswalk field")


def _crosswalk(raw, description):
    original = _json(raw)
    _need(type(original) is list and len(original) == description["rows"]
          and all(type(row) is dict and type(row.get("index")) is int for row in original), "Wrong crosswalk rows")
    by_id = {row["index"]: row for row in original}
    _need(len(by_id) == len(original), "Duplicate crosswalk stable ID")
    patches = {row["id"]: row for row in description["changes"]}
    for n, patch in patches.items():
        row = by_id.get(n)
        _need(row is not None and row.get("region") == patch["region"] and row.get("rgb") == patch["rgb"]
              and type(row.get("candidate_tiles")) is int and row["candidate_tiles"] == patch["before"], "Crosswalk row precondition differs: " + str(n))
    bom = 3 if raw.startswith(b"\xef\xbb\xbf") else 0
    text = raw[bom:].decode("utf-8")
    decoder = json.JSONDecoder(object_pairs_hook=_unique)
    pos, edits = _ws(text, 0), []
    _need(text[pos] == "[", "Crosswalk must be an array")
    pos = _ws(text, pos+1)
    for row in original:
        start = pos
        _, end = decoder.raw_decode(text, start)
        patch = patches.get(row["index"])
        if patch:
            a, b = _field_span(text, start, "candidate_tiles", decoder)
            _need(text[a:b] == str(patch["before"]), "Unexpected crosswalk numeric encoding")
            byte_a = bom + len(text[:a].encode("utf-8"))
            edits.append({"offset": byte_a, "before": text[a:b].encode("ascii").hex(), "after": str(patch["after"]).encode("ascii").hex()})
        pos = _ws(text, end)
        if text[pos] == ",":
            pos = _ws(text, pos+1)
    result, inverse = _patch(raw, edits)
    wanted = copy.deepcopy(original)
    for row in wanted:
        if row["index"] in patches:
            row["candidate_tiles"] = patches[row["index"]]["after"]
    _need(_json(result) == wanted, "Crosswalk changed unrelated fields")
    restored, _ = _patch(result, inverse)
    _need(restored == raw, "Crosswalk whole-file inverse differs")
    _need(len(result) == description["bytes"] and _digest(result) == description["postimage_sha256"], "Crosswalk composed hash differs")
    return result, original, edits, inverse


def _pixel(raw, x, y, width):
    off = 18+3*(y*width+x)
    return raw[off:off+3]


def _neighbors(position, width, height):
    x, y = position % width, position // width
    if x:
        yield position-1
    if x+1 < width:
        yield position+1
    if y:
        yield position-width
    if y+1 < height:
        yield position+width


def _snapshot(raw, affected):
    colors = {bytes(row["rgb"][::-1]): row["id"] for row in affected}
    cells = {n: set() for n in colors.values()}
    markers = {name: set() for name in MARKERS.values()}
    for position, (color,) in enumerate(struct.iter_unpack("3s", memoryview(raw)[18:])):
        if color in colors:
            cells[colors[color]].add(position)
        if color in MARKERS:
            markers[MARKERS[color]].add(position)
    return cells, markers


def _region_at(raw, position, colors, marker_regions):
    color = raw[18+position*3:21+position*3]
    return marker_regions.get(position) if color in MARKERS else colors.get(color)


def _edge_counts(raw, cells, pairs, colors, width, height, marker_regions):
    result = {pair: set() for pair in pairs}
    for region_cells in cells.values():
        for position in region_cells:
            own = _region_at(raw, position, colors, marker_regions)
            for other_position in _neighbors(position, width, height):
                other = _region_at(raw, other_position, colors, marker_regions)
                if own is None or other is None or own == other:
                    continue
                pair = tuple(sorted((own, other)))
                if pair in result:
                    result[pair].add(tuple(sorted((position, other_position))))
    return {pair: len(edges) for pair, edges in result.items()}


def _static_checks(before, after, rows, contract):
    m, changes = contract["map"], contract["crosswalk"]["changes"]
    width, height = m["width"], m["height"]
    header = before[:18]
    _need(header[:3] == bytes([0, 0, 2]) and header[16:18] == bytes([24, 0])
          and struct.unpack_from("<HH", header, 12) == (width, height), "Unsupported TGA encoding/dimensions/origin")
    old_cells, old_markers = _snapshot(before, changes)
    new_cells, new_markers = _snapshot(after, changes)
    _need(old_markers == new_markers, "Town or port marker positions changed")
    by_id = {row["index"]: row for row in rows}
    owners, colors = {}, {}
    for row in rows:
        if row.get("active") is False:
            continue
        if _rgb(row.get("rgb")):
            color = bytes(row["rgb"][::-1])
            if color not in MARKERS:
                _need(color not in colors, "Duplicate active region colour")
                colors[color] = row["index"]
        points = []
        if _point(row.get("city_game_xy"), width, height):
            points.append(row["city_game_xy"])
        points.extend(point for point in row.get("ports_game_xy", []) if _point(point, width, height))
        for x, y in points:
            owners.setdefault((x, y), set()).add(row["index"])
    marker_regions = {y*width+x: next(iter(ids)) for (x, y), ids in owners.items() if len(ids) == 1}
    counts, old_bodies, new_bodies = {}, {}, {}
    for change in changes:
        n = change["id"]
        row = by_id[n]
        _need(_point(row.get("city_game_xy"), width, height) and type(row.get("ports_game_xy")) is list, "Affected region marker metadata differs")
        marker_cells = set()
        for kind, points in (("town", [row["city_game_xy"]]), ("port", row["ports_game_xy"])):
            for point in points:
                _need(_point(point, width, height), "Affected marker coordinate invalid")
                x, y = point
                position = y*width+x
                _need(position in old_markers[kind], "Affected marker pixel differs")
                marker_cells.add(position)
        old_count, new_count = len(old_cells[n] | marker_cells), len(new_cells[n] | marker_cells)
        _need(old_count == change["before"] and new_count == change["after"], "Actual owned-body candidate_tiles count differs: " + str(n))
        counts[str(n)] = {"before": old_count, "after": new_count,
                          "ordinary_colour_before": len(old_cells[n]), "ordinary_colour_after": len(new_cells[n]),
                          "owned_markers": len(marker_cells)}
        old_bodies[n], new_bodies[n] = old_cells[n] | marker_cells, new_cells[n] | marker_cells
        for region_cells in (old_cells[n], new_cells[n]):
            body = region_cells | marker_cells
            pending, visited = [next(iter(body))], set()
            while pending:
                position = pending.pop()
                if position in visited:
                    continue
                visited.add(position)
                pending.extend(p for p in _neighbors(position, width, height) if p in body and p not in visited)
            _need(visited == body, "Affected region body disconnected: " + str(n))
    for site in contract["sites"]:
        row = by_id[site["id"]]
        _need(row.get("city_game_xy") == site["town_game_xy"], "Supported town coordinate differs")
        x, y = site["town_game_xy"]
        color = bytes(row["rgb"][::-1])
        _need(0 < x < width-1 and 0 < y < height-1 and all(_pixel(after, x+dx, y+dy, width) == color
              for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy), "Supported town host ring remains invalid")
    pairs = set()
    for edit in m["edits"]:
        x, y = edit["game_xy"]
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if not (dx or dy) or not (0 <= x+dx < width and 0 <= y+dy < height):
                    continue
                color = _pixel(before, x+dx, y+dy, width)
                if color in MARKERS:
                    _need(owners.get((x+dx, y+dy)) == {edit["to_id"]}, "Changed cell neighbors an unrelated or unattributed marker")
        position = y*width+x
        for raw in (before, after):
            own = _region_at(raw, position, colors, marker_regions)
            for neighbor in _neighbors(position, width, height):
                other = _region_at(raw, neighbor, colors, marker_regions)
                if own is not None and other is not None and own != other:
                    pairs.add(tuple(sorted((own, other))))
    old_edges = _edge_counts(before, old_bodies, pairs, colors, width, height, marker_regions)
    new_edges = _edge_counts(after, new_bodies, pairs, colors, width, height, marker_regions)
    _need(all(bool(old_edges[pair]) == bool(new_edges[pair]) for pair in pairs), "Region adjacency added or removed")
    actual_edges = [{"region_pair": list(pair), "before": old_edges[pair], "after": new_edges[pair]}
                    for pair in sorted(pairs) if old_edges[pair] != new_edges[pair]]
    _need(actual_edges == sorted(contract["expected_shared_edge_changes"], key=lambda e: e["region_pair"]), "Shared region-edge ledger differs")
    marker_digest = hashlib.sha256()
    for kind in sorted(old_markers):
        marker_digest.update(kind.encode("ascii"))
        for position in sorted(old_markers[kind]):
            marker_digest.update(struct.pack("<I", position))
    return {"changed_pixels": len(m["edits"]), "supported_sites": len(contract["sites"]),
            "crosswalk_candidate_tiles_rows": len(changes), "affected_region_counts": counts,
            "markers": {"towns": len(old_markers["town"]), "ports": len(old_markers["port"]),
                        "position_sha256": marker_digest.hexdigest(), "unchanged": True},
            "affected_bodies_connected_cardinally_including_owned_markers": True,
            "supported_host_rings_complete": True, "region_adjacencies_unchanged": True,
            "shared_edge_changes": actual_edges}


def _output_path(source, output_new):
    if output_new is None:
        return None
    candidate = Path(output_new).absolute()
    _need(not os.path.lexists(candidate), "Output must be new and nonexistent")
    output = candidate.resolve()
    _need(not output.is_relative_to(source) and not source.is_relative_to(output), "Output must be disjoint from source and its ancestors")
    _need(not os.path.lexists(output) and output.parent.is_dir(), "Output parent must exist and output must be new")
    return output


def _readback(output, manifest, receipt_present=False):
    expected = set(manifest) | ({RECEIPT} if receipt_present else set())
    actual = set()
    for path in output.rglob("*"):
        _need(not path.is_symlink(), "Output contains symbolic link")
        if path.is_file():
            actual.add(path.relative_to(output).as_posix())
    _need(actual == expected, "Unexpected component output file set")
    for relative, wanted in manifest.items():
        raw = (output / relative).read_bytes()
        _need(len(raw) == wanted["bytes"] and _digest(raw) == wanted["sha256"], "Output readback differs: " + relative)


def _run(source, contract, output_new=None, *, recipe_sha256=None):
    """Internal contract injection permits small synthetic regression fixtures."""
    _validate_contract(contract)
    source = Path(source).resolve(strict=True)
    _need(source.is_dir(), "Source root must be a directory")
    output = _output_path(source, output_new)
    map_raw = _read_input(source, MAP, contract["map"])
    cw_raw = _read_input(source, CW, contract["crosswalk"])
    map_edits = [{key: edit[key] for key in ("offset", "before", "after")} for edit in contract["map"]["edits"]]
    map_after, map_inverse = _patch(map_raw, map_edits)
    _need(len(map_after) == contract["map"]["bytes"] and _digest(map_after) == contract["map"]["postimage_sha256"], "Map composed hash differs")
    restored, _ = _patch(map_after, map_inverse)
    _need(restored == map_raw, "Map whole-file inverse differs")
    cw_after, rows, cw_edits, cw_inverse = _crosswalk(cw_raw, contract["crosswalk"])
    checks = _static_checks(map_raw, map_after, rows, contract)
    payloads = {MAP: map_after, CW: cw_after}
    manifest = {name: {"bytes": len(raw), "sha256": _digest(raw)} for name, raw in payloads.items()}
    report = {"schema": "dlva-host5-component-result/1", "status": "PASS", "mode": "verify-only",
              "component_id": contract["component_id"], "optional_derived_stage": True,
              "recipe_sha256": recipe_sha256,
              "runnable_mod": False, "native_runtime_tested": False, "native_retest": "UNRUN",
              "fresh_cache_required_after_explicit_integration": True, "cache_test": "UNRUN",
              "observed_profile_relabelled": False, "baseline": contract["baseline"],
              "scope": "Only eight host-ring pixels and ten candidate_tiles fields; no held sites or terrain",
              "input_files": {name: {"bytes": desc["bytes"], "sha256": desc["source_sha256"]}
                              for name, desc in ((MAP, contract["map"]), (CW, contract["crosswalk"]))},
              "output_manifest": manifest, "checks": checks,
              "inverse_exact": {MAP: _digest(map_raw), CW: _digest(cw_raw)},
              "reversible_byte_edits": {MAP: map_edits, CW: cw_edits},
              "inverse_byte_edits": {MAP: map_inverse, CW: cw_inverse},
              "receipt_excluded_from_payload_manifest": RECEIPT}
    if output is None:
        return report
    # Every input, postimage, inverse and static check passes before creation.
    output.mkdir()
    try:
        for relative, raw in payloads.items():
            destination = output / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            with destination.open("xb") as stream:
                stream.write(raw)
        _readback(output, manifest)
        report["mode"] = "materialized-isolated-component"
        report["output_new"] = str(output)
        report["actual_output_readback"] = manifest
        with (output / RECEIPT).open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(report, stream, indent=2, sort_keys=True)
            stream.write("\n")
        _readback(output, manifest, receipt_present=True)
    except Exception as error:
        raise ValueError(f"Emission failed; partial output retained at {output}: {error}") from error
    return report


def run(source, output_new=None):
    return _run(source, load_contract(), output_new, recipe_sha256=CONTRACT_SHA256)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="Read-only pinned Runtime47 root, or observed payload root containing the exact two native inputs")
    parser.add_argument("--output-new", type=Path, help="Explicit nonexistent disjoint output; partial failures retained. Emits only map_regions, runtime crosswalk, and receipt")
    args = parser.parse_args(argv)
    try:
        result = run(args.source, args.output_new)
    except (OSError, ValueError, KeyError, IndexError, struct.error) as error:
        print(json.dumps({"status": "FAIL", "error": str(error), "runnable_mod": False}), file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

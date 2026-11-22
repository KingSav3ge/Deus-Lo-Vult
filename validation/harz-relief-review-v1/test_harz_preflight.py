from hashlib import sha256
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

import harz_preflight as h


ROAD = (2468, 1132)
ACTOR = (2474, 1132)
CONTROL = (2479, 1134)
LAND = bytes.fromhex("4eb54c")


def checksum(body):
    return sha256(body).hexdigest()


def measured_digest(label):
    return checksum(label.encode())


def review():
    groups = {}
    for name in h.CLASSES:
        clear = [[y, h.BLOCK[0], h.BLOCK[2]] for y in range(h.BLOCK[1], h.BLOCK[3] + 1)]
        excluded = []
        if name == "roads":
            x, y = ROAD
            clear.remove([y, h.BLOCK[0], h.BLOCK[2]])
            clear.extend([[y, h.BLOCK[0], x-1], [y, x+1, h.BLOCK[2]]])
            excluded.append([y, x, x])
        groups[name] = {"observation_sha256": measured_digest(name), "method": "REGISTERED_SAME_BUILD_OBSERVATION",
                        "method_detail": "Synthetic test fixture",
                        "none_observed_reason": "fixture coverage", "exclude": excluded,
                        "clear": clear, "unknown": []}
    return {"schema": h.SCHEMA, "frame": h.FRAME, "bounds": list(h.BLOCK), "input_sha256": dict(h.PINS),
            "basis": "SAME_BUILD_COORDINATE_REGISTERED_ROUTE_OBSERVATION", "movement_scene": h.SCENES[0],
            "scene_sha256": {name: measured_digest(name) for name in h.SCENES}, "engine_sha256": measured_digest("exe"),
            "map_rwm_sha256": measured_digest("cache"), "anchors": {k: list(v) for k, v in h.ANCHORS.items()},
            "groups": groups}


def inputs():
    maps = {h.REGIONS: dict.fromkeys(h.BLOCK_CELLS, LAND), h.FEATURES: dict.fromkeys(h.BLOCK_CELLS, h.BLACK),
            h.HGT: dict.fromkeys(h.cells(h.HIGH_WINDOW), struct.pack("<f", 42)),
            h.TGA: dict.fromkeys(h.cells(h.HIGH_WINDOW), b"\x01" * 3)}
    maps[h.REGIONS][h.TOWN] = h.BLACK
    maps[h.FEATURES].update(dict.fromkeys(h.RIVER, h.BLUE))
    markers = {h.TOWN: (h.BLACK, 890, "Tulisurgium_Province")}
    return maps, {LAND: 890}, markers


def screen(maps, colors, markers, placed):
    with patch.multiple(h, ARCHIVE_REGION_WINDOW=h.crop_digest(maps[h.REGIONS]),
                        FEATURE_WINDOW=h.crop_digest(maps[h.FEATURES])):
        return h.screen(maps, colors, markers, placed, h.review_exclusions(review()))


class HarzPreflightTest(unittest.TestCase):
    def test_acceptance_with_body_and_approach_buffers(self):
        eligible, blocked = screen(*inputs(), {ACTOR})
        self.assertIn(list(CONTROL), eligible)
        self.assertEqual(len(eligible) + len(blocked), 75)
        by_cell = {tuple(row["xy"]): row["reasons"] for row in blocked}
        self.assertIn("roads", by_cell[(ROAD[0]+2, ROAD[1])])
        self.assertIn("town_port_river_water_or_placed_record_buffer", by_cell[ACTOR])
        self.assertFalse(any(tuple(p) in h.around(ROAD, 2) for p in eligible))

    def test_height_and_host_rejections_after_complete_route_review(self):
        maps, colors, markers = inputs()
        x, y = CONTROL
        maps[h.HGT][2*x + 1, 2*y + 1] = struct.pack("<f", -0.5)
        maps[h.REGIONS][x + 1, y] = bytes.fromhex("333333")
        colors[bytes.fromhex("333333")] = 196
        _, blocked = screen(maps, colors, markers, set())
        reasons = next(row["reasons"] for row in blocked if row["xy"] == list(CONTROL))
        self.assertIn("positive_height_support_in_both_layers", reasons)
        self.assertIn("ordinary_land_and_same_host_halo", reasons)

    def test_required_route_category_missing(self):
        d = review()
        d["groups"].pop("settlement_port_approaches")
        with self.assertRaisesRegex(ValueError, "classes are incomplete"):
            h.review_exclusions(d)

    def test_feature_raster_cannot_supply_roads(self):
        d = review()
        d["groups"]["roads"]["method"] = "BLANK_FEATURE_RASTER"
        with self.assertRaisesRegex(ValueError, "unsupported observation method"):
            h.review_exclusions(d)

    def test_missing_coverage_and_ambiguous_path(self):
        for field, value, reason in (("clear", [], "Incomplete tile coverage"),
                                     ("unknown", [[1132, 2468, 2468]], "Ambiguous path")):
            with self.subTest(field=field):
                d = review()
                d["groups"]["roads"][field] = value
                with self.assertRaisesRegex(ValueError, reason):
                    h.review_exclusions(d)

    def test_contradictory_and_duplicate_run_refused(self):
        for group, field, run, reason in (
            ("roads", "clear", [1132, 2468, 2468], "Contradictory"),
            ("river_floodplain", "clear", [1124, 2459, 2485], "overlapping"),
            ("roads", "exclude", [1141, 2459, 2459], "outside"),
        ):
            with self.subTest(reason=reason):
                d = review()
                d["groups"][group][field].append(run)
                with self.assertRaisesRegex(ValueError, reason):
                    h.review_exclusions(d)

    def test_empty_roads_need_coverage_and_reason(self):
        d = review()
        d["groups"]["roads"] = {**d["groups"]["river_floodplain"], "none_observed_reason": ""}
        with self.assertRaisesRegex(ValueError, "observation-backed reason"):
            h.review_exclusions(d)

    def test_wrong_epoch_scene_or_anchor_refused(self):
        for field, value, reason in (
            ("input_sha256", {**h.PINS, h.HGT: measured_digest("other height")}, "another extent"),
            ("movement_scene", h.SCENES[1], "Registered imperial"),
            ("anchors", {}, "coordinate anchors disagree"),
            ("map_rwm_sha256", "0" * 64, "engine and cache"),
        ):
            with self.subTest(field=field):
                d = review()
                d[field] = value
                with self.assertRaisesRegex(ValueError, reason):
                    h.review_exclusions(d)

    def test_mismatched_crosswalk_town_refused(self):
        maps, colors, markers = inputs()
        markers[h.TOWN] = (h.BLACK, 123, "Other")
        with self.assertRaisesRegex(ValueError, "Tulisurgium marker join"):
            screen(maps, colors, markers, set())

    def test_dual_scene_placed_actor_retained_and_bad_coordinate_refused(self):
        for name in h.SCENES:
            body = f"campaign {name}\nstart_date 1180 summer\nregion Tulisurgium_Province\n".encode()
            self.assertEqual(h.scene_geometry(body, name), set())
            self.assertEqual(h.scene_geometry(body + b"character Egbart, general, x 2474, y 1132\n", name),
                             {ACTOR})
            with self.assertRaisesRegex(ValueError, "Unparsed placed record"):
                h.scene_geometry(body+b"character Egbart\n", name)

    def test_reader_checks_full_digest_and_bottom_origin(self):
        w, height = 4, 3
        header = bytes((0, 0, 2)) + bytes(9) + struct.pack("<HHBB", w, height, 24, 0)
        raw = header + bytes(range(36))
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / h.REGIONS
            path.write_bytes(raw)
            with patch.dict(h.SHAPES, {h.REGIONS: (w, height)}), patch.dict(h.WINDOWS, {h.REGIONS: (1, 0, 2, 1)}):
                raster = h.read_layer(path, checksum(raw))
                self.assertEqual(raster[1, 0], bytes((3, 4, 5)))
                self.assertEqual(raster[2, 1], bytes((18, 19, 20)))
                with self.assertRaisesRegex(ValueError, "SHA-256 differs"):
                    h.read_layer(path, measured_digest("other"))
                changed = raw[:17] + b"\x20" + raw[18:]
                path.write_bytes(changed)
                with self.assertRaisesRegex(ValueError, "origin differs"):
                    h.read_layer(path, checksum(changed))

    def test_receipt_missing_fails_closed_on_cli_without_receiver_reads(self):
        args = ["harz", "--mod-root", "ignored", "--runtime-crosswalk", "ignored"]
        output = io.StringIO()
        with patch("sys.argv", args), patch("sys.stdout", output):
            self.assertEqual(h.main(), 2)
        result = json.loads(output.getvalue())
        self.assertEqual((result["status"], result["eligible_count"], result["writes"]), ("HOLD", 0, 0))

    def test_cli_acceptance_then_receiver_scene_hash_refusal(self):
        maps, _, _ = inputs()
        args = ["harz"]
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            cw = root / h.CROSSWALK
            row = {"index": 890, "active": True, "rgb": list(reversed(LAND)),
                   "city_game_xy": list(h.TOWN), "ports_game_xy": [], "region": "Tulisurgium_Province",
                   "current_coordinate_frame": h.FRAME}
            body = json.dumps([row]).encode()
            cw.write_bytes(body)
            for name in h.SCENES:
                path = root / h.CAMPAIGNS / name / "descr_strat.txt"
                path.parent.mkdir(parents=True)
                path.write_bytes(f"campaign {name}\nstart_date 1180 summer\nregion Tulisurgium_Province\n".encode())
            review_path = root / "review.json"
            with patch.dict(h.PINS, {h.CROSSWALK: checksum(body)}):
                doc = review()
                doc["scene_sha256"] = {
                    name: checksum((root / h.CAMPAIGNS / name / "descr_strat.txt").read_bytes())
                    for name in h.SCENES
                }
                raw = json.dumps(doc).encode()
                review_path.write_bytes(raw)
                args += ["--mod-root", temp, "--runtime-crosswalk", str(cw), "--review", str(review_path),
                         "--review-sha256", checksum(raw)]
                with patch.multiple(h, ARCHIVE_REGION_WINDOW=h.crop_digest(maps[h.REGIONS]),
                                    FEATURE_WINDOW=h.crop_digest(maps[h.FEATURES])), \
                        patch.object(h, "read_layer", side_effect=lambda path, _: maps.get(path.name, {})):
                    with patch("sys.argv", args), patch("sys.stdout", (out := io.StringIO())):
                        self.assertEqual(h.main(), 0)
                    self.assertIn(list(CONTROL), json.loads(out.getvalue())["eligible_logical_xy"])
                    path.write_bytes(path.read_bytes() + b"; test mutation\n")
                    with patch("sys.argv", args), patch("sys.stdout", (out := io.StringIO())):
                        self.assertEqual(h.main(), 2)
                    result = json.loads(out.getvalue())
                    self.assertIn("SHA-256 differs", result["reason"])
                    self.assertEqual(result["eligible_count"], 0)


if __name__ == "__main__":
    unittest.main()

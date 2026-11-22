from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

import harz_relief_preview as v
import harz_preflight as p


class HarzPreview(unittest.TestCase):
    def test_registration_from_both_corners_to_tile_centres(self):
        self.assertEqual(v.HIGH, (4918, 2248, 4972, 2282))
        self.assertEqual(len(v.CORE), 75)
        self.assertEqual(len(p.BLOCK_CELLS), 459)
        self.assertEqual(v.screen_xy((2459, 1140), 10, 20, 16), (10, 20))
        self.assertEqual(v.screen_xy((2485, 1124), 10, 20, 16), (426, 276))
        self.assertEqual(v.tile_values(dict.fromkeys(p.cells(v.HIGH), 0) | {(4945, 2255): 123})[p.TOWN], 123)
        self.assertEqual(v.incident_tiles((4944, 2254)), {(2471,1126), (2471,1127), (2472,1126), (2472,1127)})

    def test_hgt_preview_has_one_shared_scale_and_immutable_borders(self):
        nodes = p.cells(v.HIGH)
        center = (4945, 2265)
        high = dict.fromkeys(nodes, struct.pack("<f", 150))
        high[center] = struct.pack("<f", 250)
        tga = dict.fromkeys(nodes, b"\x01\x01\x01")
        allowed = {(x, y) for y in range(1131, 1134) for x in range(2471, 2474)}
        before, after = v.sculpt(high, tga, allowed)
        self.assertGreater(after[center], before[center])
        self.assertLessEqual(after[center]-before[center], .5*v.CODE+.0001)
        self.assertEqual({xy for xy in nodes if before[xy] != after[xy]}, {center})
        self.assertTrue(all(before[xy] == after[xy] for xy in v.tile_high(p.TOWN)))
        boundary = {xy for xy in nodes if not v.incident_tiles(xy) <= allowed}
        self.assertTrue(all(before[xy] == after[xy] for xy in boundary))
        tga[center] = b"\xff\x00\x00"
        self.assertEqual(*v.sculpt(high, tga, allowed))
        self.assertEqual(high[center], struct.pack("<f", 250))

    def test_render_includes_shared_perimeter_and_off_centre_node(self):
        changed_corner = (4944,2264)
        dummy = {"protected_xy":list(p.RIVER),
                 "relief_high":[[xy, 100, 101 if xy == changed_corner else 100]
                                for xy in p.row_major(p.cells(v.HIGH))]}
        text = v.svg(dummy)
        tree = ET.fromstring(text)
        ns = {"s":"http://www.w3.org/2000/svg"}
        self.assertEqual(len(tree.findall(".//s:clipPath", ns)),3)
        self.assertIn("High-node delta 0–1.00",text)
        self.assertIn("Shared height scale 100.00–101.00",text)
        self.assertIn("zero admitted cells",text)

    def test_missing_high_node_and_nonfinite_height_hold(self):
        high = dict.fromkeys(p.cells(v.HIGH), struct.pack("<f", 150))
        tga = dict.fromkeys(high, b"\x02\x02\x02")
        high.pop((4918,2248))
        with self.assertRaisesRegex(ValueError,"extent"):
            v.sculpt(high, tga, set())
        high[4918,2248] = struct.pack("<f", float("nan"))
        with self.assertRaisesRegex(ValueError,"Nonfinite"):
            v.sculpt(high, tga, set())

    def test_archive_geometry_excludes_river_and_town_and_refuses_flip(self):
        regions = dict.fromkeys(p.BLOCK_CELLS, b"\x01\x02\x03")
        features = dict.fromkeys(p.BLOCK_CELLS, p.BLACK)
        regions[p.TOWN] = p.BLACK
        for xy in p.RIVER:
            features[xy] = p.BLUE
        marks = {p.TOWN:(p.BLACK,890,"Tulisurgium_Province")}
        with patch.object(p,"ARCHIVE_REGION_WINDOW",p.crop_digest(regions)), \
             patch.object(p,"FEATURE_WINDOW",p.crop_digest(features)):
            protected, support = v.checked_geometry(regions,features,{b"\x01\x02\x03":890},marks,set())
            self.assertTrue(p.RIVER <= protected)
            self.assertTrue(p.around(p.TOWN,2) <= protected)
            self.assertFalse(protected & support)
            features[2484,1140],features[2484,1124] = p.BLACK,p.BLUE
            with self.assertRaisesRegex(ValueError,"feature window differs"):
                v.checked_geometry(regions,features,{b"\x01\x02\x03":890},marks,set())

    def test_read_only_stdout_is_deterministic_and_grids_are_held(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            unchanged = root/"map_heights.hgt"
            unchanged.write_bytes(b"fixture")
            before = (unchanged.read_bytes(),unchanged.stat().st_mtime_ns,set(root.iterdir()))
            sample = {"protected_xy":list(p.RIVER), "admitted_cells":0}
            received = []
            for _ in range(2):
                out = io.StringIO()
                with patch.object(v,"audit",return_value=sample) as audit, redirect_stdout(out):
                    self.assertEqual(v.main(["--mod-root",temp,"--runtime-crosswalk",temp,"--archive-mask"]),0)
                self.assertTrue(audit.call_args.kwargs["archive_mask"])
                received.append(out.getvalue())
            self.assertEqual(received[0],received[1])
            self.assertIn('fill="url(#unknown)"', received[0])
            self.assertIn("No relief shown", received[0])
            ET.fromstring(received[0])
            self.assertEqual((unchanged.read_bytes(),unchanged.stat().st_mtime_ns,set(root.iterdir())),before)

    def test_pinned_reader_samples_raw_bottom_left_and_rejects_stale_file(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp)/p.HGT
            raw = struct.pack("<II4f", 2, 2, 1, 2, 3, 4)
            source.write_bytes(raw)
            with patch.dict(p.SHAPES,{p.HGT:(2,2)}):
                self.assertEqual(p.read_layer(source,sha256(raw).hexdigest(),window=(1,0,1,1)),
                                 {(1,0):struct.pack("<f",2),(1,1):struct.pack("<f",4)})
                with self.assertRaisesRegex(ValueError,"SHA-256 differs"):
                    p.read_layer(source,"a"*64,window=(1,0,1,1))

    def test_cli_without_scene_pins_creates_no_svg_and_reports_hold(self):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(v.main(["--mod-root",".","--runtime-crosswalk","missing"]),2)
        self.assertFalse(out.getvalue())
        self.assertEqual(json.loads(err.getvalue())["admitted_cells"],0)


if __name__ == "__main__":
    unittest.main()

"""Static tests for Vitoria #849, exact ownership scope, and unchanged defaults."""

import json
import os
from pathlib import Path
import re
import runpy
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import scene as opt
from receiver_prague_contract_v3 import faction_blocks


class VitoriaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(os.environ["DLVA_VITORIA_REVIEW_ROOT"])
        body_files = (opt.TARGET_MAP, opt.opening_sovereign.PROVIDER, opt.opening_sovereign.COMPONENT)
        cls.bodies = {p: (cls.root / p).read_bytes() for p in body_files}
        pair = runpy.run_path(str(cls.root / opt.PAIR))
        cls.base, pair_proof = pair["stage"](cls.root, scenario=opt.SCENARIO)
        cls.forward, cls.proof = opt.stage(cls.root, expectation=opt.EXPECTATION)
        _, cls.stock, _ = opt.render_opening_delta(cls.bodies)
        _, cls.default, _ = opt.render_opening_delta(
            cls.bodies, campaigns_scene=cls.base, campaigns_pin=pair_proof["campaigns_scene_pin"],
            opening_reference=opt.REFERENCE)
        _, cls.exported, _ = opt.render_opening_delta(
            cls.bodies, campaigns_scene=cls.forward, campaigns_pin=opt.opening_sovereign.fingerprint(cls.forward),
            opening_reference=opt.REFERENCE)
        cls.crosswalk = (cls.root / opt.CROSSWALK).read_bytes()
        edu = (cls.root / opt.EDU).read_bytes()
        cls.ctx = (
            set(faction_blocks(cls.default)), {u.strip().decode("cp1252") for u in
              re.findall(rb"(?m)^type[ \t]+([^\r\n]+)", edu)},
            json.loads((cls.root / opt.AI_MAP).read_bytes()),
            json.loads((cls.root / opt.AI_PROFILES).read_bytes()), (cls.root / opt.AI_DB).read_bytes(),
        )

    def test_default_gate_refuses_only_the_explicit_variation(self):
        old, before = opt.receiver_check(self.default, self.crosswalk, *self.ctx)
        with self.assertRaisesRegex(ValueError, "Nonblank crosswalk owner epoch differs"):
            opt.receiver_check(self.exported, self.crosswalk, *self.ctx)
        new, after = opt.receiver_check(self.exported, self.crosswalk, *self.ctx,
                                        expectation=opt.EXPECTATION, base=self.default)
        self.assertEqual(before, after)
        self.assertIn("Vitoria_Province", old["castile"]["settlement_regions"])
        self.assertNotIn("Vitoria_Province", new["castile"]["settlement_regions"])
        self.assertIn("Vitoria_Province", new["navarre"]["settlement_regions"])
        for faction, delta in (("castile", -1), ("navarre", 1)):
            for name in ("settlement_count", "character_headers", "starting_unit_records"):
                self.assertEqual(new[faction][name], old[faction][name] + delta)
        for faction in old.keys() - {"castile", "navarre"}:
            self.assertEqual(old[faction], new[faction])

    def test_equal_old_bytes_except_two_relocated_records(self):
        for exported, old, new in ((False, self.base, self.forward), (True, self.default, self.exported)):
            offset = 8 if exported else 0
            s, e, a, b, _, _ = (i + offset for i in opt.BOUNDS)
            before, after = faction_blocks(old), faction_blocks(new)
            town, army = old[s:e], old[a:b]
            self.assertIn(b"region Vitoria_Province", town)
            self.assertIn(b"faction_creator castile", town)
            self.assertIn(b"Alvaro, general, male, age 20, x 2340, y 977", army)
            self.assertIn(b"Peasants\t\texp 0 armour 0 weapon_lvl 0", army)
            for record in (town, army):
                self.assertEqual(old.count(record), 1)
                self.assertEqual(new.count(record), 1)
                self.assertIn(record, before["castile"])
                self.assertIn(record, after["navarre"])
                old = old.replace(record, b"", 1)
                new = new.replace(record, b"", 1)
            self.assertEqual(old, new)
        self.assertEqual(opt.replay(self.forward, inverse=True), self.base)
        self.assertEqual(opt.replay(self.exported, exported=True, inverse=True), self.default)

    def test_compose_only_on_published_pair_and_preserve_granada_and_fe48(self):
        opt.receiver_check(self.stock, self.crosswalk, *self.ctx)
        with self.assertRaisesRegex(ValueError, "Vitoria scene preimage"):
            opt.replay(self.stock, exported=True)
        old, after = faction_blocks(self.default), faction_blocks(self.exported)
        self.assertEqual(old["almohads"], after["almohads"])
        for expected in (
            b"region Granada_Province", b"region Malaga_Province", b"region Almeria_Province",
            b"Jalaf, general, male, age 20, x 2350, y 878",
            b"Miswar, general, male, age 20, x 2368, y 872",
            b"Aban, general, male, age 20, x 2339, y 870",
            b"Aban, general, male, age 20, x 2323, y 810",
        ):
            self.assertEqual(after["almohads"].count(expected), 1)
        pkg = (self.root / "PACKAGE-CONTENTS.json").read_bytes()
        self.assertNotIn(b"symbol48_almohads", pkg)
        self.assertNotIn(b"vitoria849-imperial-opt-in-v1", pkg)

    def test_no_repaint_marker_and_region_support(self):
        raster = (self.root / opt.MAP).read_bytes()
        opt.verify(raster, opt.PROTECTED[opt.MAP], "unchanged region raster")
        header = struct.unpack("<BBBHHBHHHHBB", raster[:18])
        self.assertEqual(header, (0, 0, 2, 0, 0, 0, 0, 0, 3400, 1540, 24, 0))
        def rgb(x, y):
            offset = 18 + (y * 3400 + x) * 3
            return list(raster[offset:offset + 3][::-1])
        self.assertEqual(rgb(2340, 977), [0, 0, 0])
        for x, y in ((2339, 977), (2341, 977), (2340, 976), (2340, 978)):
            self.assertEqual(rgb(x, y), [6, 88, 192])

    def test_wrong_expectation_field_refused(self):
        for i, value in enumerate(("imperial-winter-1180", opt.EDITING, "848", "slave", "castile")):
            wrong = list(opt.EXPECTATION)
            wrong[i] = value
            with self.subTest(field=i), self.assertRaisesRegex(ValueError, "exact Imperial Summer 1180 Vitoria"):
                opt.receiver_check(self.exported, self.crosswalk, *self.ctx, expectation=tuple(wrong), base=self.default)

    def test_moved_actor_partial_change_stale_and_forged_crosswalk_refused(self):
        moved = self.exported.replace(b"x 2340, y 977", b"x 2341, y 977", 1)
        self.assertNotEqual(moved, self.exported)
        start, end, _, _, insert, _ = (i + 8 for i in opt.BOUNDS)
        partial = (self.default[:start] + self.default[end:insert] + self.default[start:end]
                   + self.default[insert:])
        for body in (moved, partial, self.default, self.forward):
            with self.subTest(size=len(body)), self.assertRaisesRegex(ValueError, "exact exported scene"):
                opt.receiver_check(body, self.crosswalk, *self.ctx, expectation=opt.EXPECTATION, base=self.default)
        with self.assertRaisesRegex(ValueError, "Vitoria scene preimage"):
            opt.replay(self.forward)
        rows = json.loads(self.crosswalk)
        next(row for row in rows if row["index"] == 849)["owner"] = "navarre"
        with self.assertRaisesRegex(ValueError, "historical crosswalk"):
            opt.receiver_check(self.exported, json.dumps(rows).encode(), *self.ctx,
                               expectation=opt.EXPECTATION, base=self.default)

    def test_other_owner_change_does_not_pass_vitoria_expectation(self):
        bad = self.exported.replace(b"faction navarre, comfortable smith", b"faction castile, comfortable smith", 1)
        self.assertNotEqual(bad, self.exported)
        with self.assertRaisesRegex(ValueError, "exact exported scene"):
            opt.receiver_check(bad, self.crosswalk, *self.ctx, expectation=opt.EXPECTATION, base=self.default)

    def test_protected_data_drift_refuses_staging(self):
        read = Path.read_bytes
        for relative, detail in ((opt.EDITING, "Ascendance_Editing"), (opt.PAIR, "iberia-paired-opening-v1")):
            def changed(path):
                result = read(path)
                return result + b" " if path == self.root / relative else result
            with self.subTest(path=relative), patch.object(Path, "read_bytes", changed):
                with self.assertRaisesRegex(ValueError, detail):
                    opt.stage(self.root, expectation=opt.EXPECTATION)

    def test_apply_and_undo_cli_and_keep_existing_output(self):
        with TemporaryDirectory() as temp:
            forward, undo = (Path(temp) / n for n in ("forward.txt", "undo.txt"))
            argv = [sys.executable, "-B", opt.__file__, "--root", str(self.root), "--expect-owner", *opt.EXPECTATION]
            subprocess.run(argv + ["--output-new", str(forward)], capture_output=True, check=True)
            proc = subprocess.run(argv + ["--output-new", str(forward)], capture_output=True)
            self.assertEqual(proc.returncode, 2)
            subprocess.run(argv + ["--restore-from", str(forward), "--output-new", str(undo)],
                           capture_output=True, check=True)
            self.assertEqual(forward.read_bytes(), self.forward)
            self.assertEqual(undo.read_bytes(), self.base)


if __name__ == "__main__":
    unittest.main()

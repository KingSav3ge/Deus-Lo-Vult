"""Offline owner, unit, collision, route and inverse checks for the Iberia pair."""

from bisect import bisect_right
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import receiver as pair
from receiver_prague_contract_v3 import inspect_current_scene


SECTION = re.compile(rb"(?m)^faction[ \t]+([a-z0-9_]+)[ \t]*,")
ACTOR = re.compile(rb"(?m)^character[ \t]+([^\r\n]+)\r?\narmy\r?\n(?:unit[^\r\n]+\r?\n)+\r?\n")


def owned_actors(scene):
    sections = list(SECTION.finditer(scene))
    offsets = [section.start() for section in sections]
    return [(sections[bisect_right(offsets, actor.start()) - 1][1],
             actor[1].partition(b",")[0], actor[1], actor[0]) for actor in ACTOR.finditer(scene)]


class IberiaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(os.environ["DLVA_IBERIA_REVIEW_ROOT"])
        cls.granada = runpy.run_path(str(cls.root / pair.GRANADA))
        cls.base, _ = cls.granada["stage"](cls.root, scenario=pair.SCENARIO)
        cls.final, cls.proof = pair.stage(cls.root, scenario=pair.SCENARIO)

    def test_only_two_settlements_two_armies_and_one_name_change(self):
        for exported in (False, True):
            before = self.export(self.base) if exported else self.base
            after = self.export(self.final) if exported else self.final
            bounds = (0, *(i + (8 if exported else 0) for i in pair.BOUNDARIES), len(before))
            expected = [before[bounds[i]:bounds[i+1]] for i in (3, 4, 6, 7)]
            updated = expected[:]
            for row, resident in ((2, 6), (3, 7)):
                old, new = pair.RESIDENT_PREFIXES[resident]
                self.assertTrue(updated[row].startswith(old))
                updated[row] = new + updated[row][len(old):]
                self.assertNotIn(b"sub_faction", updated[row].splitlines()[0])
            old_rest, new_rest = before, after
            for orig, moved in zip(expected, updated):
                self.assertEqual(before.count(orig), 1)
                self.assertEqual(after.count(moved), 1)
                self.assertEqual(list(SECTION.finditer(before, 0, before.index(orig)))[-1][1], b"slave")
                self.assertEqual(list(SECTION.finditer(after, 0, after.index(moved)))[-1][1], b"almohads")
                old_rest = old_rest.replace(orig, b"", 1)
                new_rest = new_rest.replace(moved, b"", 1)
            self.assertEqual(old_rest, new_rest)
            self.assertEqual(pair.replay(after, exported=exported, inverse=True), before)

    def export(self, scene):
        bodies = {n: (self.root / n).read_bytes() for n in
                  (pair.TARGET_MAP, pair.opening_sovereign.PROVIDER, pair.opening_sovereign.COMPONENT)}
        _, result, _ = pair.render_opening_delta(
            bodies, campaigns_scene=scene, campaigns_pin=pair.opening_sovereign.fingerprint(scene),
            opening_reference=pair.REFERENCE)
        return result

    def test_both_aban_records_and_single_valencia_leader_are_preserved(self):
        before, after = owned_actors(self.base), owned_actors(self.final)
        def by_place(rows, pos):
            found = [row for row in rows if row[2].endswith(pos)]
            self.assertEqual(len(found), 1)
            return found[0]
        for pos in (b"x 2323, y 810", b"x 2387, y 919", b"x 2350, y 878"):
            self.assertEqual(by_place(after, pos), by_place(before, pos))
        aban = by_place(after, b"x 2339, y 870")
        self.assertEqual(aban[0], b"almohads")
        self.assertEqual(aban[1], b"Aban")
        old, new = pair.RESIDENT_PREFIXES[7]
        old_aban = by_place(before, b"x 2339, y 870")[3]
        self.assertTrue(old_aban.startswith(old))
        self.assertEqual(aban[3], new + old_aban[len(old):])
        self.assertNotIn(b"sub_faction", aban[2])
        self.assertEqual(sum(row[0] == b"almohads" and
                             (row[1] == b"Aban" or b", Aban, general," in row[2]) for row in after), 2)
        aid = [row for row in after if row[0] == b"almohads" and
               (row[1] == b"A_id" or b", A_id," in row[2])]
        self.assertEqual(aid, [by_place(before, b"x 2387, y 919")])
        self.assertEqual(sum(row[0] == b"almohads" and b", leader," in row[2] for row in after), 1)
        miswar = by_place(after, b"x 2368, y 872")
        self.assertEqual(miswar[:2], (b"almohads", b"Miswar"))
        self.assertNotIn(b"sub_faction", miswar[2])

    def test_stock_consumer_keeps_native_totals_and_blank_crosswalk(self):
        cw = json.loads((self.root / self.granada["CROSSWALK"]).read_bytes())
        for index, name in [(118, "Almeria_Province"), (120, "Malaga_Province"), (778, "Granada_Province")]:
            self.assertEqual([(r["region"], r["owner"]) for r in cw if r["index"] == index], [(name, "")])
        edu = (self.root / self.granada["EDU"]).read_bytes()
        names = {m[1].strip().decode("cp1252") for m in re.finditer(rb"(?m)^type[ \t]+([^\r\n]+)", edu)}
        ids = {m[1].decode() for m in SECTION.finditer(self.base)}
        args = (ids, "slave", names, cw,
                json.loads((self.root / "Ascendance_AI/canonical_mapping.json").read_bytes()),
                json.loads((self.root / "Ascendance_AI/personalities.json").read_bytes()),
                (self.root / "authoring/current-source36/data/descr_campaign_ai_db_ex.xml").read_bytes())
        parent, a = inspect_current_scene(self.export(self.base), *args)
        after, b = inspect_current_scene(self.export(self.final), *args)
        expected = dict(a)
        expected["typed_character_subfaction_refs"] -= 2
        self.assertEqual(expected, b)
        self.assertEqual(tuple(b[k] for k in ("native_slots", "settlements", "character_headers", "unit_records")),
                         (93, 1613, 1616, 1628))
        for name, delta in (("almohads", 2), ("slave", -2)):
            for key in ("settlement_count", "character_headers", "starting_unit_records"):
                self.assertEqual(after[name][key], parent[name][key] + delta)
        self.assertEqual({k: v for k, v in parent.items() if k not in {"slave", "almohads"}},
                         {k: v for k, v in after.items() if k not in {"slave", "almohads"}})

    def test_almeria_only_lane_positive_controls(self):
        # The independent one-town result is an evidence control, not a paired input.
        for shift, parent, expected in (
            (0, self.base, (536270, "2b0dce774e7f7ded6318a535f8ee4f7dc86d89a7660361efcd36e0928eda4b24")),
            (8, self.export(self.base), (536278, "7c1be956f9c69a0718c76013b1525d849cd161030a970a5c73f33e601c7f7a7b")),
        ):
            i, j, s, e, _, a, u, _ = (n + shift for n in pair.BOUNDARIES)
            town = parent[s:e]
            captain = parent[a:u].replace(*pair.RESIDENT_PREFIXES[6], 1)
            control = parent[:i] + town + parent[i:j] + captain + parent[j:s] + parent[e:a] + parent[u:]
            pair.verify(control, expected, "independent Almería-only control")

    def test_double_apply_wrong_baseline_and_mixed_route_refused(self):
        for body in (self.final, self.base[:-1] + b"?", self.export(self.base)):
            with self.assertRaisesRegex(ValueError, "scene preimage"):
                pair.replay(body)
        with self.assertRaisesRegex(ValueError, "scene preimage"):
            pair.replay(self.base, inverse=True)
        with TemporaryDirectory() as work:
            dest = Path(work) / "candidate"
            original = [sys.executable, "-B", pair.__file__, "--root", str(self.root)]
            for args in (
                ["--scenario", "Ascendance_Editing", "--export-new", str(dest)],
                ["--scenario", pair.SCENARIO, "--export-new", str(dest), "--restore-from", str(dest)],
                ["--scenario", pair.SCENARIO, "--export-new", str(dest), "--campaigns-scene", str(dest)],
            ):
                cmd = subprocess.run(original + args, text=True, capture_output=True)
                self.assertEqual(cmd.returncode, 2, cmd.stdout)
                self.assertFalse(dest.exists())

    def test_rejected_pair_partial_correction_and_unrelated_drift_refused(self):
        for exported, exact in ((False, self.final), (True, self.export(self.final))):
            stale = exact
            partial = []
            for name, coords in ((b"Miswar", b"2368, y 872"), (b"Aban", b"2339, y 870")):
                header = b"character\t" + name + b", general, male, age 20, x " + coords
                self.assertEqual(exact.count(header), 1)
                contaminated = header.replace(b"character\t", b"character\tsub_faction almohads, ", 1)
                partial.append(exact.replace(header, contaminated, 1))
                stale = stale.replace(header, contaminated, 1)
            expected_stale = (
                (536300, "36e5b64e34b8a52c6dc7d6748b33195e1535c07c230193cba248891c9074d2cc")
                if exported else
                (536292, "cf8dfdf4c6d0606f36820b6ef34c827649017a20713b3c527818e23ae3998612")
            )
            pair.verify(stale, expected_stale, "previous rejected source-layer pair")
            drift = exact.replace(b"x 2387, y 919", b"x 2388, y 919", 1)
            self.assertNotEqual(drift, exact)
            for body in (stale, *partial, drift):
                for inverse in (False, True):
                    with self.subTest(exported=exported, inverse=inverse, size=len(body)):
                        with self.assertRaisesRegex(ValueError, "scene preimage"):
                            pair.replay(body, exported=exported, inverse=inverse)

    def test_replay_output_and_inverse_cli(self):
        with TemporaryDirectory() as work:
            staged, restored = (Path(work) / n for n in ("paired", "restored"))
            argv = [sys.executable, "-B", pair.__file__, "--root", str(self.root), "--scenario", pair.SCENARIO]
            subprocess.run(argv + ["--output-new", str(staged)], capture_output=True, check=True)
            subprocess.run(argv + ["--restore-from", str(staged), "--output-new", str(restored)],
                           capture_output=True, check=True)
            self.assertEqual(staged.read_bytes(), self.final)
            self.assertEqual(restored.read_bytes(), self.base)


if __name__ == "__main__":
    unittest.main()

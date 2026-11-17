import copy
import json
from pathlib import Path
import tempfile
import unittest

import mosul_succession as m

ROOT = Path(__file__).parent


class MosulSuccessionTests(unittest.TestCase):
    def setUp(self):
        self.raw = (ROOT / "fixture.json").read_bytes()
        self.f = m.load_fixture(self.raw)

    def test_exact_held_roles_and_null_native_targets(self):
        r = m.report(self.f)
        self.assertEqual(r["selected_native_epoch"], "Alpha 0.6")
        self.assertIsNone(r["native_actor_mapping"])
        self.assertIsNone(r["native_heir_payload"])
        self.assertIsNone(r["native_ownership_component"])
        self.assertIsNone(r["engine_event_day"])
        self.assertEqual(r["current_mosul_carriers"]["actors"][0]["header"],
                         "character\tAbi, named character, male, leader, age 35, x 3035, y 863")
        self.assertTrue(all(p["source_actor_binding"] is None for p in r["historical_roles"].values()))

    def test_brother_not_minor_son_is_the_historical_mosul_successor(self):
        f = copy.deepcopy(self.f)
        f["historical_roles"]["Izz al-Din Masud"]["relationship_to_Ghazi_II"] = "son"
        with self.assertRaisesRegex(ValueError, "adult brother"):
            m.validate_policy(f)

    def test_qaymaz_administration_is_not_dynastic_rulership(self):
        f = copy.deepcopy(self.f)
        f["historical_roles"]["Mujahid al-Din Qaymaz"]["is_dynastic_successor_to_Mosul"] = True
        with self.assertRaisesRegex(ValueError, "administration"):
            m.validate_policy(f)

    def test_sanjar_separate_grant_does_not_make_him_mosul_successor(self):
        f = copy.deepcopy(self.f)
        f["historical_roles"]["Muizz al-Din Sanjar Shah"]["is_selected_successor_to_Mosul"] = True
        with self.assertRaisesRegex(ValueError, "separate Cizre grant"):
            m.validate_policy(f)

    def test_no_exact_cizre_possession_date_or_selected_owner(self):
        for key, value in [("grant_possession_date", "1180-06-29"), ("selected_historical_owner", "zengids_mosul")]:
            f = copy.deepcopy(self.f)
            f["cizre"][key] = value
            with self.assertRaises(ValueError):
                m.validate_policy(f)

    def test_generic_actor_cannot_be_renamed_repurposed_or_reflagged(self):
        f = copy.deepcopy(self.f)
        f["historical_roles"]["Sayf al-Din Ghazi II"]["source_actor_binding"] = "Abi"
        with self.assertRaisesRegex(ValueError, "repurpose"):
            m.validate_policy(f)
        f = copy.deepcopy(self.f)
        f["native_heir_payload"] = "heir"
        with self.assertRaisesRegex(ValueError, "native payloads"):
            m.validate_policy(f)

    def test_scene_owner_is_not_creator_or_base_faction(self):
        scene = (b"faction slave, balanced smith\nsettlement\n{\nregion Cizre_Province\nfaction_creator mongols\n}\n"
                 b"faction mongols, balanced smith\ndead_until_resurrected\n")
        self.assertEqual(m.owner_of_region(scene, "Cizre_Province"), "slave")
        f = copy.deepcopy(self.f)
        f["cizre"]["scene_native_owner"] = "mongols"
        with self.assertRaisesRegex(ValueError, "creator/base"):
            m.validate_policy(f)

    def test_changed_base_fixture_or_native_body_is_refused(self):
        with self.assertRaisesRegex(ValueError, "Unreviewed fixture"):
            m.load_fixture(self.raw + b" ")
        f = copy.deepcopy(self.f)
        f["base_commit"] = "old"
        with self.assertRaisesRegex(ValueError, "Wrong exact base"):
            m.validate_policy(f)
        with tempfile.TemporaryDirectory(prefix="mosul-wrong-input-") as folder:
            p = Path(folder) / "wrong.txt"
            p.write_bytes(b"unrelated scene")
            local = {"paths": {role: str(p) for role in self.f["native_input_pins"]}}
            with self.assertRaisesRegex(ValueError, "Wrong exact native input"):
                m.verify_local(self.f, local)


if __name__ == "__main__":
    unittest.main()

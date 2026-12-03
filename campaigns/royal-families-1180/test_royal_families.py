"""Tests for apply_royal_families.py and validate_output.py (synthetic fixtures)."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
APPLY = HERE / "apply_royal_families.py"
VALIDATE = HERE / "validate_output.py"

STRAT = """playable
\tengland
end
faction england, balanced smith
ai_label\t\tasc_england
settlement
{
\tlevel town
\tregion London_Province
}

character\tHenry of_Normandy, named character, male, leader, age 47, x 10, y 20
army
unit\t\tNE Bodyguard\t\t\t\texp 1 armour 0 weapon_lvl 0

character\tRobert, general, male, age 30, x 11, y 21
army
unit\t\tPeasants\t\texp 0 armour 0 weapon_lvl 0

faction france, balanced smith
character\tLouis, named character, male, leader, age 59, x 30, y 40
army
unit\t\tNE Bodyguard\t\t\t\texp 1 armour 0 weapon_lvl 0

script
campaign_script.txt
"""

NAMES = """faction: england
\tcharacters
\t\tHenry
\tsurnames
\t\tof_Normandy
\twomen
\t\tMatilda

faction: france
\tcharacters
\t\tLouis
\tsurnames
\t\tCapet
\twomen
\t\tAdele
"""

FAMILIES = {
    "schema": "dlva-royal-families/1",
    "display": {},
    "factions": {
        "england": {"members": [
            {"name": "Henry Plantagenet", "role": "leader", "age": 47, "place": "leader"},
            {"name": "Richard Plantagenet", "role": "heir", "age": 22, "place": "general"},
            {"name": "Geoffrey Plantagenet", "role": "family", "age": 21, "place": "city"},
            {"name": "Eleanor", "role": "record", "gender": "female", "age": 57},
            {"name": "John Plantagenet", "role": "child", "age": 13},
        ], "relatives": [["Henry Plantagenet", "Eleanor", "Richard Plantagenet", "Geoffrey Plantagenet", "John Plantagenet"]]},
    },
}


def names_txt(keys):
    return ("﻿" + "\r\n".join("{%s}%s" % (k, k) for k in keys)).encode("utf-16-le")


class ApplyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "descr_strat.txt").write_text(STRAT, encoding="latin-1")
        (self.tmp / "descr_names.txt").write_text(NAMES, encoding="latin-1")
        (self.tmp / "names.txt").write_bytes(names_txt(["Henry", "of_Normandy", "Louis"]))
        (self.tmp / "F.json").write_text(json.dumps(FAMILIES))

    def run_apply(self, out, fam="F.json", strat="descr_strat.txt", extra=()):
        return subprocess.run([sys.executable, str(APPLY), "--families", str(self.tmp / fam),
                               "--strat", str(self.tmp / strat), "--descr-names", str(self.tmp / "descr_names.txt"),
                               "--names-txt", str(self.tmp / "names.txt"), "--out", str(self.tmp / out), *extra],
                              capture_output=True, text=True)

    def test_apply_and_validate(self):
        r = self.run_apply("out")
        self.assertEqual(r.returncode, 0, r.stderr)
        s = (self.tmp / "out" / "descr_strat.txt").read_text(encoding="latin-1")
        self.assertIn("character\tHenry Plantagenet, named character, male, leader, age 47, x 10, y 20", s)
        self.assertIn("character\tRichard Plantagenet, named character, male, heir, age 22, x 11, y 21\narmy\nunit\t\tNE Bodyguard", s)
        self.assertIn("character\tGeoffrey Plantagenet, named character, male, age 21, x 10, y 20", s)
        self.assertIn("character_record\tJohn Plantagenet, male, age 13, alive, never_a_leader", s)
        self.assertIn("relative\tHenry Plantagenet, Eleanor, Richard Plantagenet, Geoffrey Plantagenet, John Plantagenet, end", s)
        # records come after every england character and before france
        self.assertLess(s.index("Geoffrey Plantagenet, named"), s.index("character_record\tEleanor"))
        self.assertLess(s.index("relative\t"), s.index("faction france"))
        # france untouched
        self.assertIn("character\tLouis, named character, male, leader, age 59, x 30, y 40", s)
        n = (self.tmp / "out" / "descr_names.txt").read_text(encoding="latin-1")
        self.assertIn("\t\tPlantagenet", n)
        self.assertIn("\t\tEleanor", n)
        t = (self.tmp / "out" / "names-0.txt").read_bytes().decode("utf-16")
        self.assertIn("{Plantagenet}Plantagenet", t)
        self.assertEqual(t.count("{Henry}"), 1)
        v = subprocess.run([sys.executable, str(VALIDATE), str(self.tmp / "out"), "--families", str(self.tmp / "F.json")],
                           capture_output=True, text=True)
        self.assertEqual(v.returncode, 0, v.stdout + v.stderr)

    def test_refuses_existing_output(self):
        (self.tmp / "out").mkdir()
        r = self.run_apply("out")
        self.assertEqual(r.returncode, 2)
        self.assertIn("exists", r.stderr)

    def test_refuses_second_application(self):
        self.assertEqual(self.run_apply("out").returncode, 0)
        (self.tmp / "again.txt").write_bytes((self.tmp / "out" / "descr_strat.txt").read_bytes())
        r = self.run_apply("out2", strat="again.txt")
        self.assertEqual(r.returncode, 2)

    def test_refuses_relative_to_unknown_member(self):
        bad = json.loads(json.dumps(FAMILIES))
        bad["factions"]["england"]["relatives"][0].append("Nobody")
        (self.tmp / "bad.json").write_text(json.dumps(bad))
        r = self.run_apply("out", fam="bad.json")
        self.assertEqual(r.returncode, 2)
        self.assertIn("Nobody", r.stderr)

    def test_refuses_minor_on_map(self):
        bad = json.loads(json.dumps(FAMILIES))
        bad["factions"]["england"]["members"][1]["age"] = 14
        (self.tmp / "bad.json").write_text(json.dumps(bad))
        self.assertEqual(self.run_apply("out", fam="bad.json").returncode, 2)

    def test_falls_back_to_city_when_no_general(self):
        bad = json.loads(json.dumps(FAMILIES))
        bad["factions"]["england"]["members"].insert(2, {"name": "William Marshal", "role": "notable", "age": 33, "place": "general"})
        (self.tmp / "more.json").write_text(json.dumps(bad))
        r = self.run_apply("out", fam="more.json")
        self.assertEqual(r.returncode, 0, r.stderr)
        s = (self.tmp / "out" / "descr_strat.txt").read_text(encoding="latin-1")
        self.assertIn("character\tWilliam Marshal, named character, male, age 33, x 10, y 20", s)

    def test_refresh_rewrites_family_lines_only(self):
        self.assertEqual(self.run_apply("out").returncode, 0)
        (self.tmp / "installed.txt").write_bytes((self.tmp / "out" / "descr_strat.txt").read_bytes())
        fix = json.loads(json.dumps(FAMILIES))
        m = fix["factions"]["england"]["members"]
        m[1]["age"] = 23
        m.append({"name": "Joan", "role": "child", "gender": "female", "age": 14})
        fix["factions"]["england"]["relatives"][0].append("Joan")
        (self.tmp / "fix.json").write_text(json.dumps(fix))
        r = self.run_apply("out2", fam="fix.json", strat="installed.txt", extra=["--refresh"])
        self.assertEqual(r.returncode, 0, r.stderr)
        s = (self.tmp / "out2" / "descr_strat.txt").read_text(encoding="latin-1")
        self.assertIn("character\tRichard Plantagenet, named character, male, heir, age 23, x 11, y 21", s)
        self.assertEqual(s.count("character_record\tEleanor"), 1)
        self.assertIn("character_record\tJoan, female, age 14, alive, never_a_leader", s)
        self.assertEqual(s.count("relative\t"), 1)
        self.assertIn("Geoffrey Plantagenet, Joan, John Plantagenet, end", s)  # eldest first
        self.assertLess(s.index("relative\t"), s.index("faction france"))
        # refresh never adds map characters
        fix["factions"]["england"]["members"].append({"name": "Hugh Bigod", "role": "notable", "age": 40, "place": "general"})
        (self.tmp / "fix2.json").write_text(json.dumps(fix))
        r = self.run_apply("out3", fam="fix2.json", strat="installed.txt", extra=["--refresh"])
        self.assertEqual(r.returncode, 2)
        self.assertIn("Hugh Bigod", r.stderr)

    def test_refresh_promotes_general_by_tile(self):
        self.assertEqual(self.run_apply("out", fam="F.json").returncode, 0)
        # fixture: Robert (general at 11,21) is promoted by the first apply; add another general
        s = (self.tmp / "out" / "descr_strat.txt").read_text(encoding="latin-1")
        s = s.replace("character_record", "character\tOdo, general, male, age 20, x 12, y 22\narmy\nunit\t\tPeasants\t\texp 0 armour 0 weapon_lvl 0\n\ncharacter_record", 1)
        (self.tmp / "inst.txt").write_text(s, encoding="latin-1")
        fix = json.loads(json.dumps(FAMILIES))
        fix["factions"]["england"]["members"].append({"name": "William Marshal", "role": "notable", "age": 33, "place": "xy:12,22"})
        (self.tmp / "fx.json").write_text(json.dumps(fix))
        r = self.run_apply("out2", fam="fx.json", strat="inst.txt", extra=["--refresh"])
        self.assertEqual(r.returncode, 0, r.stderr)
        o = (self.tmp / "out2" / "descr_strat.txt").read_text(encoding="latin-1")
        self.assertIn("character\tWilliam Marshal, named character, male, age 33, x 12, y 22\narmy\nunit\t\tNE Bodyguard", o)
        self.assertLess(o.index("William Marshal, named"), o.index("character_record"))




class FamilyOrderTests(unittest.TestCase):
    def test_bottom_up_and_dead_age(self):
        import family_order
        L = ["faction x, balanced smith",
             "character\tBela Arpad, named character, male, leader, age 32, x 1, y 1",
             "character_record\tGeza II, male, age 32, dead 18, never_a_leader",
             "character_record\tEufrozina, female, age 44, dead 7, never_a_leader",
             "character_record\tAgnes, female, age 26, alive, never_a_leader",
             "character_record\tImre Arpad, male, age 6, alive, never_a_leader",
             "relative\tGeza II, Eufrozina, Bela Arpad, end",
             "relative\tBela Arpad, Agnes, Imre Arpad, end"]
        before, after, warns, renamed, changed = family_order.fix_lines(L, dead_age_at_death=True)
        self.assertTrue(any("Bela Arpad not found" in p for p in before))
        self.assertEqual(after, [])
        self.assertIn("age 50, dead 18", L[2])
        self.assertEqual(L[6], "relative\tBela Arpad, Agnes, Imre Arpad, end")
        self.assertEqual(L[7], "relative\tGeza II, Eufrozina, Bela Arpad, end")


if __name__ == "__main__":
    unittest.main()

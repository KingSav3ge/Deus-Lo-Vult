"""Synthetic checks for the opening unit-card evidence contract."""

from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools import verify_opening_unit_cards as check


SCENE = b"""campaign imperial_campaign
playable
    castile
    leon
end
unlockable
end
nonplayable
    spain
end
start_date 1180 summer

faction castile, religious caesar
character Alonso, general, male, age 20, x 1, y 2
army
unit Peasants exp 0 armour 0 weapon_lvl 0
unit Peasants exp 0 armour 0 weapon_lvl 0

faction leon, religious caesar
character Pedro, general, male, age 29, x 3, y 4
army
unit Peasants exp 0 armour 0 weapon_lvl 0

faction spain, religious caesar
dead_until_resurrected
"""
EDU = b"type Peasants\ndictionary Peasants ; P\xe9asants\nownership castile, leon\n"
CASTILE_CARD = "data/ui/units/castile/#Peasants.tga"
CASTILE_INFO = "data/ui/unit_info/castile/Peasants_info.tga"
LEON_CARD = "data/ui/units/leon/#Peasants.tga"
LEON_INFO = "data/ui/unit_info/leon/Peasants_info.tga"
FILE = b"pinned synthetic artwork"


class OpeningCardTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.inputs = {"descriptor": b"faction castile\nfaction leon\nfaction spain\n",
                       "scene": SCENE, "edu": EDU}
        for role, path in check.INPUTS.items():
            self.write(path, self.inputs[role])

    def write(self, path, body):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(body)

    def evidence(self, files=None, aliases=None, inventory_scope=None):
        value = {
            "schema": "dlva-opening-unit-cards/1",
            "inputs": {role: check.pin(body) for role, body in self.inputs.items()},
            "files": files or {},
            "aliases": aliases or {},
        }
        if inventory_scope is not None:
            value["inventory_scope"] = inventory_scope
        return json.dumps(value).encode()

    def routes(self, report):
        return {(r["faction"], r["role"]): r for r in report["opening_routes"]}

    def test_four_states_company_dedup_and_all_declared_folders(self):
        self.write(CASTILE_CARD.lower(), FILE)
        self.write(LEON_INFO, FILE)
        report = check.report(self.root, self.evidence(
            files={CASTILE_CARD: check.pin(FILE)},
            aliases={LEON_CARD: CASTILE_CARD},
            inventory_scope="complete",
        ))
        rows = self.routes(report)
        self.assertEqual(report["expected_faction_folders"], 6)
        self.assertSetEqual({item["path"] for item in report["folder_issues"]}, {
            "data/ui/units/leon", "data/ui/unit_info/castile",
            "data/ui/units/spain", "data/ui/unit_info/spain",
        })
        self.assertEqual(rows["castile", "units"]["status"], "proven_mod_local_file")
        self.assertEqual(rows["castile", "units"]["observed_path"], CASTILE_CARD.lower())
        self.assertEqual(rows["castile", "units"]["companies"], 2)
        self.assertEqual(rows["castile", "unit_info"]["status"], "missing_path")
        self.assertEqual(rows["leon", "units"]["status"], "declared_shared_alias")
        self.assertEqual(rows["leon", "unit_info"]["status"], "missing_evidence")

    def test_declared_alias_cannot_replace_a_mismatched_direct_file(self):
        self.write(CASTILE_CARD, FILE)
        self.write(LEON_CARD, b"x" * len(FILE))
        evidence = self.evidence({CASTILE_CARD: check.pin(FILE), LEON_CARD: check.pin(FILE)},
                                 {LEON_CARD: CASTILE_CARD})
        row = self.routes(check.report(self.root, evidence))["leon", "units"]
        self.assertEqual(row["status"], "missing_evidence")
        self.assertEqual(row["reason"], "file hash differs from the pin")
        self.assertNotIn("alias_evidence", row)

    def test_alias_requires_exact_role_owner_and_a_verified_provider(self):
        report = check.report(self.root, self.evidence(aliases={LEON_CARD: CASTILE_CARD}))
        row = self.routes(report)["leon", "units"]
        self.assertEqual(row["status"], "missing_evidence")
        self.assertEqual(row["alias_evidence"]["status"], "missing_evidence")
        self.write(CASTILE_CARD, FILE)
        row = self.routes(check.report(self.root, self.evidence(aliases={LEON_CARD: CASTILE_CARD})))[
            "leon", "units"]
        self.assertEqual(row["status"], "missing_evidence")
        for donor in (CASTILE_INFO, CASTILE_CARD.replace("castile", "spain"), CASTILE_CARD.replace("Peasants", "Guard")):
            with self.subTest(donor=donor), self.assertRaisesRegex(ValueError, "same-unit"):
                check.report(self.root, self.evidence(aliases={LEON_CARD: donor}))
        with self.assertRaisesRegex(ValueError, "chained or cyclic"):
            check.report(self.root, self.evidence(aliases={LEON_CARD: CASTILE_CARD, CASTILE_CARD: LEON_CARD}))

    def test_stale_manifest_and_invalid_manifest_paths_refused(self):
        stale = self.evidence()
        self.write(check.INPUTS["edu"], EDU + b"\n")
        with self.assertRaisesRegex(ValueError, "pins do not match"):
            check.report(self.root, stale)
        self.write(check.INPUTS["edu"], EDU)
        with self.assertRaisesRegex(ValueError, "invalid inventory scope"):
            check.report(self.root, self.evidence(inventory_scope="installed"))
        for path in ("../#Peasants.tga", "data/ui/units/castile/../#Peasants.tga"):
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "invalid card path"):
                check.report(self.root, self.evidence(files={path: check.pin(FILE)}))
        with self.assertRaisesRegex(ValueError, "duplicate file pin"):
            check.report(self.root, self.evidence(files={
                CASTILE_CARD: check.pin(FILE), CASTILE_CARD.lower(): check.pin(FILE),
            }))

    def test_ambiguous_dictionary_and_absent_ownership_never_prove_a_path(self):
        edu = EDU.replace(b"castile, leon", b"castile") + b"type Levy\ndictionary peasants\nownership castile\n"
        self.inputs["edu"] = edu
        self.write(check.INPUTS["edu"], edu)
        self.write(CASTILE_CARD, FILE)
        rows = self.routes(check.report(self.root, self.evidence()))
        self.assertEqual(rows["castile", "units"]["reason"], "dictionary is ambiguous for this owner")
        self.assertIn("lacks an explicit EDU owner join", rows["leon", "units"]["reason"])
        self.assertTrue(all(r["status"] == "missing_evidence" and "path" not in r for r in rows.values()))

    def test_case_collision_and_lfs_pointer_are_not_proof(self):
        pointer = b"version https://git-lfs.github.com/spec/v1\noid sha256:" + b"0" * 64
        self.write(CASTILE_CARD, pointer)
        self.write(LEON_CARD, FILE)
        self.write(LEON_CARD.lower(), FILE)
        evidence = self.evidence(files={CASTILE_CARD: check.pin(pointer), LEON_CARD: check.pin(FILE)})
        rows = self.routes(check.report(self.root, evidence))
        self.assertEqual(rows["castile", "units"]["status"], "missing_evidence")
        self.assertIn("Git LFS pointer", rows["castile", "units"]["reason"])
        if len(list((self.root / "data/ui/units/leon").iterdir())) == 2:
            self.assertIn("case collision", rows["leon", "units"]["reason"])

    def test_cli_returns_gap_status_without_changing_the_root(self):
        path = self.root / "evidence.json"
        path.write_bytes(self.evidence())
        before = sorted(self.root.rglob("*"))
        with redirect_stdout(StringIO()) as stdout:
            status = check.main(["--root", str(self.root), "--manifest", str(path)])
        self.assertEqual(status, 1)
        result = json.loads(stdout.getvalue())
        self.assertIn("installation and engine lookup unverified", result["scope"])
        self.assertEqual(result["inventory_scope"], "partial")
        self.assertEqual(result["status_counts"], {"missing_evidence": 4})
        self.assertTrue(all(item["status"] == "missing_evidence" for item in result["folder_issues"]))
        self.assertEqual(sorted(self.root.rglob("*")), before)

    def test_cli_complete_local_paths_pass(self):
        for role in check.ROLES:
            (self.root / f"data/ui/{role}/spain").mkdir(parents=True)
        pins = {}
        for path in (CASTILE_CARD, CASTILE_INFO, LEON_CARD, LEON_INFO):
            self.write(path, FILE)
            pins[path] = check.pin(FILE)
        manifest = self.root / "evidence.json"
        manifest.write_bytes(self.evidence(files=pins))
        with redirect_stdout(StringIO()) as stdout:
            status = check.main(["--root", str(self.root), "--manifest", str(manifest)])
        self.assertEqual(status, 0)
        result = json.loads(stdout.getvalue())
        self.assertEqual(result["status_counts"], {"proven_mod_local_file": 4})
        self.assertEqual(result["folder_issues"], [])


if __name__ == "__main__":
    unittest.main()

import tempfile
import unittest
from pathlib import Path

from tools.verify_recruitment_religions import INPUTS, read_inputs, review

RELIGIONS = "religions\n{\n catholic\n orthodox\n}\n"
FACTIONS = "faction england\nculture northern_european\nfaction cilicia, spawned_on_event\nculture greek\n"
EDU = "type Border Archers\nownership england, greek\n"
REQUIRES = 'recruit_pool "Border Archers" 1 0.4 2 0 requires '
VALID = REQUIRES + "factions { england, cilicia, } and region_religion orthodox 60"


class RecruitmentReligionTests(unittest.TestCase):
    def audit(self, buildings=VALID, units=EDU, factions=FACTIONS, religions=RELIGIONS):
        return review(buildings, units, factions, religions)

    def test_explicit_faction_and_current_culture_join_with_ordered_alternative(self):
        result = self.audit(VALID + " or not region_religion catholic 25")
        self.assertEqual(result["gated_recruit_pools"], 1)
        self.assertEqual(result["religion_predicates"], 2)
        self.assertEqual(result["culture_covered_rows"], 1)
        self.assertEqual(result["rows"], [{
            "line": 1,
            "unit": "Border Archers",
            "factions": ["cilicia", "england"],
            "culture_covered": ["cilicia"],
            "religion_predicates": [
                {"connector": "and", "religion": "orthodox", "minimum": 60, "negated": False},
                {"connector": "or", "religion": "catholic", "minimum": 25, "negated": True},
            ],
        }])

    def test_comment_quoted_label_and_nonunit_recruitment_are_outside_scope(self):
        buildings = (
            '; ' + VALID.replace("orthodox", "unregistered") + '\n'
            'recruit_pool "The religion; archers" 1 1 1 0 requires factions { england, }\n'
            'agent merchant 0 requires factions { england, } and region_religion unregistered 1\n'
            + VALID + ' ; or region_religion unregistered 70\n'
        )
        result = self.audit(buildings)
        self.assertEqual(result["gated_recruit_pools"], 1)
        self.assertEqual(result["religion_predicates"], 1)
        self.assertEqual(result["rows"][0]["line"], 4)

    def test_undeclared_religion_refuses_case_mutation_or_unknown_alias(self):
        for replacement in ("byzantine_orthodox", "Orthodox"):
            with self.subTest(replacement=replacement), self.assertRaises(ValueError):
                self.audit(VALID.replace("orthodox", replacement))

    def test_missing_bad_threshold_and_unsupported_predicate_refuse(self):
        for gate in ("region_religion", "region_religion orthodox", "region_religion orthodox -1",
                     "region_religion orthodox 101", "region_religion orthodox 60.0",
                     "region_religion orthodox 60 extra", "faction_religion orthodox"):
            with self.subTest(gate=gate), self.assertRaisesRegex(ValueError, "malformed or unsupported"):
                self.audit(REQUIRES + "factions { england } and " + gate)

    def test_multiline_gate_refuses_instead_of_partially_scanning(self):
        candidate = VALID + "\n" + REQUIRES + "factions { england }\n; split gate\n and region_religion orthodox 60"
        with self.assertRaisesRegex(ValueError, "EDB line 4: multiline"):
            self.audit(candidate)

    def test_missing_duplicate_or_nonleading_allowlist_refuses(self):
        for body in ("region_religion orthodox 60",
                     "not factions { england } and region_religion orthodox 60",
                     "factions { england, england } and region_religion orthodox 60",
                     "factions { england } and factions { cilicia } and region_religion orthodox 60",
                     "factions { england,, } and region_religion orthodox 60"):
            with self.subTest(body=body), self.assertRaises(ValueError):
                self.audit(REQUIRES + body)

    def test_faction_registry_and_edu_ownership_are_independent_joins(self):
        with self.assertRaisesRegex(ValueError, "undeclared recruitment factions.*hre"):
            self.audit(VALID.replace("cilicia", "hre"))
        with self.assertRaisesRegex(ValueError, "missing from Border Archers EDU ownership.*cilicia"):
            self.audit(units=EDU.replace(", greek", ""))
        with self.assertRaisesRegex(ValueError, "unknown EDU ownership selectors.*hre"):
            self.audit(units=EDU.replace("greek", "hre"))
        with self.assertRaisesRegex(ValueError, "missing EDU unit Unknown Archers"):
            self.audit(VALID.replace("Border Archers", "Unknown Archers"))

    def test_ambiguous_native_or_edu_declarations_refuse(self):
        for inputs in ({"religions": RELIGIONS + RELIGIONS},
                       {"religions": RELIGIONS.replace("orthodox", "catholic")},
                       {"factions": FACTIONS + FACTIONS}, {"units": EDU + EDU},
                       {"units": EDU + "ownership cilicia\n"}):
            with self.subTest(inputs=inputs), self.assertRaises(ValueError):
                self.audit(**inputs)

    def test_pinned_readset_refuses_drift_before_parsing(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / INPUTS["religions"][0]
            path.parent.mkdir()
            path.write_bytes(RELIGIONS.encode())
            with self.assertRaisesRegex(ValueError, "Input differs from staging"):
                read_inputs(root, require_staging=True)


if __name__ == "__main__":
    unittest.main()

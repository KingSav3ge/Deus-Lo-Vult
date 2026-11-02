"""Regressions for dated place evidence and changing source-to-target map joins."""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("campaign_start_review", ROOT / "tools/review_campaign_start.py")
b = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(b)


class MergeContractTests(unittest.TestCase):
    def setUp(self):
        self.source = {key: {} for key in ["London", "York", "Winchester"]}
        self.target = {"Thames": {}, "North": {}}
        self.mapping = {"schema_version": 1, "source_crosswalk_sha256": "a" * 64,
                        "target_crosswalk_sha256": "b" * 64,
                        "groups": [{"target_region": "Thames", "members": ["London", "Winchester"]},
                                   {"target_region": "North", "members": ["York"]}]}

    def validate(self, mapping):
        return b.migration_groups(self.source, self.target, "a" * 64, "b" * 64, mapping)

    def test_explicit_complete_partition(self):
        self.assertEqual(len(self.validate(self.mapping)), 2)

    def test_changed_crosswalk_requires_migration(self):
        with self.assertRaisesRegex(ValueError, "explicit migration"):
            self.validate(None)

    def test_stale_migration_hash(self):
        self.mapping["target_crosswalk_sha256"] = "c" * 64
        with self.assertRaisesRegex(ValueError, "stale migration"):
            self.validate(self.mapping)

    def test_merged_away_source_cannot_disappear(self):
        self.mapping["groups"][0]["members"] = ["London"]
        with self.assertRaisesRegex(ValueError, "partition"):
            self.validate(self.mapping)

    def test_source_cannot_appear_in_two_targets(self):
        self.mapping["groups"][1]["members"].append("London")
        with self.assertRaisesRegex(ValueError, "partition"):
            self.validate(self.mapping)

    def test_no_unlisted_new_target(self):
        self.target["New"] = {}
        with self.assertRaisesRegex(ValueError, "every active target"):
            self.validate(self.mapping)

    def test_no_retired_target_reference(self):
        self.target.pop("North")
        with self.assertRaisesRegex(ValueError, "every active target"):
            self.validate(self.mapping)

    def test_known_plus_unknown_blocks_owner(self):
        rows = b.merge_candidates(self.mapping["groups"], {"London": {"entity_id": "England"}})
        self.assertIsNone(rows[0]["candidate_owner_entity_id"])
        self.assertEqual(rows[0]["status"], "incomplete_member_evidence")

    def test_unanimous_same_entity_still_requires_geography_review(self):
        rows = b.merge_candidates(self.mapping["groups"], {key: {"entity_id": "England"} for key in self.source})
        self.assertEqual(rows[0]["candidate_owner_entity_id"], "England")
        self.assertEqual(rows[0]["status"], "unanimous_candidate_pending_geography_review")
        self.assertFalse(rows[0]["native_assignment"])

    def test_conflict_is_not_resolved_by_majority(self):
        groups = [{"target_region": "Mixed", "members": list(self.source)}]
        holdings = {"London": {"entity_id": "England"}, "Winchester": {"entity_id": "England"},
                    "York": {"entity_id": "Norway"}}
        row = b.merge_candidates(groups, holdings)[0]
        self.assertEqual(row["status"], "conflicting_owner_candidates")
        self.assertIsNone(row["candidate_owner_entity_id"])


class SourcePlanTests(unittest.TestCase):
    def setUp(self):
        self.plan_path = ROOT / "campaigns/start-plans/1066-britain.json"
        self.plan = b.read(self.plan_path)
        self.source = b.crosswalk(ROOT / "CURRENT-REGION-CROSSWALK.json")
        self.registry = b.unique(b.read(ROOT / "historical-registry/faction-registry.json")["records"], "id")
        self.bookmarks = b.read(ROOT / "config/campaign-bookmarks.json")["selected_bookmarks"]
        self.selected = b.unique(self.bookmarks, "id")
        # This preserved pilot is a historical reference, not a selected start.
        self.selected.update(b.load_builder(ROOT).reference_scenarios(ROOT))
        self.source_hash = b.sha(ROOT / "CURRENT-REGION-CROSSWALK.json")

    def validate(self, date="1066-07-01"):
        return b.validate_plan(self.plan, self.source, self.registry, self.selected, self.source_hash, date)

    def test_four_explicit_candidates(self):
        self.assertEqual(len(self.validate()), 4)

    def test_actual_lincoln_not_clyde_alias(self):
        self.assertIn("Lincoln_Alt_Province", self.validate())
        self.assertNotIn("Lincoln_Province", self.validate())
        self.plan["holdings"][2]["source_region"] = "Lincoln_Province"
        with self.assertRaisesRegex(ValueError, "identity changed"):
            self.validate()

    def test_stale_plan_rejected(self):
        self.plan["source_crosswalk_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "stale plan"):
            self.validate()

    def test_inactive_source_rejected(self):
        self.source.pop("Shropshire_Province")
        with self.assertRaisesRegex(ValueError, "missing/inactive"):
            self.validate()

    def test_unresearched_field_cannot_be_invented(self):
        self.plan["armies"] = [{"units": 1000}]
        with self.assertRaisesRegex(ValueError, "must remain null"):
            self.validate()

    def test_no_native_readiness_claim(self):
        self.plan["native_ready"] = True
        with self.assertRaisesRegex(ValueError, "readiness"):
            self.validate()

    def test_no_implicit_official_start_selection(self):
        self.plan["official_start_date"] = "1066-07-01"
        with self.assertRaisesRegex(ValueError, "readiness"):
            self.validate()

    def test_after_invasion_no_summer_holdings(self):
        self.assertEqual(self.validate("1066-09-21"), {})

    def test_transition_day_no_summer_holdings(self):
        self.assertEqual(self.validate("1066-01-06"), {})

    def test_outside_bookmark_year_rejected(self):
        with self.assertRaisesRegex(ValueError, "outside selected year"):
            self.validate("1096-07-01")

    def test_missing_evidence_source_rejected(self):
        self.plan["holdings"][0]["source_ids"] = ["missing"]
        with self.assertRaisesRegex(ValueError, "source join"):
            self.validate()

    def test_framework_not_promoted_to_polity(self):
        self.plan["holdings"][0]["entity_id"] = "DLVA-0099"
        with self.assertRaisesRegex(ValueError, "framework or aggregate"):
            self.validate()

    def test_geography_certification_rejected(self):
        self.plan["holdings"][0]["geographic_frontiers_certified"] = True
        with self.assertRaisesRegex(ValueError, "evidence scope"):
            self.validate()

    def test_registry_intervals_never_certify_exact_validity(self):
        rows = b.actor_year_rows(self.registry, self.bookmarks)
        self.assertEqual(len(rows), 366 * 9)
        self.assertTrue(all(row["exact_date_validity"] == "unverified" and row["selected_native_actor"] is None for row in rows))
        jerusalem = next(row for row in rows if row["entity_id"] == "DLVA-0165" and row["year"] == 1060)
        self.assertEqual(jerusalem["research_screen"], "outside_approximate_bounds")
        self.assertFalse(jerusalem["automatic_assignment"])

    def test_end_to_end_review_keeps_54_fields_null(self):
        report, entities, territory = b.review(ROOT, self.plan_path)
        self.assertEqual(report["coverage"]["official_starting_fields_null"], 54)
        self.assertEqual((len(entities), len(territory)), (3294, 16596))
        self.assertTrue(report["ruler_review"]["candidate"])
        self.assertFalse(report["native_ready"])
        self.assertEqual(report["native_files_generated"], 0)
        self.assertEqual(report["fixtures"]["runtime_overlay"]["editor_unassigned_places_filled_by_rebels"], 1297)
        self.assertEqual(report["candidate_scope"], "superseded_bookmark_only")
        self.assertEqual(sum(row["candidate_owner_entity_id"] is not None for row in territory), 0)
        self.assertTrue(all(row["candidate_owner_entity_id"] is None for row in territory if row["year"] != 1066))

    def test_ruler_transition_and_death_not_auto_selected(self):
        for date in ["1066-01-06", "1066-10-14", "1066-12-25"]:
            report, _, _ = b.review(ROOT, self.plan_path, review_date=date)
            self.assertFalse(report["ruler_review"]["candidate"], date)
            self.assertEqual(report["coverage"]["evidenced_place_candidates_at_review_date"], 0)

    def test_build_deterministic_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, c = Path(tmp) / "a", Path(tmp) / "c"
            b.build(ROOT, self.plan_path, a)
            b.build(ROOT, self.plan_path, c)
            self.assertEqual({p.name: p.read_bytes() for p in a.iterdir()}, {p.name: p.read_bytes() for p in c.iterdir()})
            with self.assertRaisesRegex(ValueError, "must not exist"):
                b.build(ROOT, self.plan_path, a)

    def test_revised_thames_crosswalk_does_not_inherit_london_owner(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "target.json"
            migration = Path(tmp) / "migration.json"
            source_rows = b.read(ROOT / "CURRENT-REGION-CROSSWALK.json")
            absorbed = {"Hampshire_Province", "Berkshire_Province"}
            target.write_text(json.dumps([r for r in source_rows if r["region"] not in absorbed]), encoding="utf-8")
            targets = b.crosswalk(target)
            groups = [{"target_region": key, "members": [key] + (sorted(absorbed) if key == "London_Province" else [])}
                      for key in targets]
            migration.write_text(json.dumps({"schema_version": 1, "source_crosswalk_sha256": self.source_hash,
                                             "target_crosswalk_sha256": b.sha(target), "groups": groups}), encoding="utf-8")
            report, _, rows = b.review(ROOT, self.plan_path, target_path=target, migration_path=migration)
            thames = next(r for r in report["region_merge_review"] if r["target_region"] == "London_Province")
            self.assertEqual(thames["status"], "incomplete_member_evidence")
            self.assertIsNone(thames["candidate_owner_entity_id"])
            self.assertEqual(report["coverage"]["target_regions"], 1842)
            self.assertEqual(len(rows), 1842 * 9)

    def test_no_write_inside_source(self):
        with self.assertRaisesRegex(ValueError, "protected output"):
            b.build(ROOT, self.plan_path, ROOT / "data/candidate")


class NativeInventoryTests(unittest.TestCase):
    def inventory(self, text):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "descr_strat.txt"
            path.write_text(text, encoding="utf-8")
            return b.native_inventory(path)

    def test_faction_creator_is_not_current_owner(self):
        inv = self.inventory("faction toulouse, balanced smith\nsettlement\n{\nregion Toulouse\nfaction_creator france\nbuilding\n{\ntype core_building wooden_pallisade\n}\n}\n")
        self.assertEqual(inv["owners"], {"Toulouse": "toulouse"})
        self.assertEqual(inv["factions"]["toulouse"]["holdings"][0]["faction_creator"], "france")

    def test_duplicate_owner_rejected(self):
        text = "faction england, balanced smith\n" + "settlement\n{\nregion London\n}\n" * 2
        with self.assertRaisesRegex(ValueError, "duplicate settlement"):
            self.inventory(text)

    def test_unterminated_settlement_rejected(self):
        with self.assertRaisesRegex(ValueError, "unterminated"):
            self.inventory("faction england, balanced smith\nsettlement\n{\nregion London\n")

    def test_duplicate_calendar_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate calendar"):
            self.inventory("start_date 1180 summer\nstart_date 1066 summer\n")

    def test_comment_does_not_make_character_or_army(self):
        inv = self.inventory("; character fake, named character\n; army\nfaction england, balanced smith\n")
        self.assertEqual((inv["characters"], inv["armies"]), (0, 0))

    def test_duplicate_json_key_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "invalid.json"
            path.write_text('{"native_ready":false,"native_ready":true}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate JSON"):
                b.read(path)

    def test_historical_julian_century_leap_day(self):
        self.assertEqual(b.date_label("1100-02-29"), "1100-02-29")
        with self.assertRaises(ValueError):
            b.date_label("1066-02-29")


if __name__ == "__main__":
    unittest.main()

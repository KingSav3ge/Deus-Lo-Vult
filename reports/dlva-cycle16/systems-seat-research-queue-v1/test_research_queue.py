import csv
import io
import json
import os
from pathlib import Path
import runpy
import unittest

queue = runpy.run_path(str(Path(__file__).with_name("research_queue.py")))
FRAME = queue["FRAME"]


def record(region, seat, city):
    return {"region": region, "settlement": seat, "wasteland": False, "source_region": region,
            "current_coordinate_frame": FRAME, "city_game_xy": city, "ports_game_xy": []}


class QueueControls(unittest.TestCase):
    def assemble(self, records, geography=None, affinity=None, names=None, annex=None, historical=None):
        captions = {row["settlement"]: row["settlement"] for row in records.values()}
        tables = names if names is not None else (captions, captions)
        return queue["make_rows"]({1: records[1]}, records, geography or {}, affinity or {},
                                  tables, annex or {}, historical or set())[0]

    def test_partition_uses_explicit_source_and_retains_both_witnesses(self):
        records = {1: record("North_Key", "North_Seat", [22, 30])}
        geography = {"North_Key": {"settlement": "North_Seat", "group": "nordic", "label": "North district"}}
        affinity = {1: {"region": "North_Key", "geographic_group": "north-islet"}}
        row = self.assemble(records, geography, affinity)
        self.assertEqual(row["location_partition"], "MAP_CATALOGUE:nordic")
        self.assertEqual(row["map_affinity_group"], "north-islet")
        self.assertEqual(self.assemble(records, affinity=affinity)["location_partition"],
                         "MAP_AFFINITY:north-islet")

    def test_missing_position_stays_blank_and_unclassified(self):
        row = self.assemble({1: record("A", "A", None)})
        self.assertEqual((row["location_partition"], row["game_city_xy"], row["next_research_step"]),
                         ("LOCALITY_UNCLASSIFIED", "", "LOCATE_SEAT_WITHOUT_GUESSING_COORDINATES"))

    def test_coordinate_frame_or_bound_error_is_not_reinterpreted(self):
        records = {1: record("A", "A", [3400, 30])}
        with self.assertRaisesRegex(ValueError, "Invalid city marker"):
            self.assemble(records)
        records[1]["city_game_xy"] = [100, 100]
        records[1]["current_coordinate_frame"] = "ARCHIVED_NOT_CURRENT"
        with self.assertRaisesRegex(ValueError, "Unexpected coordinate frame"):
            self.assemble(records)

    def test_catalogue_and_affinity_conflicts_stop_joins(self):
        records = {1: record("A", "A", [11, 15])}
        with self.assertRaisesRegex(ValueError, "Map catalogue join mismatch"):
            self.assemble(records, geography={"A": {"settlement": "Other", "group": "x"}})
        with self.assertRaisesRegex(ValueError, "Affinity join mismatch"):
            self.assemble(records, affinity={1: {"region": "Other", "geographic_group": "y"}})

    def test_duplicate_index_refuses_instead_of_overwriting(self):
        with self.assertRaisesRegex(ValueError, "Duplicate census ID"):
            queue["unique_index"]([{"id": 1}, {"id": 1}], lambda row: row["id"], "census ID")

    def test_shared_display_label_keeps_other_active_identity(self):
        records = {1: record("Seat1", "Key_1", [5, 9]), 2: record("Seat2", "Key_2", [20, 21])}
        names = {"Key_1": "North District", "Key_2": "north district"}
        row = self.assemble(records, names=(names, names))
        self.assertEqual(row["shared_seat_name_ids"], "2")
        self.assertEqual(row["seat_key"], "Key_1")
        self.assertEqual(row["next_research_step"], "DISAMBIGUATE_PLACE_BEFORE_DATED_RESEARCH")

    def test_shared_marker_and_variant_captions_do_not_merge_seats(self):
        records = {1: record("Seat1", "Key_1", [5, 9]), 3: record("Seat3", "Key_3", [5, 9])}
        row = self.assemble(records, names=({"Key_1": "First"}, {"Key_1": "Other"}))
        self.assertEqual((row["shared_game_marker_ids"], row["english_caption_variant"]), ("3", "Other"))
        self.assertIn("PROVIDER_CAPTION_VARIANT", row["identity_flags"])
        self.assertEqual(row["runtime_checklist"], "SEAT_BINDING")

    def test_gazetteer_homonyms_are_candidates_only(self):
        row = self.assemble({1: record("Seat", "Homonym", [10, 90])},
                            annex={"homonym": {"external_1", "external_2"}})
        self.assertIn("MULTIPLE_GAZETTEER_IDENTITIES", row["identity_flags"])
        self.assertEqual(row["gazetteer_candidate_ids"], "external_1|external_2")
        self.assertEqual(row["historical_proof"], "REVIEW_DATED_SEAT_CUSTODY_SOURCES")

    def test_historical_status_leaves_research_and_runtime_fields_alone(self):
        records = {1: record("Seat", "Ordinary", [11, 37])}
        outside = self.assemble(records)
        inside = self.assemble(records, historical={1})
        self.assertEqual(outside.pop("historical_worklist"), "OUTSIDE_107_ID_WORKLIST")
        self.assertEqual(inside.pop("historical_worklist"), "IN_107_ID_WORKLIST")
        self.assertEqual(outside, inside)

    def test_conflicting_caption_duplicate_refuses(self):
        raw = "{Seat} A\n{Seat} B\n".encode("utf-16")
        with self.assertRaisesRegex(ValueError, "Conflicting caption values"):
            queue["captions"](raw)


@unittest.skipUnless(os.environ.get("DLVA_QUEUE_TEST_REPO"), "Requires the exact Alpha 1.15 object set")
class ExactReadset(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = queue["pinned_inputs"](Path(os.environ["DLVA_QUEUE_TEST_REPO"]))
        cls.artifacts = queue["build"](cls.inputs)
        cls.rows = list(csv.DictReader(io.StringIO(cls.artifacts["QUEUE.csv"].decode())))
        cls.summary = json.loads(cls.artifacts["SUMMARY.json"])

    def test_exact_population_location_and_status(self):
        ids = [int(row["stable_id"]) for row in self.rows]
        self.assertEqual(ids, sorted(set(ids)))
        self.assertEqual(len(ids), 1152)
        parts = [row["location_partition"] for row in self.rows]
        self.assertEqual(sum(part.startswith("MAP_CATALOGUE:") for part in parts), 481)
        self.assertEqual(sum(part.startswith("MAP_AFFINITY:") for part in parts), 5)
        self.assertEqual(parts.count("LOCALITY_UNCLASSIFIED"), 666)
        self.assertEqual(self.summary["catalogue_and_affinity_overlap"], 18)
        self.assertEqual(len(self.summary["identity_conflict_review_ids"]), 27)
        self.assertEqual(sum(bool(row["game_ports_xy"]) for row in self.rows), 324)
        self.assertEqual(self.summary["historical_status"]["worklist_total"], 107)
        self.assertEqual(len(self.summary["historical_status"]["queue_intersection_ids"]), 15)
        self.assertEqual(self.summary["historical_status"]["new_reviewed_ids"], [])
        self.assertTrue(all("owner" not in key for key in self.rows[0]))

    def test_checked_artifacts_reproduce_exactly(self):
        for name, raw in self.artifacts.items():
            self.assertEqual(Path(__file__).with_name(name).read_bytes(), raw)

    def test_wrong_carrier_refuses(self):
        mutant = dict(self.inputs)
        mutant[queue["CENSUS"]] = mutant[queue["CENSUS"]].replace(
            b"EXPLICIT_SLAVE,slave,ABSENT", b"EXPLICIT_SLAVE,OTHER,ABSENT", 1)
        with self.assertRaisesRegex(ValueError, "Unexpected queue membership or carrier"):
            queue["build"](mutant)

    def test_overlap_with_existing_historical_group_refuses(self):
        mutant = dict(self.inputs)
        path = "reports/" + queue["HISTORICAL"][-1][0]
        document = json.loads(mutant[path])
        document["rows"][0]["id"] = 1
        mutant[path] = json.dumps(document).encode()
        with self.assertRaisesRegex(ValueError, "Historical coverage drift"):
            queue["build"](mutant)

    def test_changed_caption_dependency_refuses(self):
        mutant = dict(self.inputs)
        path = queue["NAMES"]
        mutant[path] += "\n# changed".encode("utf-16-le")
        with self.assertRaisesRegex(ValueError, "Provider pin mismatch"):
            queue["build"](mutant)

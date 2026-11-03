"""Synthetic fixtures only: never read game, runtime, save or configuration files."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "build_runtime_region_creators.py"
spec = importlib.util.spec_from_file_location("runtime_region_creators", TOOL)
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)
SM = b"faction england\nfaction apachean\nfaction slave\nspecial_faction_type slave_faction\n"


def region(name="Alpha_Province", creator="slave", legion=False):
    text = name + "\r\n"
    if legion:
        text += "\tlegion: LAlpha\r\n"
    text += "\tAlpha\r\n\t" + creator + "\r\n\tSlave_Rebels\r\n\t10 20 30\r\n\tnone\r\n\t5\r\n\t1\r\n\treligions { catholic 100 }\r\n; slave comment must survive\r\n\r\n"
    return text.encode()


class OriginalTwelveFixtures(unittest.TestCase):
    """The twelve meaningful regression fixtures from the private generator."""

    def test_optional_legion_and_creator_only_patch(self):
        current = region(legion=True)
        post, edits, _, _ = c.build(current, region(creator="england", legion=True), SM, {"Alpha_Province"})
        self.assertEqual(post, current.replace(b"\tslave\r\n", b"\tengland\r\n", 1))
        self.assertEqual(len(edits), 1)
        self.assertEqual(c.restore(post, edits), current)
        self.assertIn(b"legion: LAlpha", post)

    def test_no_legion_and_prior_apachean(self):
        current = region()
        post, edits, _, _ = c.build(current, region(creator="apachean"), SM, {"Alpha_Province"})
        self.assertEqual(edits[0]["new_creator"], "apachean")
        self.assertEqual(c.restore(post, edits), current)

    def test_valid_current_creator_never_replaced_from_old(self):
        current = region(creator="england")
        post, edits, _, _ = c.build(current, region(creator="apachean"), SM, {"Alpha_Province"})
        self.assertEqual(post, current)
        self.assertEqual(edits, [])

    def test_special_wasteland_untouched(self):
        special = b"Wasteland\n\twasteland\n\t122 201 141\n"
        current = region() + special
        post, edits, records, _ = c.build(current, region(creator="england"), SM, {"Alpha_Province", "Wasteland"})
        self.assertTrue(post.endswith(special))
        self.assertIsNone(records["Wasteland"]["creator"])
        self.assertEqual(c.restore(post, edits), current)

    def test_missing_prior_region_fails_no_invented_fallback(self):
        with self.assertRaisesRegex(ValueError, "No same-region"):
            c.build(region(), region("Beta_Province", "england"), SM, {"Alpha_Province", "Beta_Province"})

    def test_prior_slave_creator_fails(self):
        with self.assertRaisesRegex(ValueError, "Prior mapping"):
            c.build(region(), region(), SM, {"Alpha_Province"})

    def test_prior_undeclared_creator_fails(self):
        with self.assertRaisesRegex(ValueError, "Prior mapping"):
            c.build(region(), region(creator="unknown"), SM, {"Alpha_Province"})

    def test_current_undeclared_creator_fails_separately(self):
        with self.assertRaisesRegex(ValueError, "Undeclared current"):
            c.build(region(creator="unknown"), region(creator="england"), SM, {"Alpha_Province"})

    def test_duplicate_native_faction_fails(self):
        with self.assertRaisesRegex(ValueError, "Duplicate native faction"):
            c.parse_factions(SM + b"faction england\n")

    def test_malformed_rgb_fails_before_editing(self):
        current = region().replace(b"10 20 30", b"not an RGB")
        with self.assertRaisesRegex(ValueError, "Unrecognized normal"):
            c.build(current, region(creator="england"), SM, {"Alpha_Province"})

    def test_all_illegal_records_and_multi_offset_inverse(self):
        keys = {"Alpha_Province", "Beta_Province"}
        current = region() + region("Beta_Province", legion=True)
        old = region(creator="england") + region("Beta_Province", "apachean", True)
        post, edits, _, _ = c.build(current, old, SM, keys)
        self.assertEqual(len(edits), 2)
        self.assertEqual(c.restore(post, edits), current)
        self.assertEqual(c.build(current, old, SM, keys)[:2], (post, edits))

    def test_corrupt_inverse_input_refused(self):
        post, edits, _, _ = c.build(region(), region(creator="england"), SM, {"Alpha_Province"})
        corrupted = bytearray(post)
        corrupted[edits[0]["post_start"]] = ord("x")
        with self.assertRaisesRegex(ValueError, "Inverse postimage"):
            c.restore(bytes(corrupted), edits)


class FailClosedFixtures(unittest.TestCase):
    def test_unknown_unused_prior_creator_also_fails(self):
        with self.assertRaisesRegex(ValueError, "Prior mapping"):
            c.build(region(creator="england"), region(creator="unknown"), SM, {"Alpha_Province"})

    def test_duplicate_prior_region_cannot_supply_ambiguous_mapping(self):
        with self.assertRaisesRegex(ValueError, "Duplicate region"):
            c.build(region(), region(creator="england") + region(creator="apachean"), SM, {"Alpha_Province"})

    def test_duplicate_current_region_fails(self):
        with self.assertRaisesRegex(ValueError, "Duplicate region"):
            c.build(region() + region(), region(creator="england"), SM, {"Alpha_Province"})

    def test_crosswalk_duplicate_region_and_index_refused(self):
        for rows, message in (
            ([{"region": "Alpha_Province", "index": 1}, {"region": "Beta_Province", "index": 1}], "Duplicate crosswalk index"),
            ([{"region": "Alpha_Province", "index": 1}, {"region": "Alpha_Province", "index": 2}], "Duplicate crosswalk region"),
        ):
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                c.parse_crosswalk(json.dumps(rows).encode())

    def test_crosswalk_ambiguous_json_and_noninteger_ids_refused(self):
        for data in (
            b'[{"region":"Alpha_Province","index":1,"index":2}]',
            b'[{"region":"Alpha_Province","index":true}]',
            b'[{"region":"Alpha_Province","index":"1"}]',
            b'[{"region":"Alpha_Province","index":-1}]',
            b'[]', b'{}',
        ):
            with self.subTest(data=data), self.assertRaises(ValueError):
                c.parse_crosswalk(data)

    def test_malformed_native_grammar_fails(self):
        for current in (
            region().replace(b"10 20 30", b"256 20 30"),
            region().replace(b"religions { catholic 100 }", b"religions { catholic 100"),
            region().replace(b"religions { catholic 100 }", b"religions { catholic 100orthodox 0 }"),
            region().replace(b"\t5\r\n", b"\tfive\r\n"),
            region().replace(b"\tnone\r\n", b"\tnone junk\r\n"),
            region(legion=True).replace(b"legion: LAlpha", b"legion:"),
            region() + b"Unknown_Province\n\tUnknown\n",
        ):
            with self.subTest(current=current), self.assertRaises(ValueError):
                c.build(current, region(creator="england"), SM, {"Alpha_Province"})

    def test_malformed_faction_declarations_fail(self):
        for raw in (b"faction\n", b"faction england unexpected\n", b"special_faction_type slave_faction\n", b"; no declarations\n"):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                c.parse_factions(raw)

    def test_native_spawned_on_event_suffix_preserves_creator_classification(self):
        native = SM + b"faction mongols, spawned_on_event\nfaction timurids, spawned_on_event\n"
        factions = c.parse_factions(native)
        self.assertFalse(factions["mongols"]["slave_faction"])
        self.assertFalse(factions["timurids"]["slave_faction"])
        post, edits, _, _ = c.build(region(), region(creator="mongols"), native, {"Alpha_Province"})
        self.assertEqual(post, region(creator="mongols"))
        self.assertEqual(c.restore(post, edits), region())
        marked = c.parse_factions(b"faction event_rebels, spawned_on_event\nspecial_faction_type slave_faction\n")
        self.assertTrue(marked["event_rebels"]["slave_faction"])

    def test_unknown_or_malformed_native_faction_suffixes_fail(self):
        for declaration in (
            b"faction mongols, unknown_flag\n",
            b"faction mongols,\n",
            b"faction mongols spawned_on_event\n",
            b"faction mongols, spawned_on_event unexpected\n",
            b"faction mongols, spawned_on_event, spawned_on_event\n",
            b"faction mongols,, spawned_on_event\n",
        ):
            with self.subTest(declaration=declaration), self.assertRaisesRegex(ValueError, "Malformed native faction declaration"):
                c.parse_factions(declaration)

    def test_native_shadowing_suffix_preserves_creator_classification(self):
        native = SM + b"faction mongols, spawned_on_event\nfaction\tbarons_alliance, shadowing england\nfaction shadow_of_slave, shadowing slave\n"
        factions = c.parse_factions(native)
        self.assertFalse(factions["mongols"]["slave_faction"])
        self.assertFalse(factions["barons_alliance"]["slave_faction"])
        self.assertFalse(factions["shadow_of_slave"]["slave_faction"])
        post, edits, _, _ = c.build(region(), region(creator="barons_alliance"), native, {"Alpha_Province"})
        self.assertEqual(post, region(creator="barons_alliance"))
        self.assertEqual(c.restore(post, edits), region())
        marked = c.parse_factions(b"faction shadow_rebels, shadowing england\nspecial_faction_type slave_faction\n")
        self.assertTrue(marked["shadow_rebels"]["slave_faction"])

    def test_malformed_native_shadowing_clauses_fail(self):
        for declaration in (
            b"faction barons_alliance, shadowing\n",
            b"faction barons_alliance shadowing england\n",
            b"faction barons_alliance, shadowing 9england\n",
            b"faction barons_alliance, shadowing england unexpected\n",
            b"faction barons_alliance, shadowing england, spawned_on_event\n",
            b"faction barons_alliance, spawned_on_event shadowing england\n",
            b"faction barons_alliance, shadows england\n",
        ):
            with self.subTest(declaration=declaration), self.assertRaisesRegex(ValueError, "Malformed native faction declaration"):
                c.parse_factions(declaration)

    def test_native_spawned_by_suffix_preserves_creator_classification(self):
        native = SM + b"faction moscow, spawned_by vladimir\nfaction vladimir, spawns_on_revolt moscow\nfaction spawn_of_slave, spawned_by slave\n"
        factions = c.parse_factions(native)
        self.assertFalse(factions["moscow"]["slave_faction"])
        self.assertFalse(factions["spawn_of_slave"]["slave_faction"])
        post, edits, _, _ = c.build(region(), region(creator="moscow"), native, {"Alpha_Province"})
        self.assertEqual(post, region(creator="moscow"))
        self.assertEqual(c.restore(post, edits), region())
        marked = c.parse_factions(b"faction spawn_rebels, spawned_by england\nspecial_faction_type slave_faction\n")
        self.assertTrue(marked["spawn_rebels"]["slave_faction"])

    def test_malformed_native_spawned_by_clauses_fail(self):
        for declaration in (
            b"faction moscow, spawned_by\n",
            b"faction moscow spawned_by vladimir\n",
            b"faction moscow, spawned_by 9vladimir\n",
            b"faction moscow, spawned_by vladimir unexpected\n",
            b"faction moscow, spawned_by vladimir, spawned_on_event\n",
            b"faction moscow, spawned_by_event vladimir\n",
        ):
            with self.subTest(declaration=declaration), self.assertRaisesRegex(ValueError, "Malformed native faction declaration"):
                c.parse_factions(declaration)

    def test_native_spawns_on_revolt_suffix_preserves_creator_classification(self):
        native = SM + b"faction moscow, spawned_by vladimir\nfaction vladimir, spawns_on_revolt moscow\nfaction revolt_of_slave, spawns_on_revolt slave\n"
        factions = c.parse_factions(native)
        self.assertFalse(factions["vladimir"]["slave_faction"])
        self.assertFalse(factions["revolt_of_slave"]["slave_faction"])
        post, edits, _, _ = c.build(region(), region(creator="vladimir"), native, {"Alpha_Province"})
        self.assertEqual(post, region(creator="vladimir"))
        self.assertEqual(c.restore(post, edits), region())
        marked = c.parse_factions(b"faction revolt_rebels, spawns_on_revolt england\nspecial_faction_type slave_faction\n")
        self.assertTrue(marked["revolt_rebels"]["slave_faction"])

    def test_malformed_native_spawns_on_revolt_clauses_fail(self):
        for declaration in (
            b"faction vladimir, spawns_on_revolt\n",
            b"faction vladimir spawns_on_revolt moscow\n",
            b"faction vladimir, spawns_on_revolt 9moscow\n",
            b"faction vladimir, spawns_on_revolt moscow unexpected\n",
            b"faction vladimir, spawns_on_revolt moscow, shadowing england\n",
            b"faction vladimir, spawned_on_revolt moscow\n",
        ):
            with self.subTest(declaration=declaration), self.assertRaisesRegex(ValueError, "Malformed native faction declaration"):
                c.parse_factions(declaration)

    def test_repeated_or_conflicting_special_faction_types_fail(self):
        for second in (b"slave_faction", b"other_native_type"):
            with self.subTest(second=second), self.assertRaisesRegex(ValueError, "Duplicate special faction type"):
                c.parse_factions(SM + b"special_faction_type " + second + b"\n")

    def test_native_multiple_religions_remain_verbatim(self):
        current = region().replace(b"catholic 100", b"catholic 80 orthodox 15 islam 5 pagan 0")
        post, edits, _, _ = c.build(current, region(creator="england"), SM, {"Alpha_Province"})
        self.assertEqual(post, current.replace(b"\tslave\r\n", b"\tengland\r\n", 1))
        self.assertEqual(c.restore(post, edits), current)

    def test_mixed_line_endings_bom_comments_and_other_fields_preserved(self):
        current = b"\xef\xbb\xbf; header with caf\xc3\xa9\r\n" + region().replace(b"\tslave\r\n", b"  slave \t; creator comment\n", 1)
        post, edits, _, _ = c.build(current, region(creator="england"), SM, {"Alpha_Province"})
        self.assertEqual(post, current.replace(b"  slave \t;", b"  england \t;", 1))
        self.assertEqual(c.restore(post, edits), current)

    def test_reference_settlement_and_rgb_never_copied(self):
        reference = region(creator="england").replace(b"\tAlpha\r\n", b"\tOtherTown\r\n").replace(b"10 20 30", b"99 88 77")
        current = region()
        post, _, _, _ = c.build(current, reference, SM, {"Alpha_Province"})
        self.assertEqual(post, current.replace(b"\tslave\r\n", b"\tengland\r\n", 1))


class PortableCliFixtures(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="synthetic-test-", dir=ROOT)
        self.work = Path(self.temporary.name).resolve()
        self.assertTrue(self.work.is_relative_to(ROOT.resolve()))
        self.addCleanup(self.safe_cleanup)
        self.inputs = {
            "current": self.work / "current fixture.txt",
            "reference": self.work / "reference fixture.txt",
            "factions": self.work / "factions fixture.txt",
            "crosswalk": self.work / "crosswalk fixture.json",
        }
        special = b"Wasteland\n\twasteland\n\t122 201 141\n"
        for name, data in {
            "current": region(legion=True) + region("Beta_Province", "england") + special,
            "reference": region(creator="apachean", legion=True) + region("Beta_Province", "apachean") + special,
            "factions": SM,
            "crosswalk": c.json_bytes([{"region": "Alpha_Province", "index": 10},
                                       {"region": "Beta_Province", "index": 11},
                                       {"region": "Wasteland", "index": 12}]),
        }.items():
            self.inputs[name].write_bytes(data)
        self.before = self.snapshot_inputs()

    def safe_cleanup(self):
        # Windows recursive cleanup is confined to this newly created test root.
        resolved = Path(self.temporary.name).resolve()
        if not resolved.is_relative_to(ROOT.resolve()):
            raise AssertionError("Synthetic cleanup path escaped staging root")
        self.temporary.cleanup()

    def snapshot_inputs(self):
        return {name: (path.read_bytes(), path.stat().st_mtime_ns) for name, path in self.inputs.items()}

    def run_cli(self, output, extra=()):
        command = [sys.executable, "-B", str(TOOL)]
        for name, path in self.inputs.items():
            command.extend(("--" + name, str(path)))
        command.extend(("--output-dir", str(output)))
        command.extend(extra)
        return subprocess.run(command, cwd=self.work, capture_output=True, text=True,
                              env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}, check=False)

    def test_cli_new_directory_input_preservation_and_provenance(self):
        output = self.work / "new candidate output"
        result = self.run_cli(output)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(set(p.name for p in output.iterdir()), {c.CANDIDATE_NAME, c.INVERSE_NAME, c.RECEIPT_NAME})
        receipt = json.loads((output / c.RECEIPT_NAME).read_bytes())
        ledger = json.loads((output / c.INVERSE_NAME).read_bytes())
        post = (output / c.CANDIDATE_NAME).read_bytes()
        self.assertEqual(c.restore(post, ledger["edits"]), self.before["current"][0])
        self.assertEqual(ledger["edits"][0]["stable_region_ID"], 10)
        self.assertEqual(ledger["preimage"]["sha256"], c.sha(self.before["current"][0]))
        self.assertEqual(ledger["postimage"]["sha256"], c.sha(post))
        self.assertIn("not historical ownership", receipt["qualifier"])
        self.assertEqual(receipt["generator"]["sha256"], c.sha(TOOL.read_bytes()))
        self.assertEqual(receipt["generator"]["ancestor_sha256"], c.ANCESTOR_SHA256)
        for name, path in self.inputs.items():
            self.assertEqual(receipt["inputs"][name]["sha256"], c.sha(path.read_bytes()))
            self.assertEqual(receipt["inputs"][name]["bytes"], len(path.read_bytes()))
            self.assertEqual(receipt["inputs"][name]["path"], str(path.resolve()))
        for name, info in receipt["outputs"].items():
            self.assertEqual(info["sha256"], c.sha((output / name).read_bytes()))
            self.assertEqual(info["bytes"], (output / name).stat().st_size)
        self.assertEqual(receipt["validation"]["declared_non_slave_creator_closure"], ["apachean", "england"])
        self.assertEqual(receipt["validation"]["creator_fields_changed"], 1)
        self.assertTrue(receipt["validation"]["whole_file_inverse_byte_exact"])
        self.assertTrue(receipt["validation"]["bytes_outside_creator_tokens_preserved"])
        self.assertEqual(self.snapshot_inputs(), self.before)
        self.assertEqual(json.loads(result.stdout)["status"], "OFFLINE_CANDIDATE_VALIDATED_NOT_APPLIED")

    def test_existing_empty_output_directory_is_refused(self):
        output = self.work / "existing"
        output.mkdir()
        result = self.run_cli(output)
        self.assertEqual(result.returncode, 2)
        self.assertIn("must be NEW", result.stderr)
        self.assertEqual(list(output.iterdir()), [])
        self.assertEqual(self.snapshot_inputs(), self.before)

    def test_existing_outputs_are_never_overwritten(self):
        output = self.work / "existing"
        output.mkdir()
        marker = output / c.CANDIDATE_NAME
        marker.write_bytes(b"must survive")
        result = self.run_cli(output)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(marker.read_bytes(), b"must survive")
        self.assertEqual(set(p.name for p in output.iterdir()), {c.CANDIDATE_NAME})
        self.assertEqual(self.snapshot_inputs(), self.before)

    def test_input_file_cannot_be_output_directory(self):
        result = self.run_cli(self.inputs["current"])
        self.assertEqual(result.returncode, 2)
        self.assertEqual(self.snapshot_inputs(), self.before)

    def test_invalid_input_creates_no_output_directory(self):
        self.inputs["crosswalk"].write_bytes(b'[{"region":"Alpha_Province","index":1},{"region":"Beta_Province","index":1}]')
        before = self.snapshot_inputs()
        output = self.work / "must not exist"
        result = self.run_cli(output)
        self.assertEqual(result.returncode, 2)
        self.assertIn("Duplicate crosswalk index", result.stderr)
        self.assertFalse(output.exists())
        self.assertEqual(self.snapshot_inputs(), before)

    def test_missing_input_creates_no_output_directory(self):
        self.inputs["reference"] = self.work / "absent-reference.txt"
        output = self.work / "must not exist"
        result = self.run_cli(output)
        self.assertEqual(result.returncode, 2)
        self.assertFalse(output.exists())

    def test_no_implicit_discovery_or_apply_option(self):
        result = subprocess.run([sys.executable, "-B", str(TOOL)], cwd=self.work,
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 2)
        self.assertIn("--current", result.stderr)
        output = self.work / "must not exist"
        result = self.run_cli(output, ("--apply",))
        self.assertEqual(result.returncode, 2)
        self.assertIn("unrecognized arguments", result.stderr)
        self.assertFalse(output.exists())
        self.assertEqual(self.snapshot_inputs(), self.before)


if __name__ == "__main__":
    unittest.main()

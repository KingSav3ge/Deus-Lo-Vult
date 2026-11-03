"""Small synthetic boundary tests; no real native/source/runtime inputs are used.

Run with ``python -B -m unittest discover -s tests -v`` from this isolated root.
Every temporary source/output lives beneath this root and is removed afterwards.
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import inspect
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "tools" / "build_ometepe_rincon_component.py"
REL = "data/world/maps/base/"
FILES = (
    REL + "map_regions.tga",
    REL + "map_ground_types.tga",
    REL + "map_climates.tga",
    REL + "map_heights.hgt",
    REL + "map_heights.tga",
    REL + "map_roughness.tga",
)
CW = {"r13-source": "CURRENT-REGION-CROSSWALK.json",
      "runtime47": "RUNTIME-REGION-CROSSWALK.json"}


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def tga(width: int, height: int, rgb: tuple[int, int, int]) -> bytes:
    header = struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0,
                         0, 0, width, height, 24, 0)
    return header + bytes(rgb[::-1]) * (width * height)


def literal_apply(raw: bytes, edits: list[dict]) -> bytes:
    """Construct expected fixture bytes without calling consumer implementation."""
    value = bytearray(raw)
    for edit in edits:
        offset = edit["offset"]
        after = bytes.fromhex(edit["after"])
        value[offset:offset + len(after)] = after
    return bytes(value)


def crosswalk(profile: str) -> tuple[bytes, bytes]:
    # The distractor has the same number and a string containing field-like text.
    # Only the carrier's numeric token may change; all Unicode/whitespace survives.
    separator = "\t" if profile == "runtime47" else " "
    value = (
        "[\r\n"
        '  {"index":1253,"region":"Élan_保留","rgb":[1,2,3],'
        '"candidate_tiles":156,"note":"candidate_tiles 156"},\r\n'
        '  {\r\n    "index" : 1254,\r\n'
        '    "region" : "Tepan_Milli_province",\r\n'
        '    "rgb" : [57, 142, 37],\r\n'
        '    "candidate_tiles"    :' + separator + '156,\r\n'
        '    "note" : "Médano – 島"\r\n  }\r\n]\r\n'
    ).encode("utf-8")
    needle = ('"candidate_tiles"    :' + separator + '156').encode()
    replacement = ('"candidate_tiles"    :' + separator + '163').encode()
    return value, value.replace(needle, replacement, 1)


def fixture_contract() -> tuple[dict, dict, dict]:
    """Coherent tiny frames:4x3 logical,9x7 physical,8x6 roughness."""
    contract = {
        "schema": "dlva-six-map-component/1",
        "scope": "isolated_component_not_a_runnable_mod",
        "source_contract_sha256":
            "c398357523d28c6123712e529f895523c11d31d7a4ba80156139900a9fbc1911",
        "files": {},
        "crosswalk_patch": {
            "stable_id": 1254, "region": "Tepan_Milli_province",
            "rgb": [57, 142, 37], "field": "candidate_tiles",
            "before": 156, "after": 163,
        },
        "profiles": {},
    }
    base = {}
    for relative in FILES:
        name = Path(relative).name
        if name == "map_heights.hgt":
            width, height = 9, 7
            old = struct.pack("<f", -12.244141578674316)
            new = struct.pack("<f", 37.29910659790039)
            base[relative] = struct.pack("<II", width, height) + old * (width * height)
            header = {"format": "hgt_float32", "width": width, "height": height}
            edits = [{"offset": 8, "before": old.hex(), "after": new.hex()}]
        else:
            width, height = ((4, 3) if name == "map_regions.tga" else
                             (8, 6) if name == "map_roughness.tga" else (9, 7))
            old_rgb, new_rgb = {
                "map_regions.tga": ((41, 140, 233), (57, 142, 37)),
                "map_ground_types.tga": ((196, 0, 0), (0, 128, 128)),
                "map_climates.tga": ((242, 101, 34), (0, 166, 81)),
                "map_heights.tga": ((0, 0, 254), (1, 1, 1)),
                "map_roughness.tga": ((0, 0, 0), (1, 1, 1)),
            }[name]
            base[relative] = tga(width, height, old_rgb)
            header = {"format": "tga24", "width": width, "height": height}
            edits = [{"offset": 18 + 3 * n,
                      "before": bytes(old_rgb[::-1]).hex(),
                      "after": bytes(new_rgb[::-1]).hex()}
                     for n in range(7 if name == "map_regions.tga" else 1)]
        contract["files"][relative] = {"header": header, "edits": edits}

    originals, expected = {}, {}
    for profile in CW:
        originals[profile], expected[profile] = {}, {}
        file_pins = {}
        for relative, value in base.items():
            if profile == "runtime47":
                # Deliberately distinct bytes outside every edit, so choosing the
                # wrong profile cannot accidentally pass the native hash gates.
                value = (value[:-4] + struct.pack("<f", -24.488283157348633)
                         if relative.endswith(".hgt") else
                         value[:-3] + bytes((7, 8, 9)))
            post = literal_apply(value, contract["files"][relative]["edits"])
            originals[profile][relative] = value
            expected[profile][relative] = post
            file_pins[relative] = {"bytes": len(value),
                                   "source_sha256": digest(value),
                                   "postimage_sha256": digest(post)}
        cw_before, cw_after = crosswalk(profile)
        originals[profile][CW[profile]] = cw_before
        expected[profile][CW[profile]] = cw_after
        contract["profiles"][profile] = {
            "files": file_pins,
            "crosswalk": {"path": CW[profile], "bytes": len(cw_before),
                          "source_sha256": digest(cw_before),
                          "postimage_sha256": digest(cw_after)},
        }
    return contract, originals, expected


class ComponentConsumerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("ometepe_component_tested", MODULE)
        cls.consumer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.consumer)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="synthetic-component-", dir=ROOT)
        self.work = Path(self.temp.name).resolve()
        # Explicitly check the absolute cleanup target before recursive cleanup.
        self.assertTrue(self.work.is_relative_to(ROOT.resolve()))
        self.addCleanup(self.temp.cleanup)
        self.contract, self.originals, self.expected = fixture_contract()

    def source(self, profile="r13-source", directory=None):
        root = self.work / (directory or profile)
        root.mkdir()
        for relative, value in self.originals[profile].items():
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(value)
        return root

    @staticmethod
    def snapshot(root):
        return {p.relative_to(root).as_posix(): p.read_bytes()
                for p in root.rglob("*") if p.is_file()}

    def expect_rejected(self, source, contract=None, profile="r13-source", output=None):
        contract = self.contract if contract is None else contract
        before = self.snapshot(source)
        with self.assertRaises((ValueError, OSError)):
            self.consumer._run(source, profile, contract, output)
        self.assertEqual(before, self.snapshot(source), "rejection changed a source input")
        if output is not None and not output.exists():
            self.assertFalse(output.exists())

    def repin_native(self, source, relative, value, profile="r13-source"):
        (source / relative).write_bytes(value)
        entry = self.contract["profiles"][profile]["files"][relative]
        entry.update(bytes=len(value), source_sha256=digest(value),
                     postimage_sha256=digest(literal_apply(
                         value, self.contract["files"][relative]["edits"])))

    def repin_crosswalk(self, source, value, profile="r13-source"):
        (source / CW[profile]).write_bytes(value)
        # A malformed identity/value must still be rejected even when its file
        # pin is current; the declared post hash does not substitute for guards.
        post = value.replace(b'"candidate_tiles"    : 156',
                             b'"candidate_tiles"    : 163', 1)
        self.contract["profiles"][profile]["crosswalk"].update(
            bytes=len(value), source_sha256=digest(value),
            postimage_sha256=digest(post))

    def test_tiny_closed_contract_is_accepted(self):
        self.consumer._validate_contract(self.contract)

    def test_verify_only_never_creates_output_or_changes_source(self):
        source = self.source()
        before = self.snapshot(source)
        children = set(self.work.iterdir())
        report = self.consumer._run(source, "r13-source", self.contract)
        self.assertEqual("PASS", report["status"])
        self.assertEqual(before, self.snapshot(source))
        self.assertEqual(children, set(self.work.iterdir()))

    def test_both_profiles_use_their_own_bytes_and_crosswalk_name(self):
        for profile in CW:
            with self.subTest(profile=profile):
                source = self.source(profile)
                report = self.consumer._run(source, profile, self.contract)
                self.assertEqual("PASS", report["status"])
        self.expect_rejected(self.work / "r13-source", profile="runtime47")

    def test_explicit_output_has_exactly_seven_files_and_is_reversible(self):
        for profile in CW:
            with self.subTest(profile=profile):
                source = self.source(profile)
                output = self.work / ("output-" + profile)
                original = self.snapshot(source)
                report = self.consumer._run(source, profile, self.contract, output)
                self.assertEqual("PASS", report["status"])
                self.assertEqual(self.expected[profile], self.snapshot(output))
                self.assertEqual(set(FILES) | {CW[profile]}, set(self.snapshot(output)))
                self.assertEqual(
                    {relative: {"bytes": len(value), "sha256": digest(value)}
                     for relative, value in self.expected[profile].items()},
                    report["actual_output_readback"])
                self.assertEqual(original, self.snapshot(source))
                for relative in FILES:
                    inverse = bytearray((output / relative).read_bytes())
                    for edit in reversed(self.contract["files"][relative]["edits"]):
                        old = bytes.fromhex(edit["before"])
                        inverse[edit["offset"]:edit["offset"] + len(old)] = old
                    self.assertEqual(original[relative], bytes(inverse))

    def _exercise_native_output_readback_failure(self, truncate=False):
        source = self.source()
        before = self.snapshot(source)
        output = self.work / "corrupt-output"
        real_stream = self.consumer._stream_file
        altered = []

        def stream_then_corrupt(path, description, expected, destination=None):
            result = real_stream(path, description, expected, destination)
            if destination is not None and not altered:
                value = bytearray(destination.read_bytes())
                if truncate:
                    value = value[:-1]
                else:
                    value[-1] ^= 1
                destination.write_bytes(value)
                altered.append(destination)
            return result

        with mock.patch.object(self.consumer, "_stream_file", side_effect=stream_then_corrupt):
            with self.assertRaisesRegex(ValueError, "Output readback differs"):
                self.consumer._run(source, "r13-source", self.contract, output)
        self.assertEqual(1, len(altered))
        self.assertTrue(output.is_dir(), "Failed output must remain for inspection")
        self.assertEqual(set(FILES) | {CW["r13-source"]}, set(self.snapshot(output)))
        self.assertEqual(before, self.snapshot(source))
        retained = self.snapshot(output)
        self.expect_rejected(source, output=output)
        self.assertEqual(retained, self.snapshot(output), "Reuse damaged retained output")

    def test_actual_native_payload_corruption_is_detected_by_readback(self):
        self._exercise_native_output_readback_failure()

    def test_short_actual_native_output_is_detected_by_readback(self):
        self._exercise_native_output_readback_failure(truncate=True)

    def test_actual_crosswalk_corruption_is_detected_by_readback(self):
        source = self.source()
        before = self.snapshot(source)
        output = self.work / "corrupt-cw-output"
        real_crosswalk = self.consumer._crosswalk
        altered = []

        def crosswalk_then_corrupt(path, expected, patch):
            raw, report = real_crosswalk(path, expected, patch)
            if output.exists():
                value = bytearray(raw)
                value[-1] ^= 1
                raw = bytes(value)
                altered.append(True)
            return raw, report

        with mock.patch.object(self.consumer, "_crosswalk", side_effect=crosswalk_then_corrupt):
            with self.assertRaisesRegex(ValueError, "Output readback differs"):
                self.consumer._run(source, "r13-source", self.contract, output)
        self.assertEqual([True], altered)
        self.assertEqual(set(FILES) | {CW["r13-source"]}, set(self.snapshot(output)))
        self.assertNotEqual(self.expected["r13-source"][CW["r13-source"]],
                            (output / CW["r13-source"]).read_bytes())
        self.assertEqual(before, self.snapshot(source))
        retained = self.snapshot(output)
        self.expect_rejected(source, output=output)
        self.assertEqual(retained, self.snapshot(output))

    def test_write_failure_retains_partial_output_and_rejects_reuse(self):
        source = self.source()
        before = self.snapshot(source)
        output = self.work / "partial-output"
        real_stream = self.consumer._stream_file
        written = []

        def fail_after_first_file(path, description, expected, destination=None):
            if destination is not None and written:
                raise OSError("Synthetic second native output write failure")
            result = real_stream(path, description, expected, destination)
            if destination is not None:
                written.append(destination)
            return result

        with mock.patch.object(self.consumer, "_stream_file", side_effect=fail_after_first_file):
            with self.assertRaisesRegex(OSError, "Synthetic second native output write failure"):
                self.consumer._run(source, "r13-source", self.contract, output)
        self.assertEqual(1, len(written))
        self.assertTrue(output.is_dir())
        first = written[0].relative_to(output).as_posix()
        self.assertEqual({first: self.expected["r13-source"][first]}, self.snapshot(output))
        self.assertEqual(before, self.snapshot(source))
        retained = self.snapshot(output)
        self.expect_rejected(source, output=output)
        self.assertEqual(retained, self.snapshot(output))

    def test_unicode_spacing_CRLF_and_unrelated_equal_numbers_survive(self):
        source = self.source()
        output = self.work / "out"
        self.consumer._run(source, "r13-source", self.contract, output)
        before = (source / CW["r13-source"]).read_bytes()
        after = (output / CW["r13-source"]).read_bytes()
        self.assertEqual(self.expected["r13-source"][CW["r13-source"]], after)
        self.assertEqual(before.count(b"\r\n"), after.count(b"\r\n"))
        self.assertIn('Médano – 島'.encode(), after)
        rows = json.loads(after)
        self.assertEqual(156, rows[0]["candidate_tiles"])
        self.assertEqual(163, rows[1]["candidate_tiles"])
        self.assertEqual(before, after.replace(b'"candidate_tiles"    : 163',
                                               b'"candidate_tiles"    : 156', 1))

    def test_bad_seventh_crosswalk_never_creates_partial_output(self):
        source = self.source()
        path = source / CW["r13-source"]
        path.write_bytes(path.read_bytes() + b" ")
        output = self.work / "out"
        self.expect_rejected(source, output=output)
        self.assertFalse(output.exists())

    def test_bad_native_hash_never_creates_output(self):
        source = self.source()
        path = source / FILES[1]
        value = bytearray(path.read_bytes())
        value[-1] ^= 1
        path.write_bytes(value)
        output = self.work / "out"
        self.expect_rejected(source, output=output)
        self.assertFalse(output.exists())

    def test_native_header_is_validated_even_after_exact_hash_repin(self):
        source = self.source()
        relative = FILES[1]
        value = bytearray((source / relative).read_bytes())
        struct.pack_into("<H", value, 12, 1)  # dimensions disagree with contract
        self.repin_native(source, relative, bytes(value))
        output = self.work / "out"
        self.expect_rejected(source, output=output)
        self.assertFalse(output.exists())

    def test_exact_ledger_preimage_is_checked_after_source_repin(self):
        source = self.source()
        relative = FILES[0]
        value = bytearray((source / relative).read_bytes())
        value[18] ^= 1
        self.repin_native(source, relative, bytes(value))
        output = self.work / "out"
        self.expect_rejected(source, output=output)
        self.assertFalse(output.exists())

    def test_overlap_negative_OOB_header_and_length_delta_rejected(self):
        for mutation in ("overlap", "negative", "OOB", "header", "length"):
            with self.subTest(mutation=mutation):
                bad = copy.deepcopy(self.contract)
                edits = bad["files"][FILES[0]]["edits"]
                if mutation == "overlap":
                    edits.append(copy.deepcopy(edits[0]))
                elif mutation == "negative":
                    edits[0]["offset"] = -3
                elif mutation == "OOB":
                    edits[0]["offset"] = bad["profiles"]["r13-source"]["files"][FILES[0]]["bytes"]
                elif mutation == "header":
                    edits[0]["offset"] = 0
                else:
                    edits[0]["after"] += "00"
                with self.assertRaises((ValueError, OSError)):
                    self.consumer._validate_contract(bad)

    def test_empty_or_noop_edits_rejected(self):
        for mutation in ("empty", "noop"):
            with self.subTest(mutation=mutation):
                bad = copy.deepcopy(self.contract)
                edits = bad["files"][FILES[0]]["edits"]
                if mutation == "empty":
                    edits.clear()
                else:
                    edits[0]["after"] = edits[0]["before"]
                with self.assertRaises((ValueError, OSError)):
                    self.consumer._validate_contract(bad)

    def test_contract_is_closed_at_every_nested_boundary(self):
        for scope in ("top", "file", "header", "edit", "profile", "pin", "cw", "patch"):
            with self.subTest(scope=scope):
                bad = copy.deepcopy(self.contract)
                target = {
                    "top": bad,
                    "file": bad["files"][FILES[0]],
                    "header": bad["files"][FILES[0]]["header"],
                    "edit": bad["files"][FILES[0]]["edits"][0],
                    "profile": bad["profiles"]["r13-source"],
                    "pin": bad["profiles"]["r13-source"]["files"][FILES[0]],
                    "cw": bad["profiles"]["r13-source"]["crosswalk"],
                    "patch": bad["crosswalk_patch"],
                }[scope]
                target["unexpected"] = "not admitted"
                with self.assertRaises((ValueError, OSError)):
                    self.consumer._validate_contract(bad)

    def test_extra_or_missing_native_file_and_profile_rejected(self):
        for mutation in ("extra_file", "missing_file", "extra_profile", "missing_profile"):
            with self.subTest(mutation=mutation):
                bad = copy.deepcopy(self.contract)
                if mutation == "extra_file":
                    bad["files"][REL + "map_features.tga"] = copy.deepcopy(bad["files"][FILES[0]])
                elif mutation == "missing_file":
                    del bad["files"][FILES[0]]
                elif mutation == "extra_profile":
                    bad["profiles"]["arbitrary"] = copy.deepcopy(bad["profiles"]["r13-source"])
                else:
                    del bad["profiles"]["runtime47"]
                with self.assertRaises((ValueError, OSError)):
                    self.consumer._validate_contract(bad)

    def test_crosswalk_field_or_identity_contract_cannot_be_redirected(self):
        for key, value in (("field", "owner"), ("stable_id", 1253),
                           ("region", "Other_province"), ("rgb", [1, 2, 3]),
                           ("before", 155), ("after", 164)):
            with self.subTest(key=key):
                bad = copy.deepcopy(self.contract)
                bad["crosswalk_patch"][key] = value
                with self.assertRaises((ValueError, OSError)):
                    self.consumer._validate_contract(bad)

    def test_repinning_wrong_crosswalk_identity_value_is_not_admission(self):
        mutations = ((b'Tepan_Milli_province', b'Other_Milli_province'),
                     (b'[57, 142, 37]', b'[58, 142, 37]'),
                     (b'"candidate_tiles"    : 156', b'"candidate_tiles"    : 157'))
        for number, (old, new) in enumerate(mutations):
            with self.subTest(new=new):
                source = self.source(directory="crosswalk-repin-" + str(number))
                original = (source / CW["r13-source"]).read_bytes()
                self.repin_crosswalk(source, original.replace(old, new, 1))
                output = self.work / "out"
                self.expect_rejected(source, output=output)
                self.assertFalse(output.exists())

    def test_unknown_profile_does_not_create_output(self):
        source = self.source()
        for profile in ("current", "R13-SOURCE", "../runtime47"):
            with self.subTest(profile=profile):
                output = self.work / "out"
                self.expect_rejected(source, profile=profile, output=output)
                self.assertFalse(output.exists())

    def test_source_containment_and_existing_output_are_rejected(self):
        source = self.source()
        nested = source / "new-component"
        self.expect_rejected(source, output=nested)
        self.assertFalse(nested.exists())
        self.expect_rejected(source, output=source)
        self.expect_rejected(source, output=source.parent)
        existing = self.work / "existing"
        existing.mkdir()
        (existing / "sentinel").write_bytes(b"preserve existing output")
        self.expect_rejected(source, output=existing)
        self.assertEqual(b"preserve existing output", (existing / "sentinel").read_bytes())

    def test_public_run_has_only_bundled_contract_and_no_override_parameter(self):
        self.assertEqual({"source", "profile", "output_new"},
                         set(inspect.signature(self.consumer.run).parameters))
        source = self.source()
        with mock.patch.object(self.consumer, "_run", return_value={"status": "PASS"}) as internal:
            self.assertEqual("PASS", self.consumer.run(source, "r13-source")["status"])
        args = internal.call_args.args
        selected = args[2] if len(args) > 2 else internal.call_args.kwargs["contract"]
        self.assertEqual("dlva-six-map-component/1", selected["schema"])
        self.assertEqual(set(FILES), set(selected["files"]))
        self.assertEqual(self.contract["source_contract_sha256"], selected["source_contract_sha256"])

    def test_CLI_does_not_expose_contract_override(self):
        result = subprocess.run([sys.executable, "-B", str(MODULE), "--help"],
                                capture_output=True, text=True, check=False)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertNotIn("--contract", result.stdout)
        self.assertIn("r13-source", result.stdout)
        self.assertIn("runtime47", result.stdout)


if __name__ == "__main__":
    unittest.main()

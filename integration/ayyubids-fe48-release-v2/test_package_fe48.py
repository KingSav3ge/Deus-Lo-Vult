"""Verify the optional attachment, exact inverse, and read-only runtime gate."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import crest
import package_fe48 as p


TERRAIN = "runtime-delta/data/world/maps/base/map_ground_types.tga"

EXPORT_CONFIG = (
    b'# DLVA local runtime adapter\n'
    b'[features]\r\n'
    b'mod = mods/Deus_Lo_Vult_Ascendance_Beta_1180\r\n'
    b'editor = false\r\n'
    b'\r\n'
    b'[io]\r\n'
    b'file_first = true\r\n'
    b'\r\n'
    b'[log]\r\n'
    b'level = * info\r\n'
    b'\r\n'
    b'[video]\r\n'
    b'windowed = true\r\n'
    b'no_background_fmv = true\r\n'
    b'\r\n'
    b'[game]\r\n'
    b'english = true\r\n'
    b'auto_save = true\r\n'
    b'\r\n'
    b'[multiplayer]\r\n'
    b'playable = false\r\n'
)


def save(root, logical, body):
    destination = root / logical
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(body)
    return destination


class PackageTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.export = self.root / "export"
        self.spec = p.declaration()
        selected = {key: key.encode() for key in self.spec["selected_authoring"]}
        self.spec["selected_authoring"] = {key: p.pin(raw) for key, raw in selected.items()}
        self.inputs = {**selected, "PACKAGE-CONTENTS.json": b"normal export inventory", "dlva.cfg": EXPORT_CONFIG}
        self.assertEqual(p.pin(EXPORT_CONFIG), self.spec["export_contract"]["dlva_cfg"])
        self.source_receipt = {
            "schema": "dlva-current-authoring-source-export/1",
            "checkpoint_id": p.CHECKPOINT,
            "source_git_head": self.spec["base_commit"],
            "source_verification": "PASS_SELECTED_AUTHORING_SOURCE_ONLY",
            "files": {key: p.pin(raw) for key, raw in self.inputs.items()},
            "terrain_delta": {"staged_provider": TERRAIN, "built_postimage": p.pin(b"normal terrain")},
            "full_mod_or_runtime": False, "native_qualified": False,
        }
        for rel, body in self.inputs.items():
            save(self.export, rel, body)
        save(self.export, TERRAIN, b"normal terrain")
        self.seal_fixture()
        self.write_source_receipt()

    def seal_fixture(self):
        # The tiny fixture represents an independently pinned exporter output.
        payload = {k: v for k, v in self.source_receipt.items() if k != "source_git_head"}
        contract = self.spec["export_contract"]
        contract["source_entries"] = len(self.source_receipt["files"])
        contract["receipt_sha256_without_git_head"] = p.pin(p.canonical(payload))["sha256"]

    def write_source_receipt(self):
        save(self.export, p.SOURCE_RECEIPT, p.canonical(self.source_receipt))

    def test_exact_four_additions_unchanged_baseline_and_inverse(self):
        before = p.snapshot(self.export)
        self.assertFalse((self.export / p.OVERLAY_RECEIPT).exists())
        p.stage(self.export, self.spec)
        after = p.snapshot(self.export)
        payloads = p.build_payload(self.spec)
        self.assertEqual(after["files"].keys() - before["files"].keys(), {*payloads, p.OVERLAY_RECEIPT})
        self.assertEqual({name: after["files"][name] for name in before["files"]}, before["files"])
        _, baseline = p.verify_package(self.export, self.spec)
        self.assertEqual(baseline, before)
        p.inverse(self.export, self.spec)
        self.assertEqual(p.snapshot(self.export), before)

    def test_prior_parent_and_other_shield_preserved(self):
        rel = f"runtime-delta/{crest.FE48}/symbol48_castile.tga"
        control = save(self.export, rel, b"existing original Castile state")
        self.source_receipt["files"][rel] = p.pin(control.read_bytes())
        self.seal_fixture()
        self.write_source_receipt()
        before = p.snapshot(self.export)
        p.stage(self.export, self.spec)
        created, _ = p.verify_package(self.export, self.spec)
        self.assertEqual(created, [])
        p.inverse(self.export, self.spec)
        self.assertEqual(p.snapshot(self.export), before)

    def test_runtime_verifier_checks_exact_present_and_absent_without_writing(self):
        root = self.root / "runtime"
        root.mkdir()
        save(root, f"{crest.FE48}/symbol48_castile.tga", b"control")
        before = p.snapshot(root)
        p.verify_family(root, self.spec, applied=False)
        self.assertEqual(p.snapshot(root), before)
        for state in crest.STATES:
            save(root, crest.target(state), crest.render(state))
        before = p.snapshot(root)
        p.verify_family(root, self.spec, applied=True)
        self.assertEqual(p.snapshot(root), before)
        save(root, crest.target("grey"), bytes(13968))
        with self.assertRaisesRegex(ValueError, "Wrong FE48 bytes"):
            p.verify_family(root, self.spec, applied=True)

    def test_stage_refuses_partial_case_near_or_dds_destinations(self):
        for name in ("symbol48_ayyubids.tga", "SYMBOL48_AYYUBIDS_ROLL.TGA.DDS",
                     "symbol48_ayyubids_select.dds"):
            path = save(self.export, f"runtime-delta/{crest.FE48}/{name}", b"retained")
            before = p.snapshot(self.export)
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "Occupied or competing"):
                p.stage(self.export, self.spec)
            self.assertEqual(p.snapshot(self.export), before)
            path.unlink()

    def test_live_source_or_unsupported_export_refusal(self):
        (self.export / "saves").mkdir()
        with self.assertRaisesRegex(ValueError, "checkout or runtime tree"):
            p.stage(self.export, self.spec)
        (self.export / "saves").rmdir()
        self.source_receipt["native_qualified"] = True
        self.write_source_receipt()
        with self.assertRaisesRegex(ValueError, "broadened source-only"):
            p.stage(self.export, self.spec)
        self.assertFalse((self.export / p.OVERLAY_RECEIPT).exists())

    def test_real_export_config_stays_byte_identical_through_activation_and_inverse(self):
        self.assertEqual((self.export / "dlva.cfg").read_bytes(), EXPORT_CONFIG)
        before = p.snapshot(self.export)
        p.stage(self.export, self.spec)
        self.assertEqual((self.export / "dlva.cfg").read_bytes(), EXPORT_CONFIG)
        p.inverse(self.export, self.spec)
        self.assertEqual(p.snapshot(self.export), before)
        self.assertEqual((self.export / "dlva.cfg").read_bytes(), EXPORT_CONFIG)

    def test_unlisted_or_case_near_config_is_refused(self):
        self.source_receipt["files"].pop("dlva.cfg")
        self.write_source_receipt()
        before = p.snapshot(self.export)
        with self.assertRaisesRegex(ValueError, "dlva.cfg is unlisted"):
            p.stage(self.export, self.spec)
        self.assertEqual(p.snapshot(self.export), before)
        self.source_receipt["files"]["dlva.cfg"] = p.pin(EXPORT_CONFIG)
        self.write_source_receipt()
        config = self.export / "dlva.cfg"
        temp = config.with_name("temporary-config-name")
        config.rename(temp)
        temp.rename(config.with_name("DLVA.CFG"))
        before = p.snapshot(self.export)
        with self.assertRaisesRegex(ValueError, "wrong spelling"):
            p.stage(self.export, self.spec)
        self.assertEqual(p.snapshot(self.export), before)

    def test_receipt_and_disk_agree_on_wrong_config_but_authority_refuses(self):
        new = b"[io]\r\nfile_first = false\r\n"
        save(self.export, "dlva.cfg", new)
        self.source_receipt["files"]["dlva.cfg"] = p.pin(new)
        self.write_source_receipt()
        before = p.snapshot(self.export)
        with self.assertRaisesRegex(ValueError, "dlva.cfg is unlisted, altered"):
            p.stage(self.export, self.spec)
        self.assertEqual(p.snapshot(self.export), before)

    def test_forged_inventory_and_rehashed_disk_body_refuse(self):
        new = b"forged yet internally consistent inventory"
        save(self.export, "PACKAGE-CONTENTS.json", new)
        self.source_receipt["files"]["PACKAGE-CONTENTS.json"] = p.pin(new)
        self.write_source_receipt()
        before = p.snapshot(self.export)
        with self.assertRaisesRegex(ValueError, "receipt differs from the reviewed content inventory"):
            p.stage(self.export, self.spec)
        self.assertEqual(p.snapshot(self.export), before)

    def test_live_markers_refused_even_beside_legitimate_config_and_receipt(self):
        for name, directory in (("DATA", True), ("Saves", True), (".git", True),
                                ("medieval2.exe", False), ("M2EX.DLL", False), ("campaign.sav", False)):
            with self.subTest(name=name):
                marker = self.export / name
                if directory:
                    marker.mkdir()
                else:
                    marker.write_bytes(b"live marker")
                before = p.snapshot(self.export)
                with self.assertRaisesRegex(ValueError, "checkout or runtime tree"):
                    p.stage(self.export, self.spec)
                self.assertEqual(p.snapshot(self.export), before)
                (marker.rmdir if directory else marker.unlink)()

    def test_successor_head_is_informational_and_other_receipt_fields_are_bound(self):
        self.source_receipt["source_git_head"] = "abc"
        self.write_source_receipt()
        with self.assertRaisesRegex(ValueError, "Malformed informational"):
            p.stage(self.export, self.spec)
        self.source_receipt["source_git_head"] = "e" * 40
        self.write_source_receipt()
        before = p.snapshot(self.export)
        p.stage(self.export, self.spec)
        p.inverse(self.export, self.spec)
        self.assertEqual(p.snapshot(self.export), before)

    def test_changed_or_competing_body_refuses_inverse_before_write(self):
        p.stage(self.export, self.spec)
        changed = save(self.export, "PACKAGE-CONTENTS.json", b"changed unrelated bytes")
        baseline = p.snapshot(self.export)
        with self.assertRaisesRegex(ValueError, "unrelated package bytes differ"):
            p.inverse(self.export, self.spec)
        self.assertEqual(p.snapshot(self.export), baseline)
        changed.write_bytes(self.inputs["PACKAGE-CONTENTS.json"])
        save(self.export, f"runtime-delta/{crest.FE48}/symbol48_ayyubids_grey.dds", b"competing provider")
        baseline = p.snapshot(self.export)
        with self.assertRaisesRegex(ValueError, "Missing or competing"):
            p.inverse(self.export, self.spec)
        self.assertEqual(p.snapshot(self.export), baseline)

    def test_foreign_directory_or_changed_attachment_receipt_refuses_inverse(self):
        p.stage(self.export, self.spec)
        extra = self.export / "new-empty"
        extra.mkdir()
        with self.assertRaisesRegex(ValueError, "directory layout changed"):
            p.inverse(self.export, self.spec)
        extra.rmdir()
        receipt = self.export / p.OVERLAY_RECEIPT
        receipt.write_bytes(receipt.read_bytes().replace(b'"created_directories":', b'"created_directories":["x"],"created_directories":', 1))
        with self.assertRaisesRegex(ValueError, "Duplicate receipt keys"):
            p.inverse(self.export, self.spec)

    def test_renderer_drift_stops_before_any_package_write(self):
        before = p.snapshot(self.export)
        with patch.object(crest, "render", return_value=bytes(13968)):
            with self.assertRaisesRegex(ValueError, "generated output pin differs"):
                p.stage(self.export, self.spec)
        self.assertEqual(p.snapshot(self.export), before)


if __name__ == "__main__":
    unittest.main()

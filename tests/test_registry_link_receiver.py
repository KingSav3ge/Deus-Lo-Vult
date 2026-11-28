"""Exercise registry link resolution against the selected and historical receivers."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import faction_authoring_v2 as epoch
import import_registry as registry

LEGACY_REF = "fd8265efb6c470f3bb40b5c726ec745ebc43dc29"
DESCRIPTOR = Path("data/descr_sm_factions.txt")
SELECTED_DESCRIPTOR = Path("authoring/current-source36") / DESCRIPTOR
LEGACY_DESCRIPTOR_SHA = "90c7e3ed2b1c8c927b55818e5294477a2c9e8707d6ca729117d51c5587b5fa91"
OVERLAPS = ["spain", "russia", "timurids"]
PREDECESSORS = ["castile", "novgorod", "georgia"]
RESEARCH = {"Master registry": [{"id": "DLVA-0003"}], "Sources": [{"source_id": "S001"}]}


def link(actors):
    return {
        "entity_id": "DLVA-0003", "editor_faction_ids": actors, "source_ids": ["S001"],
        "identity_relation": "sourced_reference", "integration_role": "research_only",
        "mapping_basis": "namespace regression fixture", "note": "No ownership assignment.",
        "automatic_ownership_assignment": False, "summer_1180_identity_certified": False,
    }


def current_document(input_epoch, actors):
    return {"schema": "dlva-editor-reference-links/3",
            "faction_ids": epoch.binding(input_epoch), "links": [link(actors)]}


def old_document(namespace, actors):
    return {
        "schema": "dlva-editor-reference-links/2",
        "faction_ids": {"namespace": namespace, "context": registry.FACTION_CONTEXT,
                        "catalogue": {"repository_path": registry.FACTION_CATALOGUE,
                                      **registry.FACTION_CATALOGUE_PIN}},
        "links": [link(actors)],
    }


def reviewed(value, receiver):
    with tempfile.TemporaryDirectory() as directory:
        submitted = Path(directory) / "links.json"
        submitted.write_text(json.dumps(value), encoding="utf-8")
        roster = registry.csv_read(receiver / "FACTION-ROSTER.csv")
        result = registry.reviewed_links(submitted, RESEARCH, {row["canonical_id"] for row in roster}, receiver)
        return result["DLVA-0003"]


def copy_paths(source, destination, paths):
    for name in paths:
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / name, target)


class SelectedLinkReceiverTests(unittest.TestCase):
    def test_unversioned_donor_slots_are_refused_by_selected_import(self):
        for source in ([link(OVERLAPS)], old_document("native", OVERLAPS)):
            with self.subTest(source=source):
                with self.assertRaisesRegex(ValueError, "requires explicit version 3"):
                    reviewed(source, ROOT)

    def test_explicit_native_links_keep_later_factions_separate(self):
        self.assertEqual(reviewed(current_document(epoch.AFTER, OVERLAPS + PREDECESSORS), ROOT),
                         link(OVERLAPS + PREDECESSORS))

    def test_explicit_donor_import_maps_same_literals_to_the_three_predecessors(self):
        self.assertEqual(reviewed(current_document(epoch.BEFORE, OVERLAPS), ROOT), link(PREDECESSORS))

    def test_donor_reserved_token_is_only_accepted_in_its_input_epoch(self):
        self.assertEqual(reviewed(current_document(epoch.BEFORE, ["slave"]), ROOT), link(["independents"]))
        with self.assertRaisesRegex(ValueError, "Unknown"):
            reviewed(current_document(epoch.AFTER, ["slave"]), ROOT)

    def test_selected_descriptor_drift_refuses_even_with_the_retained_root_available(self):
        needed = ("CURRENT-BUILD.json", "FACTION-ROSTER.csv", epoch.CATALOGUE["repository_path"],
                  DESCRIPTOR, SELECTED_DESCRIPTOR)
        with tempfile.TemporaryDirectory() as directory:
            receiver = Path(directory)
            copy_paths(ROOT, receiver, needed)
            shadow = (receiver / DESCRIPTOR).read_bytes()
            self.assertEqual(hashlib.sha256(shadow).hexdigest(), LEGACY_DESCRIPTOR_SHA)
            self.assertEqual(reviewed(current_document(epoch.AFTER, ["spain"]), receiver), link(["spain"]))
            (receiver / SELECTED_DESCRIPTOR).write_bytes(shadow)
            with self.assertRaisesRegex(ValueError, "epoch receiver/catalogue pin differs"):
                reviewed(current_document(epoch.AFTER, ["spain"]), receiver)

    def test_different_declared_descriptor_pin_does_not_accept_matching_selected_bytes(self):
        needed = ("CURRENT-BUILD.json", "FACTION-ROSTER.csv", epoch.CATALOGUE["repository_path"],
                  DESCRIPTOR, SELECTED_DESCRIPTOR)
        with tempfile.TemporaryDirectory() as directory:
            receiver = Path(directory)
            copy_paths(ROOT, receiver, needed)
            manifest = receiver / "CURRENT-BUILD.json"
            data = json.loads(manifest.read_bytes())
            data["active_authoring_data"][DESCRIPTOR.as_posix()]["sha256"] = LEGACY_DESCRIPTOR_SHA
            manifest.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "outside the reviewed standard epoch"):
                reviewed(current_document(epoch.AFTER, ["spain"]), receiver)


class LegacyLinkReceiverTests(unittest.TestCase):
    def test_real_donor_receiver_preserves_bare_and_explicit_contextual_imports(self):
        git_root = Path(os.environ.get("DLVA_LEGACY_GIT_ROOT", ROOT))
        command = ["git", "-C", str(git_root)]
        if subprocess.run(command + ["cat-file", "-e", LEGACY_REF + "^{commit}"],
                          capture_output=True).returncode:
            self.skipTest(f"Provide DLVA_LEGACY_GIT_ROOT containing {LEGACY_REF}")
        catalogue = (ROOT / registry.FACTION_CATALOGUE).read_bytes()
        pins = json.loads(catalogue)["baseline_file_pins"]
        paths = {"CURRENT-BUILD.json", "FACTION-ROSTER.csv", DESCRIPTOR.as_posix(),
                 *(pin["repository_path"] for pin in pins)}
        with tempfile.TemporaryDirectory() as directory:
            receiver = Path(directory)
            for name in sorted(paths):
                path = receiver / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(subprocess.check_output(command + ["show", f"{LEGACY_REF}:{name}"]))
            self.assertEqual(hashlib.sha256((receiver / DESCRIPTOR).read_bytes()).hexdigest(), LEGACY_DESCRIPTOR_SHA)
            (receiver / registry.FACTION_CATALOGUE).write_bytes(catalogue)
            for source in ([link(OVERLAPS)], old_document("native", OVERLAPS),
                           old_document("project", PREDECESSORS)):
                with self.subTest(source=source):
                    self.assertEqual(reviewed(source, receiver), link(OVERLAPS))
            self.assertEqual(reviewed(old_document("project", OVERLAPS), receiver),
                             link(["dlva_spain_formed", "dlva_russia_formed", "dlva_timurid_empire"]))


class SelectedLinkExportTests(unittest.TestCase):
    archive = ROOT / "historical-registry/research/editor-reference-links.json"
    archive_sha = "0807f0d966c1b0ffe4cf4b214abad1974782a7947d27feef8da9ebda40daf048"
    workbook = Path("historical-registry/DLVA_Historical_Registry_v0.3.0.xlsx")
    workbook_sha = "f352642b4897ff0f488769b09d3a8bd787f8b77ff12397ccc9af4084b93e694f"
    v3 = Path("research/editor-reference-links-v3.json")

    def build(self, output, input_epoch=None, receiver=ROOT):
        command = [sys.executable, "-B", str(ROOT / "tools/build_registry_release.py"), "--output", str(output)]
        if input_epoch is not None:
            command += ["--editor-links-epoch", input_epoch, "--editor-links-receiver", str(receiver)]
        return subprocess.run(command, capture_output=True, text=True)

    def test_both_explicit_exports_round_trip_all_archived_rows(self):
        archive = self.archive.read_bytes()
        self.assertEqual(hashlib.sha256(archive).hexdigest(), self.archive_sha)
        old_rows = json.loads(archive)
        data = json.loads((ROOT / "historical-registry/research/curation.json").read_bytes())
        research = {"Master registry": [{"id": row["entity_id"]} for row in old_rows], "Sources": data["sources"]}
        roster = {row["canonical_id"] for row in registry.csv_read(ROOT / "FACTION-ROSTER.csv")}
        tracked = (ROOT / self.workbook).read_bytes()
        self.assertEqual(hashlib.sha256(tracked).hexdigest(), self.workbook_sha)
        with tempfile.TemporaryDirectory() as directory:
            resolved, byte_sets = {}, {}
            for context in (epoch.BEFORE, epoch.AFTER):
                for trial in (1, 2):
                    output = Path(directory) / f"{context}-{trial}"
                    run = self.build(output, context)
                    self.assertEqual(run.returncode, 0, run.stderr)
                    for parent in ("research", "reproduce/historical-registry/research"):
                        self.assertEqual((output / parent / self.archive.name).read_bytes(), archive)
                    self.assertEqual((output / self.workbook.name).read_bytes(), tracked)
                    manifest = json.loads((output / "manifest.json").read_bytes())
                    self.assertEqual(manifest["workbook"], self.workbook.name)
                    self.assertEqual(manifest["workbook_sha256"], self.workbook_sha)
                    v3 = output / self.v3
                    document = json.loads(v3.read_bytes())
                    self.assertEqual(document["faction_ids"], epoch.binding(context))
                    if context == epoch.BEFORE:
                        self.assertEqual(document["links"], old_rows)
                    resolved[context] = registry.reviewed_links(v3, research, roster, ROOT)
                    self.assertEqual(len(resolved[context]), 15)
                    snapshot = {p.relative_to(output): p.read_bytes() for p in output.rglob("*") if p.is_file()}
                    if trial == 1:
                        byte_sets[context] = snapshot
                    else:
                        self.assertEqual(byte_sets[context], snapshot)
            self.assertNotEqual(byte_sets[epoch.BEFORE].pop(self.v3), byte_sets[epoch.AFTER].pop(self.v3))
            self.assertEqual(byte_sets[epoch.BEFORE], byte_sets[epoch.AFTER])
            self.assertEqual(resolved[epoch.BEFORE], resolved[epoch.AFTER])
            self.assertEqual(resolved[epoch.AFTER]["DLVA-0365"]["editor_faction_ids"], ["lombard_league"])
            self.assertEqual(resolved[epoch.AFTER]["DLVA-0352"]["editor_faction_ids"], ["caddo_communities"])
            self.assertEqual(self.archive.read_bytes(), archive)

    def test_legacy_release_without_flags_keeps_only_the_frozen_links(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "release"
            run = self.build(output)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual((output / "research" / self.archive.name).read_bytes(), self.archive.read_bytes())
            self.assertFalse((output / "research/editor-reference-links-v3.json").exists())

    def test_wrong_provider_is_refused_before_output_exists(self):
        needed = ("CURRENT-BUILD.json", epoch.CATALOGUE["repository_path"], DESCRIPTOR, SELECTED_DESCRIPTOR)
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            receiver = directory / "wrong"
            copy_paths(ROOT, receiver, needed)
            output = directory / "absent-release"
            (receiver / SELECTED_DESCRIPTOR).write_bytes((receiver / DESCRIPTOR).read_bytes())
            run = self.build(output, epoch.BEFORE, receiver)
            self.assertNotEqual(run.returncode, 0, run.stdout)
            self.assertIn("epoch receiver/catalogue pin differs", run.stderr)
            self.assertFalse(output.exists())

            (receiver / "CURRENT-BUILD.json").unlink()
            run = self.build(output, epoch.AFTER, receiver)
            self.assertNotEqual(run.returncode, 0, run.stdout)
            self.assertIn("requires the selected authoring receiver", run.stderr)
            self.assertFalse(output.exists())

    def test_wrong_workbook_is_refused_before_output_exists(self):
        needed = ("CURRENT-BUILD.json", epoch.CATALOGUE["repository_path"],
                  SELECTED_DESCRIPTOR, self.workbook)
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            receiver = directory / "wrong-workbook"
            copy_paths(ROOT, receiver, needed)
            workbook = receiver / self.workbook
            raw = workbook.read_bytes()
            workbook.write_bytes(bytes([raw[0] ^ 1]) + raw[1:])
            output = directory / "absent-release"
            run = self.build(output, epoch.AFTER, receiver)
            self.assertEqual(run.returncode, 2, run.stdout)
            self.assertIn(self.workbook.as_posix(), run.stderr)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()

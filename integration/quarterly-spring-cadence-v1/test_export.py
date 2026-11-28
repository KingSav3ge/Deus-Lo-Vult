import codecs
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import export
import picker


class PickerExportTests(unittest.TestCase):
    def setUp(self):
        temporary = self.enterContext(tempfile.TemporaryDirectory())
        self.work = Path(temporary).resolve()
        self.root = self.work / "input"
        self.root.mkdir()
        self.before, self.v2, self.terminal = [
            codecs.BOM_UTF16_LE + value.encode("utf-16-le")
            for value in ("old suffix", "v2 suffix", "final suffix")
        ]

        def change(before, after, old, new, key):
            return {
                "before": picker.pin(before), "after": picker.pin(after),
                "changes": [{
                    "key": key, "before_byte": 2, "after_byte": 2,
                    "before": old, "after": new,
                }],
            }

        self.stages = {
            "picker_v2": change(self.before, self.v2, "old", "v2", "IMPERIAL_CAMPAIGN_TEST_DESCR"),
            "jerusalem": change(self.v2, self.terminal, "v2", "final", "IMPERIAL_CAMPAIGN_JERUSALEM_DESCR"),
        }
        self.enterContext(patch.object(picker, "stages", return_value=self.stages))
        files = {}
        for target in picker.PATHS:
            relative = export.PROFILE / target
            path = self.root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(self.before)
            files[target.as_posix()] = {
                **picker.pin(self.before), "repository_path": relative.as_posix(),
            }
        self.manifest = self.root / export.MANIFEST
        self.manifest.parent.mkdir(parents=True)
        self.manifest.write_text(json.dumps({"files": files}))

    def canonical_stub(self, root, output):
        self.assertEqual(root, self.root)
        output.mkdir()
        (output / "example").write_bytes(b"unchanged default")

    def test_explicit_v2_and_jerusalem_chain_and_full_inverse(self):
        for flags, expected in (
            ({"picker_v2"}, self.v2),
            ({"picker_v2", "jerusalem"}, self.terminal),
        ):
            with self.subTest(flags=sorted(flags)):
                output = self.work / ("out" + str(len(flags)))
                restored = self.work / ("back" + str(len(flags)))
                with patch.object(export, "canonical_export", self.canonical_stub):
                    export.stage(self.root, output, flags)
                export.stage(self.root, restored, flags, reverse_export=output)
                for target in picker.PATHS:
                    self.assertEqual((output / "runtime-delta" / target).read_bytes(), expected)
                    self.assertEqual((restored / target).read_bytes(), self.before)
                self.assertEqual((output / "example").read_bytes(), b"unchanged default")

    def test_default_does_not_inspect_any_optional_providers(self):
        with patch.object(export, "plan", side_effect=AssertionError("unexpected optional preflight")):
            with patch.object(export, "canonical_export", self.canonical_stub):
                output = self.work / "default"
                export.stage(self.root, output, set())
        self.assertEqual(list(output.iterdir()), [output / "example"])

    def test_jerusalem_requires_v2(self):
        with self.assertRaisesRegex(ValueError, "requires --picker-v2"):
            export.stage(self.root, self.work / "absent", {"jerusalem"})
        self.assertFalse((self.work / "absent").exists())

    def test_refuses_mixed_mirrors_even_with_rewritten_selection_pin(self):
        target = picker.PATHS[1]
        (self.root / export.PROFILE / target).write_bytes(self.v2)
        manifest = json.loads(self.manifest.read_bytes())
        manifest["files"][target.as_posix()].update(picker.pin(self.v2))
        self.manifest.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "exact authoring pin"):
            export.stage(self.root, self.work / "absent", {"picker_v2"})
        self.assertFalse((self.work / "absent").exists())

    def test_refuses_provider_route_drift(self):
        manifest = json.loads(self.manifest.read_bytes())
        manifest["files"][picker.PATHS[1].as_posix()]["repository_path"] = "historical/elsewhere.txt"
        self.manifest.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "Selected provider differs"):
            export.plan(self.root, {"picker_v2"})

    def test_refuses_wrong_reviewed_offset(self):
        receipt = copy.deepcopy(self.stages["picker_v2"])
        receipt["changes"][0]["after_byte"] += 2
        with self.assertRaisesRegex(ValueError, "output offset differs"):
            picker.apply_stage(self.before, receipt)

    def test_inverse_rejects_changed_delta_or_wrong_options(self):
        output = self.work / "forward"
        with patch.object(export, "canonical_export", self.canonical_stub):
            export.stage(self.root, output, {"picker_v2", "jerusalem"})
        with self.assertRaisesRegex(ValueError, "receipt differs"):
            export.stage(self.root, self.work / "bad1", {"picker_v2"}, reverse_export=output)
        (output / "runtime-delta" / picker.PATHS[1]).write_bytes(self.v2)
        with self.assertRaisesRegex(ValueError, "postimage"):
            export.stage(self.root, self.work / "bad2", {"picker_v2", "jerusalem"}, reverse_export=output)
        self.assertFalse((self.work / "bad1").exists())
        self.assertFalse((self.work / "bad2").exists())


if __name__ == "__main__":
    unittest.main()

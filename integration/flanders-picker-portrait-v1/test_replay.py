import contextlib
import io
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import replay


class PortableReplay(unittest.TestCase):
    def setUp(self):
        handle = TemporaryDirectory()
        self.addCleanup(handle.cleanup)
        self.root = Path(handle.name)
        self.contract = replay.load_contract()
        self.image = replay.HEADER + b"\1" * (191 * 280 * 4)
        self.contract["portrait"] = self.pin(self.image)
        self.put(self.contract["source"], self.image)
        self.target = self.root / self.contract["destination"]
        self.target.parent.mkdir(parents=True, exist_ok=True)
        (self.root / "packs").mkdir()
        for name in self.contract["preserve"]:
            body = name.encode()
            self.put(name, body)
            self.contract["preserve"][name] = self.pin(body)

    @staticmethod
    def pin(body):
        return {"bytes": len(body), "sha256": replay.digest(body)}

    def put(self, name, body):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)

    def test_exact_one_file_scratch_roundtrip(self):
        before = set(self.root.rglob("*"))
        body = replay.derive(self.root, self.contract, "before")
        with self.target.open("xb") as output:
            output.write(body)
        self.assertEqual(set(self.root.rglob("*")) - before, {self.target})
        self.assertEqual(replay.derive(self.root, self.contract, "after"), self.image)
        self.target.unlink()
        self.assertEqual(replay.derive(self.root, self.contract, "before"), self.image)
        self.assertEqual(set(self.root.rglob("*")), before)

    def test_default_cli_emits_metadata_and_does_not_write(self):
        before = set(self.root.rglob("*"))
        with patch.object(sys, "argv", ["replay.py", "--receiver", str(self.root)]), patch.object(
            replay, "load_contract", return_value=self.contract
        ), contextlib.redirect_stdout(io.StringIO()) as output:
            replay.main()
        result = json.loads(output.getvalue())
        self.assertEqual(result["protected_pins"], 12)
        self.assertEqual(result["state"], "before")
        self.assertEqual(result["portrait"], self.pin(self.image))
        self.assertEqual(set(self.root.rglob("*")), before)

    def test_before_rejects_occupied_exact_match(self):
        self.target.write_bytes(self.image)
        with self.assertRaisesRegex(ValueError, "destination state"):
            replay.derive(self.root, self.contract, "before")

    def test_after_rejects_vacancy_or_wrong_body(self):
        with self.assertRaisesRegex(ValueError, "destination state"):
            replay.derive(self.root, self.contract, "after")
        self.target.write_bytes(self.image[:-1] + b"\0")
        with self.assertRaisesRegex(ValueError, "stale body"):
            replay.derive(self.root, self.contract, "after")

    def test_no_case_or_extension_alias(self):
        for name in ("Flanders.tga", "flanders.tga.dds", "flanders.dds", "FLANDERS"):
            with self.subTest(name=name):
                alias = self.target.with_name(name)
                alias.touch()
                try:
                    with self.assertRaisesRegex(ValueError, "competing alias"):
                        replay.derive(self.root, self.contract, "before")
                finally:
                    alias.unlink()

    def test_refuses_mod_pack_fallback(self):
        self.put("packs/example.pack", b"x")
        with self.assertRaisesRegex(ValueError, "pack directory"):
            replay.derive(self.root, self.contract, "before")

    def test_refuses_hardlinked_donor(self):
        donor = self.root / self.contract["source"]
        os.link(donor, self.root / "alias")
        with self.assertRaisesRegex(ValueError, "linked file"):
            replay.derive(self.root, self.contract, "before")

    def test_refuses_stale_control_in_either_state(self):
        protected = "data/text/english/expanded.txt"
        self.put(protected, b"x" * len(protected))
        with self.assertRaisesRegex(ValueError, "stale body"):
            replay.derive(self.root, self.contract, "before")
        self.target.write_bytes(self.image)
        with self.assertRaisesRegex(ValueError, "stale body"):
            replay.derive(self.root, self.contract, "after")

    def test_refuses_wrong_image_even_with_updated_pin(self):
        wrong = b"\0" * len(self.image)
        self.put(self.contract["source"], wrong)
        self.contract["portrait"] = self.pin(wrong)
        with self.assertRaisesRegex(ValueError, "portrait layout"):
            replay.derive(self.root, self.contract, "before")


if __name__ == "__main__":
    unittest.main()

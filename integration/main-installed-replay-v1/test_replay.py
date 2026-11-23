"""Check the promoted installed replays without writing into a receiver."""

from pathlib import Path
from tempfile import TemporaryDirectory
import os
import unittest
from unittest.mock import patch

import aarhus
import guild_credit
import height
import hre_crest

HRE_PINS = {
    "normal": "effd161d3c3aca897e6650eba13b926a82b50a50a28d8b6ebd9b8e7fb0de2cad",
    "grey": "34b34bb8c800e6caf552eab7a2e292feb19b2828ffd13faa5cf75c4809eb1de6",
    "roll": "69de9079979fec26d5ff9b782ee4d3fa4403970a1b589112fa6cd2d762ce6471",
    "select": "69e1134013d972ee7198c892a57140572497c8f42417e0290041b70b325498e5",
}


class HeightReplayTests(unittest.TestCase):
    def setUp(self):
        self.start = b"header00aaaaCCCC"
        first = b"header00bbbbCCCC"
        self.final = b"header00bbbbDDDD"
        steps = (
            (8, b"aaaa", b"bbbb", height.digest(self.start), height.digest(first)),
            (12, b"CCCC", b"DDDD", height.digest(first), height.digest(self.final)),
        )
        size = patch.object(height, "SIZE", len(self.start))
        size.start()
        self.addCleanup(size.stop)
        self.steps = steps

    def test_order_inverse_and_untouched_bytes(self):
        with patch.object(height, "STEPS", self.steps):
            self.assertEqual(height.replay(self.start), self.final)
            self.assertEqual(height.replay(self.final, reverse=True), self.start)
            self.assertEqual(self.start[:8], self.final[:8])

    def test_refuses_short_or_stale_data(self):
        with patch.object(height, "STEPS", self.steps):
            for drift in (self.start[:-1], b"header00aaaaCCCD", self.final):
                with self.subTest(drift=drift), self.assertRaisesRegex(ValueError, "preimage"):
                    height.replay(drift)

    def test_refuses_unaligned_word_wrong_word_and_wrong_postimage(self):
        step = self.steps[0]
        with self.assertRaisesRegex(ValueError, "aligned"):
            height.apply_step(self.start, (9, *step[1:]))
        with self.assertRaisesRegex(ValueError, "word differs"):
            height.apply_step(self.start, (step[0], b"xxxx", *step[2:]))
        with self.assertRaisesRegex(ValueError, "postimage"):
            height.apply_step(self.start, (*step[:4], "0" * 64))

    def test_refuses_repository_observed_profile_and_lfs_pointer(self):
        for pin in ("4f20d04466116dd137acba9884dcf7ba98bdd6571bcaf66922809f0b7ebcaad2",
                    "749e1e5c07144496375fc641a9e737d1cfb4be2bff2159ae344f757261a5add2"):
            with patch.object(height, "digest", return_value=pin):
                with self.assertRaisesRegex(ValueError, "preimage"):
                    height.replay(self.start)
        with self.assertRaisesRegex(ValueError, "preimage"):
            height.replay(b"version https://git-lfs.github.com/spec/v1\n")


class GuildReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Path(os.environ["DLVA_MAIN_GUILD_INPUT"]).read_bytes()

    def test_exact_installed_aarhus_bytes_restore_original(self):
        candidate = aarhus.replay(self.source)
        self.assertEqual(guild_credit.digest(candidate), aarhus.AARHUS)
        self.assertEqual(aarhus.replay(candidate, reverse=True), self.source)

    def test_rejects_stale_forward_and_reverse(self):
        candidate = aarhus.replay(self.source)
        with self.assertRaisesRegex(ValueError, "preimage"):
            aarhus.replay(candidate)
        with self.assertRaisesRegex(ValueError, "postimage"):
            aarhus.replay(candidate[:-1] + b"x", reverse=True)


class CrestTests(unittest.TestCase):
    def test_original_four_outputs_and_exclusive_destination(self):
        with TemporaryDirectory() as tmp:
            dest = Path(tmp) / "overlay"
            hre_crest.generate(dest)
            expected = set()
            for state, digest in HRE_PINS.items():
                relative = hre_crest.path_for(state)
                expected.add(relative)
                body = (dest / relative).read_bytes()
                self.assertEqual(guild_credit.digest(body), (13_968, digest))
                self.assertTrue(body.startswith(hre_crest.HEADER) and body.endswith(hre_crest.FOOTER))
            self.assertEqual({p.relative_to(dest).as_posix() for p in dest.rglob("*") if p.is_file()}, expected)
            with self.assertRaises(FileExistsError):
                hre_crest.generate(dest)


if __name__ == "__main__":
    unittest.main()

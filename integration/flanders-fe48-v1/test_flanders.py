from hashlib import sha256
from pathlib import Path
import unittest

from build_flanders import FOOTER, HEADER, ROOT, SIDE, build

EXPECTED = {
    "data/menu/symbols/fe_buttons_48/symbol48_flanders.tga": "847811ab8234f311e5597b6bdc8f7ca17f21e9f3f6e544d51682b259399a4985",
    "data/menu/symbols/fe_buttons_48/symbol48_flanders_grey.tga": "c54c88519bd4b43b1736cf38f268df91c7238dfb7fce7f9d56927577739573a1",
    "data/menu/symbols/fe_buttons_48/symbol48_flanders_roll.tga": "51f1640523d6fc9baeffd541c569d2133af07d4d88068df5b8c915a8e5c0daef",
    "data/menu/symbols/fe_buttons_48/symbol48_flanders_select.tga": "a5c8bdbc7d507c4c6d433fcdce9432937c1d352a8ff9baa6f038ce7f59c735b8"
}


def digest(body):
    return sha256(body).hexdigest()


class Crest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.assets = build()

    def test_four_exact_generated_files(self):
        self.assertEqual({name:digest(body) for name,body in self.assets.items()}, EXPECTED)
        for caller in self.assets:
            self.assertTrue(caller.startswith(ROOT+"/symbol48_flanders"))

    def test_format_and_transparency(self):
        masks = set()
        for body in self.assets.values():
            self.assertEqual(len(body),13968)
            self.assertEqual(body[:18],HEADER)
            self.assertEqual(body[-26:],FOOTER)
            alpha = body[21:-26:4]
            masks.add(alpha)
            self.assertEqual(len(alpha), SIDE*SIDE)
            self.assertEqual(sum(alpha[:SIDE]+alpha[-SIDE:]),0)
            self.assertEqual(sum(alpha[::SIDE]+alpha[SIDE-1::SIDE]),0)
            self.assertGreater(alpha.count(255),1300)
            self.assertTrue(any(0<a<255 for a in alpha))
        self.assertEqual(len(masks),1)

    def test_disabled_hover_and_select_differ(self):
        self.assertEqual(len(set(self.assets.values())),4)
        ordered = list(self.assets.values())
        normal,grey,roll,chosen = [b[18:-26] for b in ordered]
        self.assertLess(max(max(grey[i:i+3])-min(grey[i:i+3])
                            for i in range(0,len(grey),4)),20)
        self.assertGreater(sum(roll[2::4]),sum(normal[2::4]))
        self.assertGreater(sum(chosen[2::4]),sum(normal[2::4]))

    def test_rebuild_equals_staged_and_only_expected_payload(self):
        self.assertEqual(self.assets,build())
        here = Path(__file__).resolve().parent/"payload"
        if here.is_dir():
            self.assertEqual({p.relative_to(here).as_posix() for p in here.rglob("*") if p.is_file()},
                             set(self.assets))
            for name,body in self.assets.items():
                self.assertEqual((here/name).read_bytes(),body)


if __name__ == "__main__":
    unittest.main()

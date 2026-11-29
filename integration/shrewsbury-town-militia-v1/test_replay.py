"""Replay/refusal checks on the canonical source and explicit Leicester composition."""
from pathlib import Path
import json
import os
import unittest

import replay as r


class ReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source=Path(os.environ["SHREWSBURY_SOURCE_TEST"]).read_bytes()
        cls.leicester=Path(os.environ["SHREWSBURY_LEICESTER_SOURCE_TEST"]).read_bytes()

    def test_exact_authoring_profiles_preserve_other_bytes(self):
        for name, body in (("authoring",self.source),("authoring-after-leicester",self.leicester)):
            with self.subTest(profile=name):
                offset,_,_,_=r.PROFILES[name]
                out=r.replay(body,name)
                self.assertEqual(out,body[:offset]+b"Town Militia"+body[offset+8:])
                self.assertEqual(r.replay(out,name,inverse=True),body)
        manifest=json.loads(Path(__file__).with_name("PATCH.json").read_bytes())
        self.assertEqual(r.pin(self.source),tuple(manifest["before"]))
        self.assertEqual(r.pin(r.replay(self.source)),tuple(manifest["after"]))

    def test_cross_profile_repeat_and_unrelated_drift_hold(self):
        result=r.replay(self.source)
        for body, name in ((self.source,"runtime"),(result,"authoring"),
                           (self.leicester,"authoring"),(self.source.replace(r.PREFIX,b"not Roger",1),"authoring")):
            with self.subTest(profile=name),self.assertRaisesRegex(ValueError,"input pin differs"):
                r.replay(body,name)


if __name__=="__main__":
    unittest.main()

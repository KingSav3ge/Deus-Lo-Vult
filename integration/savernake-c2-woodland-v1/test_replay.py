"""Offline rejection tests with original source ledger, no native map copy."""
from copy import deepcopy
import json
import tempfile
import unittest
from pathlib import Path

import replay

class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.ledger=json.loads((replay.SRC/"SAVERNAKE-C2-HOLD.json").read_bytes())
    def test_exact_proposal(self):
        words=replay.checked_words(self.ledger)
        self.assertEqual(len(words),43)
        self.assertEqual(sum(x%2==y%2==1 for x,y,*_ in words),14)
    def test_unexpected_virtual_hash(self):
        self.ledger["B_virtual"]="f"*64
        with self.assertRaisesRegex(ValueError,"identity"):
            replay.checked_words(self.ledger)
    def test_tampered_inverse(self):
        self.ledger["inverse"][0][-1]="000000"
        with self.assertRaisesRegex(ValueError,"invertible"):
            replay.checked_words(self.ledger)
    def test_wrong_raster_offset(self):
        self.ledger["forward"][5][2]+=1
        with self.assertRaisesRegex(ValueError,"offset|position"):
            replay.checked_words(self.ledger)
    def test_wrong_centre(self):
        self.ledger["centres"][0][0]-=1
        with self.assertRaisesRegex(ValueError,"centres"):
            replay.checked_words(self.ledger)
    def test_duplicate_sample(self):
        self.ledger["forward"][1]=deepcopy(self.ledger["forward"][0])
        self.ledger["inverse"][1]=deepcopy(self.ledger["inverse"][0])
        with self.assertRaisesRegex(ValueError,"position"):
            replay.checked_words(self.ledger)
    def test_wrong_native_length(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/replay.LAYER
            p.write_bytes(b"not a native ground file")
            with self.assertRaisesRegex(ValueError,"size"):
                replay.hash_native(p,replay.checked_words(self.ledger))
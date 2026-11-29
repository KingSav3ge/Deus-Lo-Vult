import copy,json,unittest
from pathlib import Path
import replay

LEDGER=Path(__file__).with_name("BRESCIA-ONLY-LEDGER.json")

class BresciaPatchTests(unittest.TestCase):
    def setUp(self):
        self.data=json.loads(LEDGER.read_bytes())

    def test_exact_brescia_edit(self):
        rows=replay.checked_words(self.data)
        self.assertEqual(len(rows),61)
        self.assertEqual(sum(x%2==1 and y%2==1 for x,y,*_ in rows),17)

    def test_rejects_vertes_row(self):
        self.data["forward"][0]["region"]="vertes"
        with self.assertRaises(ValueError): replay.checked_words(self.data)

    def test_rejects_shifted_offset(self):
        for key in ("forward","rollback"):
            self.data[key][0]["offset"]+=3
        with self.assertRaises(ValueError): replay.checked_words(self.data)

    def test_rejects_inexact_rollback(self):
        self.data["rollback"][0]["new_hex"]="008000"
        with self.assertRaises(ValueError): replay.checked_words(self.data)

    def test_rejects_duplicate_row(self):
        for key in ("forward","rollback"):
            self.data[key][1]=copy.deepcopy(self.data[key][0])
        with self.assertRaises(ValueError): replay.checked_words(self.data)
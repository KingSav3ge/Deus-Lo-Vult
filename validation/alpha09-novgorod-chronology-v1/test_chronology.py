import copy
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from chronology import validate, CALENDAR_PATH

ROOT = Path(os.environ['DLVA_REVIEW_ROOT'])
FIXTURE = json.loads(Path(__file__).with_name('fixture.json').read_text())

class ChronologyTests(unittest.TestCase):
    def reject(self, edit):
        f = copy.deepcopy(FIXTURE)
        edit(f)
        with self.assertRaises(ValueError):
            validate(f, ROOT)

    def test_exact_fixture(self):
        r = validate(FIXTURE, ROOT)
        self.assertEqual([e['played_turn'] for e in r['events']], [1, 2])
        self.assertEqual([e['earliest_boundary_review'] for e in r['events']], ['1180-07-01', '1180-10-01'])
        self.assertFalse(r['execute'])

    def test_historical_days_preserved(self):
        r = validate(FIXTURE, ROOT)
        self.assertEqual([e['historical_date'] for e in r['events']], ['1180-06-14', '1180-08-17'])
        self.assertEqual([(e['window']['start_inclusive'], e['window']['end_exclusive']) for e in r['events']], [('1180-04-14', '1180-07-01'), ('1180-07-01', '1180-10-01')])

    def test_boundaries_and_invalid_days(self):
        spec = importlib.util.spec_from_file_location('quarters', ROOT / CALENDAR_PATH)
        c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
        self.assertEqual([c.index_containing_date(d) for d in ['1180-06-30','1180-07-01','1180-09-30','1180-10-01']], [0,1,1,2])
        for d in ['1180-04-13','1180-06-31']:
            with self.assertRaises(ValueError): c.index_containing_date(d)
        with self.assertRaises(ValueError): c.index_at_boundary('1180-06-14')

    def test_wrong_epoch(self):
        self.reject(lambda f: f.update(base_commit='0'*40))
        self.reject(lambda f: f.update(base_tree='0'*40))

    def test_day_not_boundary(self):
        self.reject(lambda f: f['events'][0].update(historical_date='1180-07-01'))

    def test_wrong_turn_and_order(self):
        self.reject(lambda f: f['events'][0].update(played_turn=2))
        self.reject(lambda f: f['events'].reverse())

    def test_no_inherited_heir(self):
        self.reject(lambda f: f['invitation'].update(inherited_heir=True))

    def test_no_caretaker_or_continuous_rule(self):
        self.reject(lambda f: f['intervening_authority'].update(appointed_caretaker='Invented'))
        self.reject(lambda f: f['intervening_authority'].update(continuous_incumbency_claim=True))

    def test_civic_date_and_office_separate(self):
        self.reject(lambda f: f['civic_turnover'].update(historical_date='1180-08-17'))
        self.reject(lambda f: f['civic_turnover'].update(office='prince'))

    def test_no_placeholder_binding(self):
        self.reject(lambda f: f['native'].update(actor_binding='Aleksandr'))
        self.reject(lambda f: f['source_scene_placeholder'].update(historical_identity='Mstislav'))

    def test_no_execution_or_facsimile_claim(self):
        self.reject(lambda f: f['native'].update(execute=True))
        self.reject(lambda f: f['evidence'].update(requested_pdf_read=True))

    def test_missing_duplicate_unknown_events(self):
        self.reject(lambda f: f['events'].pop())
        self.reject(lambda f: f['events'].append(copy.deepcopy(f['events'][0])))
        self.reject(lambda f: f['events'][0].update(id='unknown'))

    def test_tampered_or_missing_input(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for p in FIXTURE['inputs']:
                dest=root/p; dest.parent.mkdir(parents=True, exist_ok=True); dest.write_bytes((ROOT/p).read_bytes())
            target=root/CALENDAR_PATH; target.write_bytes(target.read_bytes()+b'\n')
            with self.assertRaises(ValueError): validate(FIXTURE, root)
            target.unlink()
            with self.assertRaises(FileNotFoundError): validate(FIXTURE, root)

    def test_deterministic_read_only(self):
        before={p:(ROOT/p).read_bytes() for p in FIXTURE['inputs']}
        self.assertEqual(validate(FIXTURE, ROOT), validate(FIXTURE, ROOT))
        self.assertEqual(before, {p:(ROOT/p).read_bytes() for p in FIXTURE['inputs']})

if __name__ == '__main__': unittest.main()

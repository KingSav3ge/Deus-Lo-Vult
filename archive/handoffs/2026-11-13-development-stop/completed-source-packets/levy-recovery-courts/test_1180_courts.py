import copy
import importlib.util
import json
from pathlib import Path
import sys
import types
import unittest

HERE = Path(__file__).resolve().parent
INPUTS = HERE / 'COURT-INPUTS.json'
if '--inputs' in sys.argv:
    at = sys.argv.index('--inputs'); INPUTS = Path(sys.argv[at + 1]); del sys.argv[at:at + 2]
spec = importlib.util.spec_from_file_location('court_join', HERE / 'reconcile_1180_courts.py')
tool = importlib.util.module_from_spec(spec); spec.loader.exec_module(tool)


class CourtJoinTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cfg = json.loads(INPUTS.read_bytes())
        docs = {}
        for name, pin in cfg['inputs'].items():
            raw = Path(pin['path']).read_bytes()
            assert tool.meta(raw) == {k: pin[k] for k in ('bytes', 'sha256')}
            docs[name] = raw
        cls.contract = json.loads(docs['contract']); cls.decisions = json.loads(docs['decisions'])
        cls.scene = docs['scene']; cls.ledger = json.loads(docs['ledger'])
        cls.parser = types.ModuleType('test_court_parser')
        exec(compile(docs['parser'], cfg['inputs']['parser']['path'], 'exec'), cls.parser.__dict__)

    def test_actual_93_commands_65_headers_56_safe_people_and_seven_seats(self):
        r = tool.join(self.contract, self.decisions, self.parser, self.scene, self.ledger)
        self.assertEqual((len(r['commands']), r['original_headers_joined'], len(r['safe_people'])), (93, 65, 56))
        self.assertEqual(sum(s['current_scene_ledger_fields_exact'] for s in r['seat_joins']), 7)
        self.assertEqual((len(r['date_decision_lane']), len(r['evidence_holds'])), (7, 8))
        self.assertEqual(r['engine_actor_assignments'], [])
        self.assertEqual(r['capital_assignments'], [])
        self.assertEqual(r['parentage_or_family_records_created'], 0)

    def test_native_identity_assignment_rejected(self):
        c = copy.deepcopy(self.contract); c['people'][0]['engine_actor_ref'] = 'Alan'
        with self.assertRaises(ValueError): tool.join(c, self.decisions, self.parser, self.scene, self.ledger)

    def test_original_character_state_header_change_rejected(self):
        changed = self.scene.replace(b'Alan, named character, male, leader, age 35',
                                     b'Alan, named character, male, leader, age 36', 1)
        self.assertNotEqual(changed, self.scene)
        with self.assertRaises(ValueError): tool.join(self.contract, self.decisions, self.parser, changed, self.ledger)

    def test_roster_or_selection_drift_rejected(self):
        for field in ['canonical_id', 'selection_class']:
            with self.subTest(field=field), self.assertRaises(ValueError):
                c = copy.deepcopy(self.contract); c['commands'][0][field] = 'unreviewed'
                tool.join(c, self.decisions, self.parser, self.scene, self.ledger)

    def test_duplicate_or_held_safe_identity_rejected(self):
        for duplicate in [True, False]:
            with self.subTest(duplicate=duplicate), self.assertRaises(ValueError):
                d = copy.deepcopy(self.decisions)
                ids = d['first_safe_correction_set']['catalogue_person_ids']
                held = next(p['person_id'] for p in self.contract['people'] if p['admission_lane'] != 'SAFE_ADDITIVE_RESEARCH_METADATA')
                ids.append(ids[0] if duplicate else held)
                tool.join(self.contract, d, self.parser, self.scene, self.ledger)

    def test_seat_drift_becomes_hold_and_never_assigns_capital(self):
        ledger = copy.deepcopy(self.ledger)
        candidate = self.contract['seat_candidates'][0]['current_authored_profile_join']['row']
        next(row for row in ledger if row['region'] == candidate['region'])['xy'][0] += 1
        r = tool.join(self.contract, self.decisions, self.parser, self.scene, ledger)
        self.assertEqual(sum(s['current_scene_ledger_fields_exact'] for s in r['seat_joins']), 6)
        self.assertEqual(r['capital_assignments'], [])

    def test_research_chronology_and_source_qualifiers_preserved(self):
        r = tool.join(self.contract, self.decisions, self.parser, self.scene, self.ledger)
        for person in r['safe_people']:
            source = next(p for p in self.contract['people'] if p['person_id'] == person['person_id'])
            self.assertEqual(person, source)
            self.assertIsNone(person['engine_actor_ref'])
        self.assertEqual(r['date_decision_lane'], self.decisions['opening_date_decisions'])
        self.assertEqual(r['research_sources'], self.contract['sources'])

    def test_read_only_deterministic_and_no_automatic_family_tree(self):
        c = copy.deepcopy(self.contract); d = copy.deepcopy(self.decisions)
        a = tool.join(c, d, self.parser, self.scene, self.ledger)
        b = tool.join(c, d, self.parser, self.scene, self.ledger)
        self.assertEqual(a, b)
        self.assertEqual(c, self.contract); self.assertEqual(d, self.decisions)
        self.assertEqual(a['complete_family_certifications'], 0)
        self.assertEqual(a['native_effects'], [])


if __name__ == '__main__':
    unittest.main(verbosity=2)

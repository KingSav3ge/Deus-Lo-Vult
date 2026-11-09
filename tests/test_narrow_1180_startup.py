"""Pinned source-only qualification for the narrowed 1180 startup component.

Reads only the named frozen f684 image, exact Core binder and private proposal.
One small private output is retained; no runtime, library or native process use.
"""
import base64
import hashlib
import importlib.util
import itertools
import json
import os
import tempfile
from pathlib import Path
import re
import unittest
import uuid

HERE = Path(__file__).resolve().parent
PROPOSAL = HERE.parent
REVIEW = PROPOSAL.parent
BASE = Path(os.environ.get('DLVA_STARTUP_SOURCE_IMAGE', r'C:\Users\ian_c\Documents\DLVA\work\resume-20261109\americas-build-20261109-02'))
BINDER = Path(os.environ.get('DLVA_STARTUP_REQUIRED_BASE', r'C:\Users\ian_c\Documents\DLVA\work\beta-integration-20261109\reviews\required-base-binder\actual-bind-02'))
DECISION = PROPOSAL / 'integration/narrow-startup/THORN-POLICY.json'
SPEC = importlib.util.spec_from_file_location('narrow_startup_under_test', PROPOSAL / 'tools/build_narrow_1180_startup.py')
producer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(producer)

TRAITS = 'data/export_descr_character_traits.txt'
ANC = 'data/export_descr_ancillaries.txt'
SCENE = 'data/world/maps/campaign/imperial_campaign/descr_strat.txt'
DEFS = 'data/world/maps/base/descr_regions.txt'
EXPECTED = {
    TRAITS: (1078837, 'f7fa8a3593470e0c97d864f23d1ea0e2c032e347834b4899849712781a22c96b'),
    ANC: (740729, '037c5e3f5b03ca1d6525f2a1ba4f924209a917a767d9a49f000e1c72ecbb5a2e'),
    SCENE: (333089, '8f0cf417fb42589a253ebf02d667f7a6f0aef4c427722f7f298b18c330a30231'),
}
ORIGINAL = {
    TRAITS: '3ded527b79edd2f0a27914ec9c2176fb6a022a35fba0e57b8eeb53b37c99aeaf',
    ANC: '20669b5898383ca3fa78c6da8669311a93898c111e9f90e967c60dc849a6179d',
    SCENE: '602170967759d3e269d06ba1bbc77b0d5b288d74cd1b82e5ddf0e477a57cabdf',
}

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def trigger_map(raw):
    return {r['name']: r['raw'] for r in producer.records(raw) if r['kind'] == 'Trigger'}

def settlement_rows(raw):
    rows = []
    for m in re.finditer(rb'(?m)^[ \t]*settlement(?:[ \t]+castle)?[ \t]*\r?$', raw):
        start = raw.index(b'{', m.end())
        depth = 0
        for i in range(start, len(raw)):
            depth += raw[i] == 123
            depth -= raw[i] == 125
            if depth == 0:
                block = raw[m.start():i+1]
                fields = {}
                for key in ('region', 'level', 'population'):
                    values = re.findall(rb'(?m)^[ \t]*' + key.encode() + rb'[ \t]+([^\r\n;]+)', block)
                    if len(values) != 1:
                        raise AssertionError('Ambiguous settlement field: ' + key)
                    fields[key] = values[0].strip().decode('ascii')
                rows.append(fields)
                break
        else:
            raise AssertionError('Unbalanced settlement')
    return rows

@unittest.skipUnless((BASE / 'BUILD-RECEIPT.json').is_file() and (BINDER / 'REQUIRED-BASE-BINDING-RECEIPT.json').is_file(), 'Explicit pinned source/Core fixtures unavailable; pure guard/replay tests still run')
class NarrowStartupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = {p: (BASE / p).read_bytes() for p in (*EXPECTED, DEFS)}
        cls.input_hashes = {p: sha(v) for p, v in cls.inputs.items()}
        cls.core = (BINDER / 'payload' / TRAITS).read_bytes()
        cls.binding = json.loads((BINDER / 'REQUIRED-BASE-BINDING-RECEIPT.json').read_bytes())
        cls.decision = json.loads(DECISION.read_bytes())
        cls.output = Path(os.environ.get('DLVA_STARTUP_TEST_OUTPUT_ROOT', tempfile.gettempdir())) / ('dlva-narrow-startup-tests-' + uuid.uuid4().hex)
        cls.result = producer.build(BASE, BINDER, DECISION, cls.output)
        cls.component = json.loads((cls.output / 'STARTUP-COMPONENT.json').read_bytes())
        cls.targets = {r['path']: r for r in cls.component['targets']}
        cls.finals = {p: (cls.output / 'payload' / p).read_bytes() for p in EXPECTED}

    def test_exact_three_target_contract(self):
        self.assertEqual(self.component['schema'], 'dlva-byte-component/1')
        self.assertEqual(set(self.targets), set(EXPECTED))
        self.assertEqual(len(self.component['targets']), 3)

    def test_golden_native_postimages(self):
        for path, (size, digest) in EXPECTED.items():
            with self.subTest(path=path):
                self.assertEqual(len(self.finals[path]), size)
                self.assertEqual(sha(self.finals[path]), digest)
                self.assertEqual(self.targets[path]['after'], {'bytes': size, 'sha256': digest})

    def test_every_component_uses_original_f684_baseline(self):
        for path, digest in ORIGINAL.items():
            with self.subTest(path=path):
                self.assertEqual(sha(self.inputs[path]), digest)
                self.assertEqual(self.targets[path]['before'], producer.pin(self.inputs[path]))

    def test_forward_and_inverse_bytes(self):
        for path, target in self.targets.items():
            with self.subTest(path=path):
                self.assertEqual(producer.replay(self.inputs[path], target['spans']), self.finals[path])
                self.assertEqual(producer.replay(self.finals[path], producer.inverse(target['spans'])), self.inputs[path])

    def test_all_48_required_programs_byte_exact(self):
        required = self.binding['required_programs_preserved']
        self.assertEqual(len(required), 48)
        core, final = trigger_map(self.core), trigger_map(self.finals[TRAITS])
        for name, digest in required.items():
            with self.subTest(program=name):
                self.assertEqual(sha(core[name]), digest)
                self.assertEqual(core[name], final[name])

    def test_two_trait_positive_programs_held(self):
        before, after = trigger_map(self.core), trigger_map(self.finals[TRAITS])
        self.assertEqual(set(before) - set(after), {'Seat_of_Power_teutons_01', 'Reconciled_to_Nobility_teutons_01'})
        self.assertEqual((len(before), len(after)), (2101, 2099))

    def test_346_ancillary_positive_programs_held(self):
        before, after = trigger_map(self.inputs[ANC]), trigger_map(self.finals[ANC])
        held = {row['trigger'] for row in self.decision['positive_hold_rows'] if row['native_path'] == ANC}
        self.assertEqual(len(held), 346)
        self.assertEqual(set(before) - set(after), held)
        before_records = [r for r in producer.records(self.inputs[ANC]) if r['kind'] == 'Trigger']
        after_records = [r for r in producer.records(self.finals[ANC]) if r['kind'] == 'Trigger']
        self.assertEqual((len(before_records), len(after_records)), (1616, 1270))
        self.assertEqual([sha(r['raw']) for r in before_records if r['name'] not in held], [sha(r['raw']) for r in after_records])
        self.assertEqual(len(set(after) - set(before)), 0)

    def test_negative_cleanup_keeps_four_guards_and_effect(self):
        name = 'Seat_of_Power_teutons_02a'
        before, after = trigger_map(self.core)[name], trigger_map(self.finals[TRAITS])[name]
        line = b'\tand not SettlementName Thorn\r\n'
        self.assertEqual(before.count(line), 1)
        self.assertEqual(after, before.replace(line, b''))
        self.assertEqual(len(before) - len(after), 31)
        self.assertEqual(sha(after), 'b64a41499a78500986b83d95999c0681f07580c31d4d77e54d48521443460659')
        for guards in itertools.product((False, True), repeat=4):
            self.assertEqual(all((guards[0], not False, *guards[1:])), all(guards))

    def test_traits_and_ancillary_definitions_unchanged(self):
        for path, before in ((TRAITS, self.core), (ANC, self.inputs[ANC])):
            with self.subTest(path=path):
                extract = lambda raw: [(r['kind'], r['name'], r['raw']) for r in producer.records(raw) if r['kind'] != 'Trigger']
                self.assertEqual(extract(before), extract(self.finals[path]))

    def test_no_active_thorn_references_or_fake_alias(self):
        for path in (TRAITS, ANC):
            active = b'\n'.join(line.split(b';', 1)[0].strip() for line in self.finals[path].splitlines())
            self.assertIsNone(re.search(rb'\b(?:SettlementName|I_SettlementOwner)\s+Thorn\b', active))
        namespace = producer.source_namespace(self.inputs[DEFS], self.inputs[SCENE])
        self.assertFalse(namespace['Thorn_defined'])
        self.assertEqual(namespace['scenario_settlements'], 1613)
        self.assertEqual(namespace['actors'], 93)

    def test_namespace_with_bound_thorn_rejected(self):
        defs = self.inputs[DEFS]
        token = b'\tLerwick\n'
        self.assertEqual(defs.count(token), 1)
        altered = defs.replace(token, b'\tThorn\n')
        with self.assertRaises(ValueError):
            producer.source_namespace(altered, self.inputs[SCENE])

    def test_narrow_rejects_unexpected_negative_payload(self):
        changed = self.core.replace(b'and not SettlementName Thorn', b'and not I_SettlementOwner Thorn')
        with self.assertRaises(ValueError):
            producer.narrow(changed, TRAITS, self.decision)

    def test_population_single_token_diff_and_nonconservation(self):
        before, after = self.inputs[SCENE], self.finals[SCENE]
        changes = [i for i, pair in enumerate(zip(before, after)) if pair[0] != pair[1]]
        self.assertEqual(len(changes), 1)
        self.assertEqual((before[changes[0]], after[changes[0]]), (ord('6'), ord('5')))
        b, a = settlement_rows(before), settlement_rows(after)
        self.assertEqual(len(a), 1613)
        delta = [(x, y) for x, y in zip(b, a) if x != y]
        self.assertEqual(len(delta), 1)
        self.assertEqual(delta[0][0], {'region': 'Chilapan_Milli_province', 'level': 'village', 'population': '1600'})
        self.assertEqual(delta[0][1], {'region': 'Chilapan_Milli_province', 'level': 'village', 'population': '1500'})
        self.assertEqual(sum(int(r['population']) for r in b), 670800)
        self.assertEqual(sum(int(r['population']) for r in a), 670700)

    def test_calendar_and_context_remain_separate(self):
        before, after = self.inputs[SCENE], self.finals[SCENE]
        self.assertEqual(re.findall(rb'(?m)^timescale\s+([^\s;]+)', after), [b'0.50'])
        self.assertEqual(before[-200:], after[-200:])
        self.assertNotIn(b'campaign_script', after[-200:])

    def test_hanse_does_not_weaken_four_city_rules(self):
        before, after = trigger_map(self.inputs[ANC]), trigger_map(self.finals[ANC])
        names = [name for name in before if name.startswith('H_Hanse')]
        retained = [name for name in names if name in after]
        self.assertEqual((len(names), len(retained)), (595, 255))
        for name in retained:
            self.assertEqual(before[name], after[name])
            self.assertEqual(len(re.findall(rb'I_SettlementOwner\s+', after[name])), 4)

    def test_existing_output_refused_without_mutation(self):
        old = (self.output / 'STARTUP-COMPONENT.json').read_bytes()
        with self.assertRaises((ValueError, FileExistsError)):
            producer.build(BASE, BINDER, DECISION, self.output)
        self.assertEqual((self.output / 'STARTUP-COMPONENT.json').read_bytes(), old)

    def test_output_has_receipt_and_preserved_archive(self):
        for name in ('BUILD-RECEIPT.json', 'HELD-THORN-RESTORATION.json'):
            raw = (self.output / name).read_bytes()
            self.assertIsInstance(json.loads(raw), dict)
            self.assertGreater(len(raw), 100)

    def test_held_archive_preserves_all_exact_payloads(self):
        archive = json.loads((self.output / 'HELD-THORN-RESTORATION.json').read_bytes())
        self.assertEqual(len(archive['rules']), 349)
        self.assertEqual(sum(r['action'].startswith('hold_complete') for r in archive['rules']), 348)
        for row in archive['rules']:
            with self.subTest(trigger=row['trigger']):
                payload = base64.b64decode(row['payload_base64'], validate=True)
                receiver = self.core if row['native_path'] == TRAITS else self.inputs[ANC]
                at = row['source_offset']
                self.assertEqual(producer.pin(payload), row['payload'])
                self.assertEqual(receiver[at:at+len(payload)], payload)
                self.assertEqual(trigger_map(receiver)[row['trigger']], payload)
        negative = [r for r in archive['rules'] if r['action'] == 'remove_true_negative_location_conjunct']
        self.assertEqual(len(negative), 1)
        self.assertEqual(base64.b64decode(negative[0]['removed_span_base64']), b'\tand not SettlementName Thorn\r\n')
        self.assertEqual(set(archive['whole_source_inverse']), set(EXPECTED))
        for path, inverse in archive['whole_source_inverse'].items():
            self.assertEqual(producer.replay(self.finals[path], inverse), self.inputs[path])

    def test_inputs_preserved(self):
        for path, digest in self.input_hashes.items():
            self.assertEqual(sha((BASE / path).read_bytes()), digest)

class PureGuardAndReplayTests(unittest.TestCase):
    SAMPLE = (b'Trigger Cleanup\nWhenToTest CharacterTurnEnd\nCondition EndedInSettlement\n'
              b'\tand not SettlementName Thorn\n\tand FactionType teutons\n'
              b'\tand IsFactionLeader\n\tand Trait Seat_of_Power = 1\n'
              b'Affects Seat_of_Power -1 Chance 100\n')

    def test_valid_flat_negative_guard_grammar(self):
        review = producer.condition_review(self.SAMPLE)
        self.assertEqual(review['polarity'], 'negative')
        self.assertEqual(review['predicate'], 'SettlementName')
        self.assertEqual(review['other_conjuncts'], 4)

    def test_mixed_or_expression_rejected(self):
        with self.assertRaises(ValueError):
            producer.condition_review(self.SAMPLE.replace(b'and FactionType', b'or FactionType'))

    def test_wrong_event_rejected(self):
        with self.assertRaises(ValueError):
            producer.condition_review(self.SAMPLE.replace(b'CharacterTurnEnd', b'CharacterTurnStart'))

    def test_replay_rejects_overlapping_or_wrong_preimage(self):
        with self.assertRaises(ValueError):
            producer.replay(b'abcdef', [{'offset': 1, 'old_hex': b'xx'.hex(), 'new_hex': ''}])
        with self.assertRaises(ValueError):
            producer.replay(b'abcdef', [{'offset': 1, 'old_hex': b'bc'.hex(), 'new_hex': ''}, {'offset': 2, 'old_hex': b'c'.hex(), 'new_hex': ''}])

    def test_replay_inverse_preserves_insertions_and_deletions(self):
        spans = [{'offset': 1, 'old_hex': b'bc'.hex(), 'new_hex': b'XYZ'.hex()}, {'offset': 5, 'old_hex': b'f'.hex(), 'new_hex': ''}]
        post = producer.replay(b'abcdef', spans)
        self.assertEqual(post, b'aXYZde')
        self.assertEqual(producer.replay(post, producer.inverse(spans)), b'abcdef')

if __name__ == '__main__':
    unittest.main(verbosity=2)

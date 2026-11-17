"""Actual checked-in table proof and bounded refusal controls; no game/copy."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
import proof as p

ROOT = Path(os.environ.get('DLVA_ALPHA09_SOURCE_ROOT', Path(__file__).resolve().parents[2]))


class PatchAndRollback(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.after = {n: (ROOT / 'authoring/current-source36' / n).read_bytes() for n in p.TARGETS}
        cls.before = p.transform_pair(cls.after, True)

    def test_actual_checked_in_controls_and_source_witnesses(self):
        r = p.verify_source(ROOT)
        self.assertEqual((r['control_pins_checked'], r['targets'], r['net_bytes']), (8, 2, 84))
        self.assertFalse(r['execution_authorized'])
        self.assertEqual(r['native_stages'], 'ALL_NOT_RUN')

    def test_forward_and_inverse_exact(self):
        self.assertEqual(p.transform_pair(self.before), self.after)
        self.assertEqual(p.transform_pair(self.after, True), self.before)

    def test_input_order_does_not_change_association(self):
        self.assertEqual(p.transform_pair(dict(reversed(list(self.before.items())))), self.after)

    def test_each_prefix_is_unchanged(self):
        for n in p.TARGETS:
            self.assertEqual(self.after[n][:-42], self.before[n])
            self.assertEqual(self.after[n][-42:], p.ATOM)

    def test_bom_lf_eof_and_case_preserved(self):
        for raw in self.before.values():
            self.assertTrue(raw.startswith(b'\xff\xfe'))
            text = raw[2:].decode('utf-16-le')
            self.assertNotIn('\r', text)
            self.assertTrue(text.endswith('\n'))
            self.assertIn('{wasteland}wasteland', text)
            self.assertNotIn('{Wasteland}', text)

    def test_distinct_providers_remain_distinct(self):
        names = list(p.TARGETS)
        self.assertNotEqual(self.before[names[0]], self.before[names[1]])
        self.assertNotEqual(p.pin(self.after[names[0]]), p.pin(self.after[names[1]]))

    def test_missing_extra_or_case_alias_refused(self):
        a = self.before.copy();a.pop(next(iter(a)))
        b = self.before.copy();b['data/text/Extra.txt'] = b'fake'
        c = {n.upper(): v for n, v in self.before.items()}
        for x in (a, b, c):
            with self.subTest(paths=list(x)), self.assertRaises(ValueError):
                p.transform_pair(x)

    def test_swapped_provider_body_refused(self):
        names = list(p.TARGETS)
        x = {names[0]: self.before[names[1]], names[1]: self.before[names[0]]}
        with self.assertRaises(ValueError):
            p.transform_pair(x)

    def test_forward_refuses_already_applied_pair(self):
        with self.assertRaises(ValueError):
            p.transform_pair(self.after)

    def test_inverse_refuses_already_restored_pair(self):
        with self.assertRaises(ValueError):
            p.transform_pair(self.before, True)

    def test_mixed_state_refused_before_any_transform_returns(self):
        name = next(iter(p.TARGETS));x = self.before.copy();x[name] = self.after[name]
        for inverse in (False, True):
            with self.assertRaises(ValueError):
                p.transform_pair(x, inverse)

    def test_target_drift_refused_in_each_direction(self):
        for rows, inverse in ((self.before, False), (self.after, True)):
            for n in rows:
                x = rows.copy();x[n] += b'\0'
                with self.subTest(path=n, inverse=inverse), self.assertRaises(ValueError):
                    p.transform_pair(x, inverse)

    def test_unknown_direction_refused(self):
        for value in (1, None, 'forward'):
            with self.assertRaises(ValueError):
                p.transform_pair(self.before, value)

    def test_contract_drift_refused(self):
        raw = Path(p.__file__).with_name('CONTRACT.json').read_bytes()
        with self.assertRaisesRegex(ValueError, 'Unreviewed'):
            p.contract(raw + b'\n')

    def test_aggregate_cannot_substitute_for_complete_map(self):
        with self.assertRaises(ValueError):
            p.project_manifest({'files': 19070, 'bytes': 6031240694, 'sha256': p.MAPS['derived'][0][2]}, 'derived')

    def test_unknown_map_class_and_empty_map_refused(self):
        for kind in ('other', 'full', 'derived'):
            with self.assertRaises(ValueError):
                p.project_manifest({}, kind)

    def test_cli_reads_source_without_mutation(self):
        watched = [ROOT / 'authoring/current-source36' / n for n in p.TARGETS]
        before = [(p.pin(x.read_bytes()), x.stat().st_mtime_ns) for x in watched]
        run = subprocess.run([sys.executable, '-I', '-S', '-B', p.__file__, '--source-root', str(ROOT)], capture_output=True, text=True, timeout=20)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertFalse(json.loads(run.stdout)['execution_authorized'])
        self.assertEqual(before, [(p.pin(x.read_bytes()), x.stat().st_mtime_ns) for x in watched])


if __name__ == '__main__':
    unittest.main()

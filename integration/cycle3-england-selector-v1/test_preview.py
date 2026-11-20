import os
from pathlib import Path
import unittest

import preview


class EnglandPreviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(os.environ.get('DLVA_SOURCE_ROOT', '.')).resolve()
        cls.before = {name: preview.source_bytes(cls.root, preview.AUTHORING+name)
                      for name in preview.TARGETS}
        cls.after = preview.transform(cls.before)

    def test_exact_source_and_providers_and_runtime_postimages(self):
        proof = preview.prove_source(self.root)
        self.assertEqual('PASS_HELD_DRY_RUN_ONLY', proof['status'])
        self.assertEqual('NOT_REMEASURED', proof['physical_target_rows'])
        self.assertFalse(proof['execution_authorized'])
        self.assertEqual(set(preview.TARGETS), set(proof['targets']))
        for pins in proof['targets'].values():
            self.assertEqual({'before': preview.BEFORE, 'after': preview.AFTER}, pins)

    def test_one_sentence_and_preserved_byte_boundaries(self):
        original_sentence = preview.OLD.encode('utf-16-le')
        changed_sentence = preview.NEW.encode('utf-16-le')
        for name in preview.TARGETS:
            before, after = self.before[name], self.after[name]
            offset = 7776
            self.assertEqual(before[:offset], after[:offset])
            self.assertEqual(original_sentence, before[offset:offset+len(original_sentence)])
            self.assertEqual(changed_sentence, after[offset:offset+len(changed_sentence)])
            self.assertEqual(before[offset+len(original_sentence):],
                             after[offset+len(changed_sentence):])
            self.assertEqual(before[:2], after[:2])
            self.assertEqual(before.decode('utf-16').count('\r\n'), after.decode('utf-16').count('\r\n'))

    def test_inverse_returns_both_originals(self):
        self.assertEqual(self.before, preview.transform(self.after, inverse=True))

    def test_mixed_payload_refuses_either_direction(self):
        root, english = preview.TARGETS
        pair = {root: self.before[root], english: self.after[english]}
        for inverse in (False, True):
            with self.subTest(inverse=inverse), self.assertRaisesRegex(ValueError, 'mixed'):
                preview.transform(pair, inverse=inverse)

    def test_drift_refuses_either_direction(self):
        path = preview.TARGETS[0]
        for inverse, bodies in ((False, self.before), (True, self.after)):
            drifted = dict(bodies)
            drifted[path] += b'\x00\x00'
            with self.subTest(inverse=inverse), self.assertRaisesRegex(ValueError, 'drift'):
                preview.transform(drifted, inverse=inverse)

    def test_missing_and_extra_paths_are_refused(self):
        one = {preview.TARGETS[0]: self.before[preview.TARGETS[0]]}
        extra = self.before | {'data/world/maps/base/map_heights.tga': b''}
        for rows in (one, extra):
            with self.assertRaisesRegex(ValueError, 'Exact pair'):
                preview.transform(rows)

    def test_framing_rejects_missing_or_duplicate_key_and_non_utf16(self):
        record = f'{{{preview.KEY}}}In the summer of 1180, Henry II. {preview.OLD}\r\n'
        cases = (b'\xff\xfe'+(record*2).encode('utf-16-le'),
                 b'\xff\xfe'+record.replace(preview.KEY, 'UNRELATED').encode('utf-16-le'),
                 record.encode())
        for raw in cases:
            with self.assertRaises(ValueError):
                preview.sentence_span(raw, preview.OLD)

    def test_wrong_projection_body_refused_before_source_work(self):
        with self.assertRaisesRegex(ValueError, 'Wrong historical expected map'):
            preview.verify_projection(Path('/no-such-source'), b'{}')


if __name__ == '__main__':
    unittest.main()

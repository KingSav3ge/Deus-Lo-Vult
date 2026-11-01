"""Exercise the full evidence verifier under a Windows-style text default."""
import hashlib
from pathlib import Path
import unittest
from unittest.mock import patch

from verify_pool import ROOT, read, verify


class PoolVerifierEncodingTests(unittest.TestCase):
    def run_with_cp1252_default(self, mutate_excerpt=False):
        original_read_text = Path.read_text
        excerpt_path = ROOT / 'evidence_excerpts/FPR-04.txt'
        excerpt = next(c['excerpt'] for c in read(ROOT / 'new_claims.json')
                       if c['claim_id'] == 'FPR-C03')
        before = excerpt_path.read_bytes()
        implicit_reads = []

        def windows_read_text(path, encoding=None, errors=None):
            if encoding is None:
                implicit_reads.append(str(path))
                encoding = 'cp1252'
            text = original_read_text(path, encoding=encoding, errors=errors)
            if mutate_excerpt and path == excerpt_path:
                self.assertIn(excerpt, text)
                return text.replace(excerpt, 'deliberately altered source excerpt')
            return text

        self.assertIn('comprò l’autonomia', excerpt)
        self.assertIn(excerpt.encode('utf-8'), before)
        self.assertNotIn(excerpt, before.decode('cp1252'))
        with patch.object(Path, 'read_text', windows_read_text):
            report = verify(ROOT)
        self.assertEqual([], implicit_reads)
        self.assertEqual(hashlib.sha256(before).hexdigest(),
                         hashlib.sha256(excerpt_path.read_bytes()).hexdigest())
        return report

    def test_full_verifier_preserves_non_ascii_excerpt_with_cp1252_default(self):
        report = self.run_with_cp1252_default()
        self.assertEqual('PASS', report['status'])
        self.assertEqual((33, 33), (report['checks_passed'], report['checks_total']))
        self.assertTrue(report['checks']['source_excerpt_consistency'])

    def test_full_verifier_still_rejects_mutated_excerpt_with_cp1252_default(self):
        report = self.run_with_cp1252_default(mutate_excerpt=True)
        self.assertEqual('FAIL', report['status'])
        self.assertEqual((32, 33), (report['checks_passed'], report['checks_total']))
        self.assertEqual(['source_excerpt_consistency'],
                         [name for name, passed in report['checks'].items() if not passed])


if __name__ == '__main__':
    unittest.main(verbosity=2)

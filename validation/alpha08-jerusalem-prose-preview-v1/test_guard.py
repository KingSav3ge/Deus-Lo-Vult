import copy
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import guard as g


class GuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root=Path(os.environ.get('DLVA_ALPHA08_SOURCE_ROOT',g.HERE/'intake'))
        cls.raw={p:(cls.root/p).read_bytes() for p in g.PATHS}
        cls.contract=json.loads((g.HERE/'CONTRACT.json').read_bytes())

    def test_exact_forward_inverse_both_mirrors(self):
        after=g.transform(self.raw,g.BASE,g.TREE)
        self.assertEqual(after[g.PATHS[0]],after[g.PATHS[1]])
        self.assertEqual(g.transform(after,g.BASE,g.TREE,True),self.raw)

    def test_non_target_and_line_endings_preserved(self):
        b=self.raw[g.PATHS[0]];a=g.transform(self.raw,g.BASE,g.TREE)[g.PATHS[0]]
        x,y,_=g.record(b);xx,yy,_=g.record(a)
        self.assertEqual((b[:x],b[y:]),(a[:xx],a[yy:]))
        self.assertEqual(b[:2],a[:2])
        before=b.decode('utf-16-le');after=a.decode('utf-16-le')
        self.assertEqual(before.count('\r\n'),after.count('\r\n'))
        self.assertEqual(before.count('\n'),after.count('\n'))

    def test_literal_paragraph_separators_and_no_new_event_day(self):
        c=self.contract
        self.assertEqual(c['old_value'].count('\\n\\n'),2)
        self.assertEqual(c['new_value'].count('\\n\\n'),2)
        self.assertNotIn('\n',c['new_value'])
        self.assertIsNone(c['exact_wedding_day']);self.assertIsNone(c['exact_truce_day'])
        for stale in ('summer of 1180','has introduced','concluded in the late spring','turn respite into cohesion','20 April','early June'):
            self.assertNotIn(stale,c['new_value'])

    def test_read_only_preview(self):
        report=g.preview(self.root,g.BASE,g.TREE)
        self.assertFalse(report['source_files_written'])
        self.assertEqual({p:(self.root/p).read_bytes() for p in g.PATHS},self.raw)

    def test_missing_or_extra_mirror_refused(self):
        for raw in ({g.PATHS[0]:self.raw[g.PATHS[0]]},dict(self.raw,extra=b'x')):
            with self.assertRaises(ValueError):g.transform(raw,g.BASE,g.TREE)

    def test_mismatched_mirrors_refused(self):
        raw=dict(self.raw);raw[g.PATHS[0]]+=b'\x00\x00'
        with self.assertRaises(ValueError):g.transform(raw,g.BASE,g.TREE)

    def test_same_wrong_mirrors_refused(self):
        raw={p:b+b'\x00\x00' for p,b in self.raw.items()}
        with self.assertRaises(ValueError):g.transform(raw,g.BASE,g.TREE)

    def test_duplicate_or_missing_key_refused(self):
        b=self.raw[g.PATHS[0]]
        duplicate=b+('{'+g.KEY+'}duplicate\r\n').encode('utf-16-le')
        missing=b.replace(g.KEY.encode('utf-16-le'),b'X\x00'*len(g.KEY))
        for x in (duplicate,missing):
            with self.assertRaises(ValueError):g.record(x)

    def test_wrong_base_or_tree_refused(self):
        for base,tree in [('0'*40,g.TREE),(g.BASE,'0'*40)]:
            with self.assertRaises(ValueError):g.transform(self.raw,base,tree)

    def test_double_apply_and_wrong_inverse_refused(self):
        after=g.transform(self.raw,g.BASE,g.TREE)
        with self.assertRaises(ValueError):g.transform(after,g.BASE,g.TREE)
        with self.assertRaises(ValueError):g.transform(self.raw,g.BASE,g.TREE,True)

    def test_encoding_and_bom_refused(self):
        with self.assertRaises(ValueError):g.record(b'{'+g.KEY.encode()+b'}wrong encoding')

    def test_mutated_preview_body_or_admission_refused(self):
        for mode in ('body','admission','scope'):
            c=copy.deepcopy(self.contract)
            if mode=='body':c['new_value']+=' GUY EVENT ON APRIL20'
            elif mode=='admission':c['admission_allowed']=True
            else:c['paths'].append('polity-data.txt')
            with tempfile.TemporaryDirectory() as t:
                root=Path(t);(root/'CONTRACT.json').write_text(json.dumps(c))
                with patch.object(g,'HERE',root),self.assertRaises(ValueError):g.transform(self.raw,g.BASE,g.TREE)


if __name__=='__main__':unittest.main()

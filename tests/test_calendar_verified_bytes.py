"""Verified-source execution regressions; all mutated files are temporary."""
import hashlib
import os
from pathlib import Path
import py_compile
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import dlv_quarter_projection as adapter


def prepare(root):
    source=Path(os.environ.get('DLVA_QUARTERLY_SOURCE', Path(__file__).resolve().parents[1]))
    for relative in adapter.PINS:
        target=root/relative;target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source/relative,target)


class CalendarVerifiedBytesTests(unittest.TestCase):
    def test_change_after_hash_does_not_change_executed_module(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);prepare(root)
            real_sha256=hashlib.sha256;calls=[]
            class Digest:
                def __init__(self,raw):self.value=real_sha256(raw).hexdigest()
                def hexdigest(self):
                    calls.append(self.value)
                    if len(calls)==3:
                        (root/'tools/campaign_calendar.py').write_text('raise RuntimeError("UNVERIFIED_SOURCE_EXECUTED")\n')
                    return self.value
            with patch.object(adapter.hashlib,'sha256',Digest):
                clock=adapter.load_calendar(root)
            self.assertEqual(len(calls),3)
            self.assertEqual(clock['model'].turn_date('1066-01-31',1),'1066-04-30')
            self.assertIn('UNVERIFIED_SOURCE_EXECUTED',(root/'tools/campaign_calendar.py').read_text())

    def test_valid_timestamp_cache_cannot_override_verified_source(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);prepare(root)
            path=root/'tools/campaign_calendar.py';original=path.read_bytes()
            prefix=b'raise RuntimeError("UNVERIFIED_BYTECODE_EXECUTED")\n'
            alternate=prefix+b'#'+b'x'*(len(original)-len(prefix)-2)+b'\n'
            self.assertEqual(len(alternate),len(original))
            path.write_bytes(alternate);os.utime(path,(1700000000,1700000000))
            py_compile.compile(str(path),doraise=True)
            path.write_bytes(original);os.utime(path,(1700000000,1700000000))
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),adapter.PINS['tools/campaign_calendar.py'])
            clock=adapter.load_calendar(root)
            self.assertEqual(clock['model'].phase_snapshot('1066-01-07',0)['legacy_phase'],'winter')

    def test_executed_module_retains_source_filename_and_owner_behavior(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);prepare(root)
            clock=adapter.load_calendar(root)
            self.assertEqual(clock['model'].__file__,str(root/'tools/campaign_calendar.py'))
            self.assertEqual(clock['model'].turn_date('1100-02-29',16),'1104-02-29')


if __name__=='__main__':unittest.main()

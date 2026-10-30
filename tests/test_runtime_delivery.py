import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOLS=Path(__file__).resolve().parents[1]/'tools'
sys.path.insert(0,str(TOOLS))
from prepare_runtime_overlay import safe_relative,validate_overlay

class RuntimeDeliverySafety(unittest.TestCase):
    def test_rejects_paths_which_escape_or_use_windows_absolute_syntax(self):
        for value in ['../outside','data/../../outside','/absolute','C:/outside','C:\\outside','\\\\server\\share']:
            with self.subTest(value=value),self.assertRaises(ValueError):safe_relative(value)

    def test_overlay_hash_mismatch_is_detected(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);d=root/'runtime-overlay/files/data';d.mkdir(parents=True)
            (d/'example.txt').write_text('changed')
            (root/'runtime-overlay/OVERLAY.json').write_text(json.dumps({'files':{'data/example.txt':{'bytes':8,'sha256':hashlib.sha256(b'expected').hexdigest()}}}))
            with self.assertRaises(ValueError):validate_overlay(root)

    def test_missing_donor_preflight_leaves_destination_absent(self):
        with tempfile.TemporaryDirectory() as folder:
            base=Path(folder);root=base/'source';o=root/'runtime-overlay';o.mkdir(parents=True)
            (o/'OVERLAY.json').write_text(json.dumps({'files':{}}))
            (o/'ASSET-DEPENDENCIES.json').write_text(json.dumps({'files':{'data/missing.cas':{'donor':'DLV','source_relative':'missing.cas','bytes':1,'sha256':'0'*64}}}))
            stage=base/'stage'
            result=subprocess.run([sys.executable,'-B',str(TOOLS/'prepare_runtime_overlay.py'),'--root',str(root),'--dlv-data',str(base/'dlv'),'--ku-data',str(base/'ku'),'--stage',str(stage)],capture_output=True,text=True)
            self.assertNotEqual(result.returncode,0)
            self.assertIn('Donor input mismatch',result.stderr)
            self.assertFalse(stage.exists())

    def test_existing_stage_is_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            base=Path(folder);root=base/'source';o=root/'runtime-overlay';o.mkdir(parents=True)
            (o/'OVERLAY.json').write_text(json.dumps({'files':{}}));(o/'ASSET-DEPENDENCIES.json').write_text(json.dumps({'files':{}}))
            stage=base/'stage';stage.mkdir();sentinel=stage/'keep.txt';sentinel.write_text('preserve')
            result=subprocess.run([sys.executable,'-B',str(TOOLS/'prepare_runtime_overlay.py'),'--root',str(root),'--dlv-data',str(base/'dlv'),'--ku-data',str(base/'ku'),'--stage',str(stage)],capture_output=True,text=True)
            self.assertNotEqual(result.returncode,0)
            self.assertIn('already exists',result.stderr)
            self.assertEqual(sentinel.read_text(),'preserve')

if __name__=='__main__':unittest.main()

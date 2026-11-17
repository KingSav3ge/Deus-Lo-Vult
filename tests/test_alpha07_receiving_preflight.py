"""Run the original Alpha07 synthetic preflight tests in the current source suite."""
from pathlib import Path
import importlib.util
import os
ROOT=Path(os.environ.get('DLVA_CURRENT_ROOT',Path(__file__).resolve().parents[1]))
path=ROOT/'integration/alpha07-receiving-preflight-v1/test_receiving_preflight.py'
spec=importlib.util.spec_from_file_location('alpha07_receiving_tests',path)
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
Receiver=module.Receiver

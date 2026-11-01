"""Exercise four invalid source-receipt inventories using disposable packet copies."""
from pathlib import Path
import copy
import hashlib
import importlib.util
import json
import shutil
import sys
import tempfile

PIN = '4fe59667004194c03f04617363f3df5001ed26f0'
packet = Path(sys.argv[1]).resolve()
spec = importlib.util.spec_from_file_location('inventory_verifier', packet / 'verify_pool.py')
verifier = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verifier)
original_path = packet / 'source_inputs/source-receipt.json'
original_bytes = original_path.read_bytes()
original = json.loads(original_bytes)
results = []

for case in ['drop_repository_manifest', 'empty_files', 'duplicate_first_row', 'add_uploaded_workbook']:
    with tempfile.TemporaryDirectory(prefix='dlva-receipt-inventory-') as directory:
        root = Path(directory) / 'packet'
        shutil.copytree(packet, root)
        receipt = copy.deepcopy(original)
        if case == 'drop_repository_manifest':
            receipt['files'] = [r for r in receipt['files'] if r['path'] != 'repository-manifest.json']
        elif case == 'empty_files':
            receipt['files'] = []
        elif case == 'duplicate_first_row':
            receipt['files'].append(copy.deepcopy(receipt['files'][0]))
        else:
            path = 'DLVA_Nine_Campaign_Faction_Rosters_v1.xlsx'
            raw = (root / 'source_inputs' / path).read_bytes()
            receipt['files'].append({
                'path': path,
                'bytes': len(raw),
                'sha256': hashlib.sha256(raw).hexdigest(),
                'git_blob_sha': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest(),
            })
        (root / 'source_inputs/source-receipt.json').write_text(
            json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
        report = verifier.verify(root)
        results.append({
            'case': case,
            'expected': 'REJECT invalid independently downloaded Git-input inventory',
            'actual_status': report['status'],
            'checks_passed': report['checks_passed'],
            'checks_total': report['checks_total'],
            'receipt_paths': [r['path'] for r in receipt['files']],
            'failed_checks': [name for name, passed in report['checks'].items() if not passed],
        })

assert original_path.read_bytes() == original_bytes
print(json.dumps({
    'tested_pin': PIN,
    'verifier_sha256': hashlib.sha256((packet / 'verify_pool.py').read_bytes()).hexdigest(),
    'original_receipt_sha256': hashlib.sha256(original_bytes).hexdigest(),
    'required_downloaded_git_paths': [
        'repository-manifest.json',
        'config/campaign-bookmarks.json',
        'historical-registry/faction-registry.json',
        'historical-registry/tables/sources.csv',
    ],
    'results': results,
    'original_packet_receipt_unchanged': True,
}, indent=2))

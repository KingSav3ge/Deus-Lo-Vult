"""Verify the exact frozen input/evidence set; no source or output writes."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def verify():
    expected = json.loads((HERE / 'CAPTURE-INVENTORY.json').read_text(encoding='utf-8'))['files']
    actual = {p.relative_to(HERE).as_posix(): p for base in ['inputs', 'evidence']
              for p in (HERE / base).rglob('*') if p.is_file()}
    if set(expected) != set(actual):
        raise ValueError('Frozen input/evidence inventory differs')
    for name, p in actual.items():
        with p.open('rb') as f:
            identity = {'bytes': p.stat().st_size,
                        'sha256': hashlib.file_digest(f, 'sha256').hexdigest()}
        if identity != expected[name]:
            raise ValueError('Frozen capture differs: ' + name)
    return {'status': 'PASS', 'files_checked': len(actual), 'network_requests': 0,
            'native_writes': False}


if __name__ == '__main__':
    print(json.dumps(verify(), indent=2))

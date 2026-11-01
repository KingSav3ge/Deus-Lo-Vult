"""Read-only exact frozen evidence inventory; no source/native activation."""
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent


def verify():
    expected=json.loads((HERE/'EVIDENCE.json').read_text(encoding='utf-8'))['files']
    actual={p.relative_to(HERE).as_posix():p for folder in ['inputs','delivery','evidence']
            for p in (HERE/folder).rglob('*') if p.is_file()}
    if set(expected)!=set(actual):raise ValueError('Exact frozen evidence inventory differs')
    for name,p in actual.items():
        with p.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
        if expected[name]!={'bytes':p.stat().st_size,'sha256':sha}:raise ValueError('Frozen evidence differs: '+name)
    return {'status':'PASS','frozen_files':len(actual),'native_activation':False}


if __name__=='__main__':print(json.dumps(verify(),indent=2))

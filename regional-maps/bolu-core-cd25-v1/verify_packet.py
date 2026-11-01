"""Check every published packet byte after exact Git/LFS hydration."""
import argparse
import hashlib
import json
from pathlib import Path,PurePosixPath


def verify(packet):
    manifest=json.loads((packet/'PACKET-MANIFEST.json').read_text(encoding='utf-8'))
    if manifest['baseline_commit']!='cd25dcbf4a99e652f0adf759a3afed986041047a':
        raise ValueError('Wrong source baseline')
    observed={p.relative_to(packet).as_posix() for p in packet.rglob('*') if p.is_file()
              and '__pycache__' not in p.parts and p.name!='PACKET-MANIFEST.json'}
    if observed!=set(manifest['files']):raise ValueError('Packet file inventory mismatch')
    for name,expected in manifest['files'].items():
        relative=PurePosixPath(name)
        if '\\' in name or relative.is_absolute() or '..' in relative.parts:
            raise ValueError('Illegal manifest path')
        path=packet/name
        with path.open('rb') as f:
            actual={'bytes':path.stat().st_size,'sha256':hashlib.file_digest(f,'sha256').hexdigest()}
        if actual!=expected:raise ValueError('Packet identity mismatch: '+name)
    return {'status':'PASS','files':len(observed),'scope':'Published bytes only; no native/editor or geographic qualification inferred'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--packet',required=True,type=Path)
    a=p.parse_args();print(json.dumps(verify(a.packet.resolve()),indent=2))

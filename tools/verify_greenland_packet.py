"""Check the pinned Greenland packet inventory without plotting or execution."""
import argparse
import hashlib
import json
from pathlib import Path,PurePosixPath


FOLDER=Path('validation/greenland-surface-v1')
TOOLS={'tools/'+s+'.py' for s in ['greenland_surface','build_greenland_surface','verify_greenland_surface','rollback_greenland_surface','render_greenland_surface','verify_greenland_packet','verify_greenland_platform_profile']}
NATIVE={'data/world/maps/base/'+n for n in ['map_heights.tga','map_heights.hgt','map_roughness.tga']}


def verify(root):
    manifest=root/FOLDER/'PACKET-INVENTORY.json'
    d=json.loads(manifest.read_text(encoding='utf-8'));entries=d['files']
    actual={p.relative_to(root).as_posix() for p in (root/FOLDER).rglob('*') if p.is_file() and p!=manifest}|TOOLS|NATIVE
    if set(entries)!=actual:raise ValueError('Strict whole-packet inventory differs')
    for name,v in entries.items():
        relative=PurePosixPath(name)
        if relative.is_absolute() or '..' in relative.parts or '\\' in name:raise ValueError('Unsafe or non-POSIX inventory key')
        p=root/name
        with p.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
        if {'bytes':p.stat().st_size,'sha256':sha}!=v:raise ValueError('Pinned packet bytes differ: '+name)
    return {'status':'PASS_FROZEN_PACKET_INVENTORY','files':len(entries),'native_editor_or_game_tested':False}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path)
    print(json.dumps(verify(p.parse_args().root.resolve()),indent=2))


import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import uuid

MOD_DATA = Path(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data')
SCENE = 'world/maps/campaign/imperial_campaign/descr_strat.txt'
PILOTS = {'upemba_communities', 'mowachaht_yuquot'}
WAVE2 = {'igbo_ukwu_communities', 'ntusi_communities', 'haida_communities', 'musqueam_communities',
         'aztalan_communities', 'guayabo_communities', 'upper_xingu_communities'}

def sha(path):
    try:
        with path.open('rb') as stream:
            return hashlib.file_digest(stream, 'sha256').hexdigest()
    except FileNotFoundError:
        return None

def game_closed():
    processes = subprocess.check_output(
        ['powershell.exe', '-NoProfile', '-NonInteractive', '-Command',
         'Get-Process | Select-Object -ExpandProperty ProcessName'],
        text=True, encoding='utf-8', errors='replace'
    )
    active = {'m2ex','medieval2','kingdoms','m2tweop'}
    if active.intersection(name.strip().casefold() for name in processes.splitlines()):
        raise RuntimeError('Medieval II or M2EX is running.')

def save_hashes():
    game = MOD_DATA.parents[2]
    paths = (MOD_DATA.parent/'saves', game/'saves')
    saves = (p for root in paths for p in root.rglob('*') if p.is_file())
    return {str(p):sha(p) for p in saves}

def checked_path(root, rel):
    entry = Path(rel)
    assert not entry.is_absolute() and not any(p in ('.', '..') for p in entry.parts), rel
    result = root/entry
    assert result.resolve() == root.resolve()/entry and result.resolve().is_relative_to(root.resolve()), rel
    return result

def receipt_write(path, body):
    path.write_text(json.dumps(body, indent=2)+'\n', encoding='utf-8')

def preflight(stage, plan):
    assert Path(plan['data_root']) == MOD_DATA
    assert plan['status'] == 'staged'
    assert set(plan['factions']) in (PILOTS, {'upemba_communities'}, {'mowachaht_yuquot'}, WAVE2)
    for rel, hashes in plan['files'].items():
        assert sha(checked_path(MOD_DATA,rel)) == hashes['before'], (rel,'live changed')
        staged = checked_path(stage/'data',rel)
        assert staged.stat().st_size == hashes['bytes'] and sha(staged) == hashes['after'], (rel,'stage changed')
    for rel, digest in plan['protected'].items():
        assert sha(checked_path(MOD_DATA,rel)) == digest, (rel,'dependency changed')
    game_closed()

def atom_copy(source, dest, must_be_missing=False):
    dest.parent.mkdir(parents=True, exist_ok=True)
    temp = dest.with_name(f'{dest.name}.community-pilot-{uuid.uuid4().hex}.tmp')
    try:
        with source.open('rb') as original, temp.open('xb') as replacement:
            shutil.copyfileobj(original,replacement)
            replacement.flush()
            os.fsync(replacement.fileno())
        if must_be_missing:
            os.rename(temp,dest)
        else:
            os.replace(temp,dest)
    finally:
        if temp.is_file():
            temp.unlink()

def inverse(backup, plan, written):
    for rel in reversed(written):
        dest = checked_path(MOD_DATA,rel)
        expected = plan['files'][rel]
        if sha(dest) != expected['after']:
            raise RuntimeError(f'Changed since this install, keeping {rel}')
        if expected['before'] is None:
            dest.unlink()
        else:
            original = checked_path(backup/'data',rel)
            assert sha(original) == expected['before'], rel
            atom_copy(original,dest)
        assert sha(dest) == expected['before'],rel

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('stage',type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--install',action='store_true')
    mode.add_argument('--restore',type=Path)
    args = parser.parse_args()
    stage = args.stage.resolve()
    plan = json.loads((stage/'MANIFEST.json').read_text(encoding='utf-8'))
    if args.restore:
        backup=args.restore.resolve()
        assert backup.parent==stage.parent and backup.name.startswith('rollback-community-')
        record=json.loads((backup/'RECEIPT.json').read_text(encoding='utf-8'))
        assert record['status']=='installed' and record['manifest_sha256']==sha(stage/'MANIFEST.json')
        game_closed()
        assert all(sha(checked_path(MOD_DATA,r))==v['after'] for r,v in plan['files'].items())
        inverse(backup, plan, record['written'])
        record['status']='restored'
        receipt_write(backup/'RECEIPT.json', record)
        print('Restored the pre-install files.')
        return
    preflight(stage,plan)
    if not args.install:
        print(f'Preflight passed for {len(plan["files"])} files. M2EX is closed.')
        return
    saves=save_hashes()
    backup=stage.parent/f'rollback-community-{time.strftime("%Y%m%dT%H%M%SZ",time.gmtime())}-{uuid.uuid4().hex[:6]}'
    backup.mkdir()
    for rel,entry in plan['files'].items():
        if entry['before'] is None:
            continue
        dest=checked_path(backup/'data',rel)
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(checked_path(MOD_DATA,rel),dest)
        assert sha(dest)==entry['before'],rel
    order = sorted(plan['files'],key=lambda f:(f==SCENE,plan['files'][f]['before'] is not None,f))
    written=[]
    info=dict(status='prepared',backup=str(backup),stage=str(stage),factions=plan['factions'],
              seat_owners=plan['seat_owners'],manifest_sha256=sha(stage/'MANIFEST.json'),save_hashes_before=saves,
              written=written,installed_file_digests=plan['files'])
    receipt_write(backup/'RECEIPT.json',info)
    try:
        preflight(stage,plan)
        for rel in order:
            d=checked_path(MOD_DATA,rel)
            row=plan['files'][rel]
            if row['before'] is not None:
                game_closed()
            assert sha(d)==row['before'],rel
            atom_copy(checked_path(stage/'data',rel),d,must_be_missing=row['before'] is None)
            written.append(rel)
        game_closed()
        assert all(sha(checked_path(MOD_DATA,r))==v['after'] for r,v in plan['files'].items())
        assert saves==save_hashes()
    except BaseException:
        info['status']='restored_after_failure'
        try:
            inverse(backup,plan,written)
        except BaseException:
            info['status']='restore_needs_inspection'
            raise
        finally:
            receipt_write(backup/'RECEIPT.json',info)
        raise
    info.update(status='installed',original_saves_verified=len(saves),native_check='pending')
    receipt_write(backup/'RECEIPT.json',info)
    receipt_name='COMMUNITY-WAVE2-INSTALL-RECEIPT.json' if set(plan['factions']) == WAVE2 else 'COMMUNITY-INSTALL-RECEIPT.json'
    receipt_write(stage.parent/receipt_name,info)
    print(json.dumps({'status':'installed','files':len(written),'backup':str(backup),
                      'seat_owners':plan['seat_owners'],'preserved_saves':len(saves),'scene':sha(MOD_DATA/SCENE)},indent=2))
if __name__=='__main__':
    main()


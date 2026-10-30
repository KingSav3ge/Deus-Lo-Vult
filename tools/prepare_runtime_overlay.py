"""Stage the recorded provisional runtime using hash-verified user-supplied assets.

No game is launched, no existing mod is replaced, and no download is performed.
"""
import argparse
import hashlib
import json
import shutil
from pathlib import Path,PurePosixPath

ROOT=Path(__file__).resolve().parents[1]
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def safe_relative(value):
    p=PurePosixPath(value)
    if p.is_absolute() or not p.parts or any(x in {'','.','..'} or ':' in x or '\\' in x for x in p.parts):
        raise ValueError('Unsafe relative path: '+value)
    return Path(*p.parts)
def read(path):return json.loads(path.read_text(encoding='utf-8'))
def validate_overlay(root):
    manifest=read(root/'runtime-overlay/OVERLAY.json');bad=[]
    for rel,v in manifest['files'].items():
        p=root/'runtime-overlay/files'/safe_relative(rel)
        if not p.is_file() or p.stat().st_size!=v['bytes'] or digest(p)!=v['sha256']:bad.append(rel)
    if bad:raise ValueError('Runtime overlay hash mismatch: '+', '.join(bad))
    return manifest
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=ROOT)
    p.add_argument('--dlv-data',type=Path);p.add_argument('--ku-data',type=Path);p.add_argument('--stage',type=Path)
    p.add_argument('--check-overlay',action='store_true');p.add_argument('--verify-donors-only',action='store_true')
    a=p.parse_args();root=a.root.resolve();manifest=validate_overlay(root)
    if a.check_overlay:
        print(json.dumps({'status':'PASS','overlay_files':len(manifest['files']),'campaign_start_stable':False}));return
    if not a.dlv_data or not a.ku_data:p.error('--dlv-data and --ku-data are required for verified donor inputs')
    donors={'DLV':a.dlv_data.resolve(),'KU':a.ku_data.resolve()}
    assets=read(root/'runtime-overlay/ASSET-DEPENDENCIES.json')['files'];inputs=[]
    for rel,v in assets.items():
        src=donors[v['donor']]/safe_relative(v['source_relative']);dest=safe_relative(rel)
        if not src.is_file() or src.stat().st_size!=v['bytes'] or digest(src)!=v['sha256']:
            raise ValueError('Donor input mismatch: '+v['donor']+'/'+v['source_relative'])
        inputs.append((src,dest))
    if a.verify_donors_only:
        print(json.dumps({'status':'PASS','donor_inputs':len(inputs),'overlay_files':len(manifest['files'])}));return
    if not a.stage:p.error('--stage is required; use a new directory outside the repository and donor folders')
    stage=a.stage.resolve()
    if stage.exists():raise ValueError('Staging directory already exists; no overwrite is performed')
    for protected in [root,*donors.values()]:
        if stage==protected or stage.is_relative_to(protected) or protected.is_relative_to(stage):
            raise ValueError('Staging directory overlaps a source or donor tree')
    # All source/input hashes are checked before the first write.
    build=read(root/'CURRENT-BUILD.json')
    for rel,v in build['native_data'].items():
        src=root/'data'/safe_relative(rel)
        if src.stat().st_size!=v['bytes'] or digest(src)!=v['sha256']:raise ValueError('Canonical native mismatch: '+rel)
    stage.mkdir(parents=True)
    for src in (root/'data').rglob('*'):
        if src.is_file():
            q=stage/'data'/src.relative_to(root/'data');q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,q)
    for src,rel in inputs:
        q=stage/rel;q.parent.mkdir(parents=True,exist_ok=True)
        if q.exists() and digest(q)!=digest(src):raise ValueError('Canonical/donor conflict: '+rel.as_posix())
        shutil.copy2(src,q)
    for rel in manifest['files']:
        src=root/'runtime-overlay/files'/safe_relative(rel);q=stage/safe_relative(rel)
        q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,q)
    expected={'data/'+rel:v for rel,v in build['native_data'].items()}
    expected.update(assets);expected.update(manifest['files'])
    for rel,v in expected.items():
        q=stage/safe_relative(rel)
        if q.stat().st_size!=v['bytes'] or digest(q)!=v['sha256']:
            raise ValueError('Staged output hash mismatch: '+rel)
    shutil.copy2(root/'CURRENT-REGION-CROSSWALK.json',stage/'RUNTIME-REGION-CROSSWALK.json')
    shutil.copy2(root/'map_regions.native.png',stage/'map_regions.native.png')
    (stage/'RUNTIME-STATUS.json').write_text(json.dumps({'status':manifest['status'],'source_manifest':manifest,'campaign_start_stable':False,'deployment_and_executable_launch_performed':False},indent=2)+'\n')
    print(json.dumps({'status':'STAGED_NOT_PLAYABLE_VERIFIED','stage':str(stage),'donor_inputs':len(inputs),'overlay_files':len(manifest['files']),'known_failure':manifest['known_failure']},indent=2))
if __name__=='__main__':main()

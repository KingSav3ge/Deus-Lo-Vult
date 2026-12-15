"""Build and replay a three-file source patch only in new temporary directories."""
from pathlib import Path
import hashlib
import json
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parent
GIT=Path(r'C:\Program Files\Git\cmd\git.exe')

def verify():
    component=json.loads((ROOT/'proposal/COMPONENT.json').read_bytes())
    targets=[t['path'] for t in component['targets']]
    patch=ROOT/'COMMANDER-NAME-SUPPORT.patch'
    baseline={p:(ROOT/'inputs'/('descr_names.txt' if p=='data/descr_names.txt' else 'names.txt')).read_bytes() for p in targets}
    commands=[]
    def run(argv):
        argv=[str(x) for x in argv];p=subprocess.run(argv,capture_output=True)
        commands.append(dict(argv=argv,returncode=p.returncode,stdout=p.stdout.decode('utf-8','replace'),stderr=p.stderr.decode('utf-8','replace')))
        if p.returncode:raise RuntimeError(json.dumps(commands[-1]))
        return p.stdout
    if not patch.exists():
        with tempfile.TemporaryDirectory(prefix='dlva-name-support-diff-') as td:
            root=Path(td)
            run([GIT,'-c','core.autocrlf=false','-C',root,'init','--quiet'])
            for path,raw in baseline.items():
                p=root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
            run([GIT,'-c','core.autocrlf=false','-C',root,'add','--',*targets])
            for path in targets:(root/path).write_bytes((ROOT/'proposal/native'/path).read_bytes())
            raw=run([GIT,'-c','core.autocrlf=false','-C',root,'diff','--binary','--no-ext-diff','--',*targets])
            patch.write_bytes(raw)
    with tempfile.TemporaryDirectory(prefix='dlva-name-support-replay-') as td:
        root=Path(td)
        run([GIT,'-c','core.autocrlf=false','-C',root,'init','--quiet'])
        for path,raw in baseline.items():
            p=root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
        run([GIT,'-c','core.autocrlf=false','-C',root,'apply','--check',patch])
        run([GIT,'-c','core.autocrlf=false','-C',root,'apply',patch])
        for path in targets:
            if (root/path).read_bytes()!=(ROOT/'proposal/native'/path).read_bytes():raise ValueError('Wrong name-provider postimage')
        run([GIT,'-c','core.autocrlf=false','-C',root,'apply','--reverse','--check',patch])
        run([GIT,'-c','core.autocrlf=false','-C',root,'apply','--reverse',patch])
        for path in targets:
            if (root/path).read_bytes()!=baseline[path]:raise ValueError('Name-provider reversal differs')
    return dict(status='PASS_SOURCE_ONLY',targets=targets,postimages_exact=3,source_reversal_exact=True,
                patch_bytes=patch.stat().st_size,patch_sha256=hashlib.sha256(patch.read_bytes()).hexdigest(),commands=commands,native_execution=False)

if __name__=='__main__':print(json.dumps(verify(),indent=2))

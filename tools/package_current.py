"""Package the exact consolidated source under its dlv_ascendance mod root."""
import argparse
import json
import zipfile
from pathlib import Path
from verify_current import ROOT, REPORT, inventory, payload_files, sha, verify


def refresh_inventory(root):
    build = json.loads((root/'CURRENT-BUILD.json').read_text())
    (root/'PACKAGE-CONTENTS.json').write_text(json.dumps({
        'checkpoint':build['checkpoint'], 'status':build['status'], 'counts':build['counts'],
        'frame':build['frame'], 'files':inventory(root),
        'inventory_excludes':['PACKAGE-CONTENTS.json', REPORT, '.git', 'downloads', 'regional-maps', '__pycache__', '.venv'],
        'policy':'The current validation report is excluded to avoid circular hashes; the external ZIP receipt hashes every packaged member.'
    },indent=2)+'\n')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=ROOT)
    p.add_argument('--inventory-only',action='store_true')
    a = p.parse_args();root=a.root.resolve()
    refresh_inventory(root)
    if a.inventory_only:
        return
    result = verify(root)
    if result['status'] != 'PASS':
        raise SystemExit(json.dumps(result,indent=2))
    (root/REPORT).write_text(json.dumps(result,indent=2)+'\n')
    build = json.loads((root/'CURRENT-BUILD.json').read_text())
    output = root/build['current_download'];output.parent.mkdir(exist_ok=True)
    files = list(payload_files(root));prefix=build['download_root']+'/'
    with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for f in files:
            z.write(f,prefix+f.relative_to(root).as_posix())
    expected = {f.relative_to(root).as_posix():{'bytes':f.stat().st_size,'sha256':sha(f)} for f in files}
    with zipfile.ZipFile(output) as z:
        import hashlib
        assert z.testzip() is None
        received = {n.removeprefix(prefix):{'bytes':z.getinfo(n).file_size,'sha256':hashlib.sha256(z.read(n)).hexdigest()} for n in z.namelist()}
        assert received == expected
    receipt = {'status':'PASS','archive':output.name,'root':build['download_root'],'bytes':output.stat().st_size,
               'sha256':sha(output),'file_count':len(files),'native_files':len(build['native_data']),
               'all_member_hashes_and_CRC_verified':True,'files':expected}
    output.with_suffix('.zip.receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    output.with_suffix('.zip.sha256').write_text(f"{receipt['sha256']}  {output.name}\n")
    print(json.dumps({k:v for k,v in receipt.items() if k!='files'},indent=2))


if __name__ == '__main__':
    main()

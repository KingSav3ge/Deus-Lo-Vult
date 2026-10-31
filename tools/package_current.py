"""Package the exact consolidated source under its dlv_ascendance mod root."""
import argparse
import json
import shutil
import zipfile
from pathlib import Path
from verify_current import ROOT, REPORT, inventory, payload_files, sha, verify


def write_text(path,text):
    # Preserve existing repository newline conventions across Windows/Linux.
    ending='\r\n' if path.exists() and b'\r\n' in path.read_bytes() else '\n'
    path.write_text(text,encoding='utf-8',newline=ending)


def refresh_inventory(root):
    build = json.loads((root/'CURRENT-BUILD.json').read_text())
    write_text(root/'PACKAGE-CONTENTS.json',json.dumps({
        'checkpoint':build['checkpoint'], 'status':build['status'], 'counts':build['counts'],
        'frame':build['frame'], 'files':inventory(root),
        'inventory_excludes':['PACKAGE-CONTENTS.json', REPORT, '.git', 'downloads', '__pycache__', '.venv'],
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
    write_text(root/REPORT,json.dumps(result,indent=2)+'\n')
    build = json.loads((root/'CURRENT-BUILD.json').read_text())
    output = root/build['current_download'];output.parent.mkdir(exist_ok=True)
    files = list(payload_files(root));prefix=build['download_root']+'/'
    with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for f in files:
            # A source distribution must reproduce independently of checkout
            # mtimes and platform-specific permission bits. Stream large assets.
            info = zipfile.ZipInfo(prefix+f.relative_to(root).as_posix(), (1980,1,1,0,0,0))
            info.create_system = 3
            info.external_attr = (0o100644 << 16)
            info.compress_type = zipfile.ZIP_DEFLATED
            info._compresslevel = 6
            with f.open('rb') as src, z.open(info,'w',force_zip64=True) as dst:
                shutil.copyfileobj(src,dst,1024*1024)
    expected = {f.relative_to(root).as_posix():{'bytes':f.stat().st_size,'sha256':sha(f)} for f in files}
    with zipfile.ZipFile(output) as z:
        import hashlib
        assert z.testzip() is None
        received = {n.removeprefix(prefix):{'bytes':z.getinfo(n).file_size,'sha256':hashlib.sha256(z.read(n)).hexdigest()} for n in z.namelist()}
        assert received == expected
    receipt = {'status':'PASS','archive':output.name,'root':build['download_root'],'bytes':output.stat().st_size,
               'sha256':sha(output),'file_count':len(files),'native_files':len(build['native_data']),
               'all_member_hashes_and_CRC_verified':True,'files':expected}
    receipt['reproducible_zip_metadata'] = {'timestamp':'1980-01-01T00:00:00','mode':'100644','compression':'DEFLATE/6','order':'sorted relative paths'}
    write_text(output.with_suffix('.zip.receipt.json'),json.dumps(receipt,indent=2)+'\n')
    write_text(output.with_suffix('.zip.sha256'),f"{receipt['sha256']}  {output.name}\n")
    print(json.dumps({k:v for k,v in receipt.items() if k!='files'},indent=2))


if __name__ == '__main__':
    main()

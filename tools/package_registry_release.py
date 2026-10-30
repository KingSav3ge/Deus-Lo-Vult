"""Package a validated registry-only release, preserving already frozen archives."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile
from validate_registry_release import validate_release


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def package(release, archive):
    if archive.exists():
        raise ValueError('Refusing to overwrite a versioned registry release archive')
    validation=validate_release(release)
    (release/'VALIDATION.json').write_text(json.dumps(validation,indent=2)+'\n')
    members=[p for p in sorted(release.rglob('*')) if p.is_file() and p.name!='CHECKSUMS.sha256']
    if any(p.is_symlink() for p in members):
        raise ValueError('Symlinks are not release members')
    (release/'CHECKSUMS.sha256').write_text(''.join(f'{sha(p)}  {p.relative_to(release).as_posix()}\n' for p in members))
    members.append(release/'CHECKSUMS.sha256')
    archive.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for p in sorted(members):
            z.write(p,p.relative_to(release).as_posix())
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        assert len(z.namelist())==len(set(z.namelist()))
        for p in members:
            assert hashlib.sha256(z.read(p.relative_to(release).as_posix())).hexdigest()==sha(p)
    manifest=json.loads((release/'manifest.json').read_text())
    receipt=dict(status='PASS',archive=archive.name,registry_version=manifest['release'],
                 bytes=archive.stat().st_size,sha256=sha(archive),file_count=len(members),
                 all_member_hashes_and_CRC_verified=True,source_commit=manifest['source_commit'],
                 historical_verification='partial_claim_review_only',runtime_tests='not_run')
    archive.with_suffix('.zip.receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    archive.with_suffix('.zip.sha256').write_text(f"{receipt['sha256']}  {archive.name}\n")
    return receipt


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--release',type=Path,required=True)
    parser.add_argument('--archive',type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(package(args.release,args.archive),indent=2))

"""Package a verified standalone systems candidate with actual native data."""
import argparse
import hashlib
import json
import zipfile
from pathlib import Path
from verify_systems_candidate import run


def sha(data):
    return hashlib.sha256(data).hexdigest()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('archive', type=Path)
    args = parser.parse_args()
    result = run(args.candidate)
    if result['status'] != 'PASS':
        raise SystemExit('Candidate failed verification')
    paths = [p for p in sorted(args.candidate.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and not p.name.endswith('.pyc')]
    files = {p.relative_to(args.candidate).as_posix(): {'bytes': p.stat().st_size, 'sha256': sha(p.read_bytes())} for p in paths}
    args.archive.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.archive.with_suffix('.tmp')
    try:
        with zipfile.ZipFile(temporary, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for p in paths:
                if p.is_symlink():
                    raise ValueError('Candidate contains a symbolic link')
                raw = p.read_bytes()
                if raw.startswith(b'version https://git-lfs.github.com/spec/v1'):
                    raise ValueError('Candidate contains a Git LFS placeholder')
                archive.write(p, args.candidate.name + '/' + p.relative_to(args.candidate).as_posix())
        with zipfile.ZipFile(temporary) as archive:
            if archive.testzip() is not None:
                raise ValueError('ZIP CRC failure')
            for name, row in files.items():
                if sha(archive.read(args.candidate.name + '/' + name)) != row['sha256']:
                    raise ValueError('Packaged bytes changed')
        temporary.replace(args.archive)
    finally:
        temporary.unlink(missing_ok=True)
    value = sha(args.archive.read_bytes())
    receipt = {'status': 'PASS', 'sha256': value, 'bytes': args.archive.stat().st_size,
               'payload_files': len(files), 'native_candidate_checks': len(result['checks']),
               'all_archive_bytes_and_CRC_verified': True, 'contains_actual_TGAs': True,
               'runtime_tested': False, 'files': files}
    args.archive.with_suffix('.zip.sha256').write_text(value + '  ' + args.archive.name + '\n')
    args.archive.with_suffix('.zip.receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps({k: v for k, v in receipt.items() if k != 'files'}, indent=2))

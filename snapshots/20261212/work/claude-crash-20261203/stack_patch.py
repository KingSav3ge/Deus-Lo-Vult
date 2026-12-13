"""Raise M2EX.exe's main-thread stack reserve (PE header) so the map.rwm river walk
does not overflow on DLVA's 3400x1540 map.

    python stack_patch.py apply      (game closed; backs up M2EX.exe first)
    python stack_patch.py rollback   (restores the backup)
    python stack_patch.py status

Only the 8-byte SizeOfStackReserve field changes (0x100000 -> 0x1000000, 1 MB -> 16 MB).
No code bytes change. Rollback copies the backup back after checking its hash.
"""
import hashlib, os, shutil, struct, subprocess, sys

GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
EXE = os.path.join(GAME, 'M2EX.exe')
HERE = os.path.dirname(os.path.abspath(__file__))
BK = os.path.join(HERE, 'backup', 'M2EX.exe')
OLD, NEW = 0x100000, 0x1000000


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def field_offset(d):
    pe = struct.unpack_from('<I', d, 0x3c)[0]
    assert d[pe:pe + 4] == b'PE\0\0'
    assert struct.unpack_from('<H', d, pe + 24)[0] == 0x20b, 'not PE32+'
    return pe + 24 + 72


def running():
    out = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq M2EX.exe'], capture_output=True, text=True).stdout
    return 'M2EX.exe' in out


def status():
    d = open(EXE, 'rb').read()
    v = struct.unpack_from('<Q', d, field_offset(d))[0]
    print('M2EX.exe sha256 %s stack reserve %#x' % (sha(EXE)[:8], v))
    return d, v


cmd = sys.argv[1] if len(sys.argv) > 1 else 'status'
if cmd == 'status':
    status()
elif cmd == 'apply':
    if running():
        sys.exit('M2EX is running. Close the game first.')
    d, v = status()
    if v == NEW:
        sys.exit('Already patched.')
    if v != OLD:
        sys.exit('Unexpected stack reserve %#x, not touching it.' % v)
    os.makedirs(os.path.dirname(BK), exist_ok=True)
    shutil.copy2(EXE, BK)
    assert sha(BK) == sha(EXE)
    b = bytearray(d)
    struct.pack_into('<Q', b, field_offset(d), NEW)
    open(EXE, 'wb').write(b)
    print('backup %s (%s)' % (BK, sha(BK)[:8]))
    status()
elif cmd == 'rollback':
    if running():
        sys.exit('M2EX is running. Close the game first.')
    shutil.copy2(BK, EXE)
    assert sha(BK) == sha(EXE)
    print('restored from backup')
    status()

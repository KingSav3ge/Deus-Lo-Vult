"""TEMPLATE: hash-guarded install of a staged change, with backup, receipt and one-command rollback.
DLVA rule set this implements: stage first; install only with the game closed; back up every file;
refuse if the live file changed since the stage was built (rebuild the stage on the live file instead);
print before/after hashes; give a rollback command.

Stage layout (STAGE_DIR):
  BASE.json   {"base": {"<rel path under ROOT>": "<sha256 of the live file the stage was built on>", ...},
               "new": ["<rel path of files the stage adds>", ...]}
  files/<rel path>   the new content for every path in base and new
usage: python install_stage.py STAGE_DIR
       python install_stage.py --rollback BACKUP_DIR
"""
import sys, os, shutil, hashlib, json, subprocess, datetime
ROOT = r'<C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War>'   # game root; mod files are mods\<YOUR_MOD>\...
GAME_EXES = ('medieval2', 'kingdoms.exe', 'm2ex')
def p(rel): return os.path.join(ROOT, *rel.replace('\\', '/').strip('/').split('/'))
def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def game_running():
    try: out = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
    except Exception: return False
    return any(n in out for n in GAME_EXES)
# Also check system.log: the last lines should show the game shut down (a crashed exe may linger).
if game_running(): sys.exit('game is running: close it first')
if sys.argv[1] == '--rollback':
    bk = sys.argv[2]; man = json.load(open(os.path.join(bk, 'FILES.json')))
    for rel in man['base']:
        shutil.copy2(os.path.join(bk, 'files', rel), p(rel)); print('restored', rel, sha(p(rel))[:8])
    for rel in man['new']:
        if os.path.exists(p(rel)): os.remove(p(rel)); print('removed', rel)
    sys.exit(0)
ST = sys.argv[1]; B = json.load(open(os.path.join(ST, 'BASE.json')))
changed = [r for r, h in B['base'].items() if sha(p(r)) != h]
if changed: sys.exit('live changed since the stage was built; rebuild it on live: ' + ', '.join(changed))
clash = [r for r in B.get('new', []) if os.path.exists(p(r))]
if clash: sys.exit('already present (roll back or remove first): ' + ', '.join(clash))
now = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
bk = os.path.join(os.path.dirname(os.path.abspath(ST)), 'backup-' + now)
rec = ['# Install receipt', '', '- Time: ' + now, '', '| File | Before | After |', '|---|---|---|']
for rel in B['base']:
    os.makedirs(os.path.dirname(os.path.join(bk, 'files', rel)), exist_ok=True)
    shutil.copy2(p(rel), os.path.join(bk, 'files', rel))
    shutil.copy2(os.path.join(ST, 'files', rel), p(rel))
    rec.append('| %s | %s | %s |' % (rel, B['base'][rel][:8], sha(p(rel))[:8]))
for rel in B.get('new', []):
    os.makedirs(os.path.dirname(p(rel)), exist_ok=True)
    shutil.copy2(os.path.join(ST, 'files', rel), p(rel))
    rec.append('| %s | new | %s |' % (rel, sha(p(rel))[:8]))
# verify: every installed file must equal its staged copy
for rel in list(B['base']) + B.get('new', []):
    assert sha(p(rel)) == sha(os.path.join(ST, 'files', rel)), 'hash mismatch after copy: ' + rel
os.makedirs(bk, exist_ok=True)
json.dump({'base': list(B['base']), 'new': B.get('new', [])}, open(os.path.join(bk, 'FILES.json'), 'w'), indent=1)
rec += ['', 'Rollback (game closed): `python install_stage.py --rollback "%s"`' % bk]
open(os.path.join(bk, 'INSTALL-RECEIPT.md'), 'w').write('\n'.join(rec)); print('\n'.join(rec))

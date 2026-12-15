"""Aging follow-ups (Claude, 2026-12-03). Two independent patches, rebuilt from whatever is live.

  python followups.py check   <data dir>              report state, write nothing
  python followups.py build   <data dir> <out> [vnv] [career]

vnv     text\\english\\export_VnVs.txt is the copy the game loads first (system.log 2026-12-03 08:52).
        The faiths install added 21 keys to text\\export_VnVs.txt only, so the faith traits show raw
        keys in game. Fix: make english a copy of text\\ after checking english has nothing text\\ lacks.
career  Path_General / Path_Governor for starting characters: Activate_Career1-3 need the hidden
        trait PresentAtGameStart, which nothing gives (the original DLV gave it in descr_strat).
        Fix: give it on the first two turns to every family member. Activate_Career then picks the
        path for the PLAYER's lords only (CharacterIsLocal) at a turn end: in a city -> Governor
        (-3 Command, better governance), in a castle or in the field -> General. AI lords unchanged.
"""
import sys, os, re

def vnv_keys(raw):
    return dict(re.findall(r'^\{(\w[^}]*)\}([^\r\n]*)', raw[2:].decode('utf-16-le'), re.M))

def vnv_state(d):
    a = open(os.path.join(d, 'text', 'export_VnVs.txt'), 'rb').read()
    b = open(os.path.join(d, 'text', 'english', 'export_VnVs.txt'), 'rb').read()
    ka, kb = vnv_keys(a), vnv_keys(b)
    only_eng = sorted(set(kb) - set(ka))
    only_text = sorted(set(ka) - set(kb))
    changed = sorted(k for k in set(ka) & set(kb) if ka[k] != kb[k])
    return a, b, only_eng, only_text, changed

MARK = ';==== DLVA career paths for starting lords (Claude 2026-12-03) ===='
CAREER = [
    '', '', MARK,
    '; Activate_Career1-3 assign Path_Governor / Path_General to the player\'s starting lords, but',
    '; need PresentAtGameStart, which descr_strat no longer gives. Give it during the first turns.',
    ';------------------------------------------',
    'Trigger dlva_present_at_game_start',
    '    WhenToTest CharacterTurnStart',
    '',
    '    Condition AgentType = family',
    '          and I_TurnNumber < 2',
    '          and Trait PresentAtGameStart < 1',
    '',
    '    Affects PresentAtGameStart  1  Chance  100',
    '',
]
CAREER_TEXT = {
    'PresentAtGameStart': 'Present at Game Start',
    'PresentAtGameStart_desc': 'This lord was alive when the campaign began.',
    'PresentAtGameStart_effects_desc': 'No effects',
}

def main():
    cmd, d = sys.argv[1], sys.argv[2]
    a, b, only_eng, only_text, changed = vnv_state(d)
    edct = open(os.path.join(d, 'export_descr_character_traits.txt'), 'rb').read().decode('latin-1')
    print('VnVs text\\ vs english\\: only in text\\ %d, only in english\\ %d, differing %d' % (len(only_text), len(only_eng), len(changed)))
    if only_text: print('  only in text\\:', ', '.join(only_text[:30]))
    print('career fix present:', MARK in edct, '| PresentAtGameStart given anywhere:', 'Affects PresentAtGameStart' in edct)
    if cmd == 'check': return
    out = sys.argv[3]; what = set(sys.argv[4:]) or {'vnv', 'career'}
    if only_eng or changed: sys.exit('english\\ has keys or text that text\\ lacks: reconcile by hand')
    os.makedirs(os.path.join(out, 'text', 'english'), exist_ok=True)
    vnv = a
    if 'career' in what:
        if MARK in edct: sys.exit('career fix already applied')
        if edct.count('and Trait PresentAtGameStart > 0') != 3: sys.exit('Activate_Career anchors changed')
        edct = edct.rstrip('\r\n') + '\r\n' + '\r\n'.join(CAREER) + '\r\n'
        open(os.path.join(out, 'export_descr_character_traits.txt'), 'wb').write(edct.encode('latin-1'))
        s = vnv[2:].decode('utf-16-le')
        for k in CAREER_TEXT:
            if re.search(r'^\{%s\}' % k, s, re.M): sys.exit('VnVs key exists ' + k)
        s = s.rstrip('\r\n') + '\r\n' + ''.join('{%s}\t%s\r\n' % kv for kv in CAREER_TEXT.items())
        vnv = b'\xff\xfe' + s.encode('utf-16-le')
    open(os.path.join(out, 'text', 'export_VnVs.txt'), 'wb').write(vnv)
    open(os.path.join(out, 'text', 'english', 'export_VnVs.txt'), 'wb').write(vnv)
    print('built', sorted(what), '->', out)

main()

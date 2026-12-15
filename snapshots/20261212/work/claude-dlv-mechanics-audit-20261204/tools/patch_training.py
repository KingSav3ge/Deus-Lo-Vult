"""Batch 3: StrikeQ's field training for every lord, on today's calendar (Claude, 2026-12-04).
Only 24 traits are still player-only once AI twins are counted. The supply system (Supplies,
TimeInField, Turnsaway...), the school minigame and the dungeon stay player-only by design.
Field training changes:
 - Learned_* (Command, Chivalry, Dread, Piety, Loyalty), Military_Graduate and End_Military_Student
   lose FactionIsLocal, so AI lords learn from a skilled relative in the field too.
 - A lord whose career v2 aptitude makes him a soldier starts the training window (MilitaryGraduate 1),
   as a graduate of the military school does.
 - The window was 6 turns, 3 years at DLV's 2 turns a year; it is 12 turns (3 years) at 4 a year.
Edits an EDCT in place: python patch_training.py <EDCT path>"""
import sys, re

def main(p):
    t = open(p, 'rb').read().decode('latin-1')
    nl = '\r\n' if '\r\n' in t else '\n'
    n = {'local': 0, 'soldier': 0, 'window': 0}
    def fix_block(m):
        name, body = m.group(2), m.group(3)
        if name.startswith('Learned_') or name in ('Military_Graduate', 'End_Military_Student'):
            body, k = re.subn(r'\n[ \t]*and FactionIsLocal[^\n]*', '', body, count=1)
            n['local'] += k
            if name == 'End_Military_Student':
                body, k = re.subn(r'Trait MilitaryGraduate > 5', 'Trait MilitaryGraduate > 11', body); n['window'] += k
            if name == 'Military_Graduate':
                body, k = re.subn(r'Trait MilitaryGraduate < 6', 'Trait MilitaryGraduate < 12', body); n['window'] += k
        if name.startswith('Activate_Career_soldier') and 'MilitaryGraduate' not in body:
            body, k = re.subn(r'(\n([ \t]*)Affects FormerMilitaryEducation\s+1\s+Chance\s+100[^\n]*)',
                              lambda mm: mm.group(1) + '\n' + mm.group(2) + 'Affects MilitaryGraduate  1  Chance  100', body, count=1)
            n['soldier'] += k
        return 'Trigger' + m.group('sp') + name + body
    t2 = re.sub(r'(?m)^Trigger(?P<sp>[ \t]+)(\S+)(.*?)(?=^Trigger[ \t]|\Z)', fix_block, t.replace('\r\n', '\n'), flags=re.S)
    # MilitaryGraduate trait levels top out at threshold 11, so counting to 12 needs no new level.
    if n['local'] < 17 or n['soldier'] < 5 or n['window'] != 2:
        sys.exit('unexpected counts %s' % n)
    open(p, 'wb').write(t2.replace('\n', nl).encode('latin-1'))
    print('training:', n)

if __name__ == '__main__':
    main(sys.argv[1])

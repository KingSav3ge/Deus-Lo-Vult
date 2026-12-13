"""Careers x titles, offices and ancillaries (Claude, 2026-12-07). Ian: build the ancillaries and traits into the
career paths system. Edits copies of live EDCT and EDAN:
  python build_career_links.py <live data dir> <out dir>
EDCT (type tests only: EDCT is read before EDAN, so it may not name ancillaries):
 - Appointment to a military office (commander or marshal) puts a lord without a career on the military path;
   a plain Governor (not yet Steward) is moved to it. The office speeds promotion: marshal office -> Captain of
   the Host, commander office -> Captain, then Marshal.
 - A settlement title held in residence puts a lord without a career on the governor path and speeds him to
   Steward. A court office (DLV's chancellor, seneschal ...) speeds a Steward to Chancellor.
EDAN: career ranks attract matching retainers. Captains and Marshals in the field draw military men (drillmaster,
quartermaster, scout, master smith ...); Stewards and Chancellors at their seat draw administrators (architect,
treasurer, scribe, tax farmer ...). DLV's own culture exclusions still apply."""
import sys, os, re
D, OUT = sys.argv[1], sys.argv[2]
rd = lambda p: open(os.path.join(D, p), 'rb').read().decode('latin-1')
c = rd('export_descr_character_traits.txt').replace('\r\n', '\n')
a = rd('export_descr_ancillaries.txt').replace('\r\n', '\n')
if 'dlva_career_office_' in c: sys.exit('career links already in EDCT')

def trig(name, conds, actions):
    return ['Trigger ' + name, '    WhenToTest CharacterTurnEnd', '', '    Condition ' + conds[0]] + \
           ['          and ' + x for x in conds[1:]] + [''] + ['    ' + x for x in actions] + ['', ';------------------------------------------']

T = ['', ';==== DLVA careers x titles and offices (Claude 2026-12-07, work/claude-titles-20261207) ====', ';------------------------------------------']
for o in ('commander', 'marshal'):
    T += trig('dlva_career_office_soldier_' + o, ['AgentType = family', 'HasAncType dlva_office_' + o, 'Trait Path_General < 1', 'Trait Path_Governor < 2'],
              ['Affects Path_Governor  -999  Chance  100', 'Affects Path_General  3  Chance  100'])
T += trig('dlva_career_office_captain_marshal', ['AgentType = family', 'HasAncType dlva_office_marshal', 'Trait Path_General = 1', 'RandomPercent < 15'], ['Affects Path_General  3  Chance  100'])
T += trig('dlva_career_office_captain_commander', ['AgentType = family', 'HasAncType dlva_office_commander', 'Trait Path_General = 1', 'RandomPercent < 25'], ['Affects Path_General  3  Chance  100'])
T += trig('dlva_career_office_marshal', ['AgentType = family', 'HasAncType dlva_office_commander', 'Trait Path_General = 2', 'RandomPercent < 15'], ['Affects Path_General  4  Chance  100'])
T += trig('dlva_career_title_governor', ['AgentType = family', 'HasAncType dlva_title', 'EndedInSettlement', 'Trait Path_Governor < 1', 'Trait Path_General < 1'], ['Affects Path_Governor  1  Chance  100'])
T += trig('dlva_career_title_steward', ['AgentType = family', 'HasAncType dlva_title', 'EndedInSettlement', 'Trait Path_Governor = 1', 'RandomPercent < 8'], ['Affects Path_Governor  2  Chance  100'])
T += trig('dlva_career_court_chancellor', ['AgentType = family', 'HasAncType office', 'EndedInSettlement', 'Trait Path_Governor = 2', 'RandomPercent < 6'], ['Affects Path_Governor  3  Chance  100'])
c = c.rstrip('\n') + '\n' + '\n'.join(T) + '\n'

anc = set(re.findall(r'(?m)^Ancillary\s+(\S+)', a))
MIL = ['drillmaster', 'quartermaster', 'scout', 'master_smith', 'military_engineer', 'siege_engineer', 'master_of_horse', 'master_of_archers', 'veteran_warrior', 'mentor']
ADM = ['architect', 'master_mason', 'overseer', 'treasurer', 'money_counter', 'tax_farmer', 'scribe_ancillary', 'academic_advisor', 'mathematician', 'herald']
miss = [x for x in MIL + ADM if x not in anc]
if miss: sys.exit('missing ancillaries: %s' % miss)
E = ['', ';==== DLVA career retainers (Claude 2026-12-07): career ranks attract matching retainers ====', ';------------------------------------------']
for x in MIL:
    E += ['Trigger dlva_career_retainer_' + x, 'WhenToTest CharacterTurnEnd', '    Condition AgentType = family', '          and Trait Path_General >= 2',
          '          and not EndedInSettlement', '          and RandomPercent < 3', '    AcquireAncillary %s chance  10' % x, '']
for x in ADM:
    E += ['Trigger dlva_career_retainer_' + x, 'WhenToTest CharacterTurnEnd', '    Condition AgentType = family', '          and Trait Path_Governor >= 2',
          '          and EndedInSettlement', '          and RandomPercent < 3', '    AcquireAncillary %s chance  10' % x, '']
a = a.rstrip('\n') + '\n' + '\n'.join(E) + '\n'
os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, 'export_descr_character_traits.txt'), 'wb').write(c.replace('\n', '\r\n').encode('latin-1'))
open(os.path.join(OUT, 'export_descr_ancillaries.txt'), 'wb').write(a.replace('\n', '\r\n').encode('latin-1'))
print('career links: EDCT +%d triggers, EDAN +%d retainer triggers' % (sum(1 for x in T if x.startswith('Trigger')), len(MIL + ADM)))

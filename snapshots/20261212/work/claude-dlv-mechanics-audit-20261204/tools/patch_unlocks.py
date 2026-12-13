"""Batch 1: switch back on the DLV content that DLVA's buildings file still gates on event counters
nothing sets any more (Claude, 2026-12-04). Rebuilds from live:
  python patch_unlocks.py <live data dir> <out dir>
Adds one block to campaign_script.txt before wait_monitors. Touches nothing else.

1. Knight ranks: knight/banneret/commander/grandcross (+ inferior/superior/nobile/excellentis) = 1.
   DLV 5/6 set these to 1 for everyone ("AI factions are not restricted"); DLVA dropped the lines,
   locking 395 knightly recruit lines.
2. Building tiers: mil_level_1-4, gov_level_1-4, wonder = 1, DLV's "points declined" default.
   Without them castles never get drill squares and beyond, and 9 wonder levels never build.
3. Inventions in their historical year, with the vanilla historic-event messages (text exists):
   windmill 1185, magnetic compass 1190, eyeglasses 1286, gunpowder 1326, printing press 1450,
   world is round 1492. Gunpowder gates 65 recruit lines and 14 building levels.
4. DLV's summer/winter counters (kivals_summer / kivals_winter), alternating each turn as in DLV:
   12 farm levels pay only in summer. Script counters do not survive a reload, so the phase can
   shift by one turn after loading a save.
"""
import sys, os
BEGIN = '; DLVA DLV-UNLOCKS BEGIN: DLV content switched back on (work/claude-dlv-mechanics-audit-20261204)'
END = '; DLVA DLV-UNLOCKS END'
INVENTIONS = [('first_windmill', 1185), ('first_magnetic_compass', 1190), ('first_eyeglasses', 1286),
              ('gunpowder_discovered', 1326), ('first_printing_press', 1450), ('world_is_round', 1492)]
RANKS = ['knight_present', 'banneret_present', 'commander_present', 'grandcross_present',
         'inferior_present', 'superior_present', 'nobile_present', 'excellentis_present']
TIERS = ['mil_level_1', 'mil_level_2', 'mil_level_3', 'mil_level_4',
         'gov_level_1', 'gov_level_2', 'gov_level_3', 'gov_level_4', 'wonder']

def block():
    L = [BEGIN,
         '; Knight ranks and DLV building tiers: on for everyone, as DLV had them. Event counters are saved.',
         'monitor_event FactionTurnStart FactionIsLocal',
         '\tand I_EventCounter dlva_dlv_unlocks == 0',
         '\tset_event_counter dlva_dlv_unlocks 1']
    L += ['\tset_event_counter %s 1' % c for c in RANKS + TIERS]
    L += ['\tterminate_monitor', 'end_monitor', '',
          '; Inventions in their historical year (4 turns a year from summer 1180).']
    for ev, year in INVENTIONS:
        L += ['monitor_event FactionTurnStart FactionIsLocal',
              '\tand I_TurnNumber >= %d' % ((year - 1180) * 4),
              '\tand I_EventCounter %s == 0' % ev,
              '\tset_event_counter %s 1' % ev,
              '\thistoric_event %s' % ev,
              '\tterminate_monitor', 'end_monitor']
    L += ['', '; DLV seasons: summer on the first turn, then alternating.',
          'declare_counter dlva_season',
          'monitor_event PreFactionTurnStart FactionIsLocal',
          '\tinc_counter dlva_season 1',
          '\tif I_CompareCounter dlva_season > 1',
          '\t\tset_counter dlva_season 0',
          '\tend_if',
          '\tif I_CompareCounter dlva_season = 1',
          '\t\tset_event_counter kivals_summer 1',
          '\t\tset_event_counter kivals_winter 0',
          '\tend_if',
          '\tif I_CompareCounter dlva_season = 0',
          '\t\tset_event_counter kivals_summer 0',
          '\t\tset_event_counter kivals_winter 1',
          '\tend_if',
          'end_monitor', END, '']
    return '\r\n'.join(L)

def main(live, out):
    p = os.path.join(live, 'world', 'maps', 'campaign', 'imperial_campaign', 'campaign_script.txt')
    t = open(p, 'rb').read().decode('latin-1')
    if BEGIN.split(':')[0] in t: sys.exit('already applied')
    for c in RANKS + TIERS + [e for e, _ in INVENTIONS] + ['kivals_summer']:
        if ('set_event_counter %s ' % c) in t: sys.exit('live script already sets %s: re-audit first' % c)
    i = t.rfind('wait_monitors')
    if i < 0 or t.count('wait_monitors') != 1: sys.exit('wait_monitors anchor')
    t = t[:i] + block() + '\r\n' + t[i:]
    q = os.path.join(out, 'world', 'maps', 'campaign', 'imperial_campaign')
    os.makedirs(q, exist_ok=True)
    open(os.path.join(q, 'campaign_script.txt'), 'wb').write(t.encode('latin-1'))
    print('patched ->', out)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])

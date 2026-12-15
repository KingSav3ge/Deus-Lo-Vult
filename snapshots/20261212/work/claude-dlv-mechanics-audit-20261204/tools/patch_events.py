"""Batch 6: DLV's court events back in the campaign (Claude, 2026-12-04).
DLV offered the player yes/no court events: Royal Hunt, Tournament, Trade Fair, Holy Council, Banquet,
Royal Justice, the Gambler, the Money Lender, the Mercenary Trader and the Dungeon. DLVA kept their text
(text/historic_events.txt) and their trait/ancillary rewards (I_EventCounter <event>_accepted), and the
buildings file still gates 40 mercenary-camp recruit lines on merc1-8, but the script that raised them was
dropped. This block restores them from DLV 5.2's script, with these changes:
 - DLV's military/government points lines are dropped (that system is not in DLVA).
 - The chance is 3% a turn instead of 5%, so the yearly rate stays near DLV's at 4 turns a year.
 - The Holy Council is offered to every faith with a major temple, not only Catholic, Orthodox and Sunni.
 - The Retire, Draft and Civil War events are left out: aging/careers v2 handle retirement, and the other two
   ran on DLV's points and unit-limit counters.
Player only, as in DLV. Rebuilds from live: python patch_events.py <live data dir> <out dir>"""
import sys, os
BEGIN = '; DLVA COURT-EVENTS BEGIN: DLV court events restored (work/claude-dlv-mechanics-audit-20261204)'
END = '; DLVA COURT-EVENTS END'
P = 3  # percent a turn
COUNCIL = [('catholic', 'abbey'), ('orthodox', 'abbey_o'), ('oriental', 'abbey_o_or'), ('islam', 'minareted_masjid'),
           ('shia', 'minareted_masjid_sh'), ('ibadi', 'minareted_masjid_ib'), ('pagan', 'm_temple_velnias'),
           ('tengriism', 'm_temple_velnias_mongols'), ('african', 'm_temple_velnias_af'), ('sun', 'great_pyramid'),
           ('spirit', 'great_pyramid_sp')]
SIMPLE = [  # event, decided counter, building, cost
    ('royal_hunt', 'dlva_ev_hunt', 'knights_stables', 2000),
    ('royal_tournament', 'dlva_ev_tournament', 'barons_stables', 2000),
    ('trade_fair', 'dlva_ev_fair', 'fairground', 3000),
    ('royal_banquet', 'dlva_ev_banquet', 'town_hall', 2000),
    ('royal_justice', 'dlva_ev_justice', 'council_chambers', 2000),
]
EVENTS = [e for e, _, _, _ in SIMPLE] + ['holy_council', 'gambler', 'dungeon', 'mercenary_trader']

def block():
    L = [BEGIN, '; Player-only yes/no court events. The reward triggers are in the traits and ancillaries files.']
    ctrs = [c for _, c, _, _ in SIMPLE] + ['dlva_ev_council', 'dlva_ev_game', 'dlva_ev_dungeon', 'dlva_ev_camp',
            'dlva_ev_camp_turn', 'dlva_ev_loan_paid', 'dlva_ev_payback', 'dlva_ev_turn']
    L += ['declare_counter ' + c for c in ctrs]
    L += ['set_counter dlva_ev_loan_paid 1', '',
          '; each turn the answers from last turn expire',
          'monitor_event PreFactionTurnStart FactionIsLocal']
    for e in EVENTS + ['money_lender']:
        if e == 'money_lender': continue
        L += ['\tset_event_counter %s_accepted 0' % e, '\tset_event_counter %s_declined 0' % e]
    L += ['\tset_counter %s 1' % c for c in [c for _, c, _, _ in SIMPLE] + ['dlva_ev_council', 'dlva_ev_game', 'dlva_ev_camp']]
    L += ['\tset_counter dlva_ev_turn 1',
          '\tif I_CompareCounter dlva_ev_camp_turn < 0', '\t\tinc_counter dlva_ev_camp_turn 1', '\tend_if',
          '\tif I_CompareCounter dlva_ev_camp_turn = 0']
    L += ['\t\tset_event_counter merc%d 0' % i for i in range(1, 9)]
    L += ['\tend_if', 'end_monitor', '']
    for e, c, b, cost in SIMPLE:
        L += ['; ' + e,
              'monitor_event FactionTurnStart FactionIsLocal', '\tand FactionBuildingExists >= ' + b,
              '\tand RandomPercent < %d' % P, '\thistoric_event %s true' % e, 'end_monitor',
              'monitor_conditions I_EventCounter %s_accepted = 1' % e, '\tand I_CompareCounter %s = 1' % c,
              '\tconsole_command add_money -%d' % cost, '\tset_counter %s 0' % c, 'end_monitor', '']
    L += ['; holy_council: every faith with a major temple']
    for rel, b in COUNCIL:
        L += ['monitor_event FactionTurnStart FactionIsLocal', '\tand FactionReligion ' + rel,
              '\tand FactionBuildingExists >= ' + b, '\tand RandomPercent < %d' % P,
              '\thistoric_event holy_council true', 'end_monitor']
    L += ['monitor_conditions I_EventCounter holy_council_accepted = 1', '\tand I_CompareCounter dlva_ev_council = 1',
          '\tconsole_command add_money -2000', '\tset_counter dlva_ev_council 0', 'end_monitor', '',
          '; gambler',
          'monitor_event FactionTurnStart FactionIsLocal', '\tand FactionBuildingExists >= tavern',
          '\tand RandomPercent < %d' % P, '\thistoric_event gambler true', 'end_monitor',
          'monitor_conditions I_EventCounter gambler_accepted = 1', '\tand I_CompareCounter dlva_ev_game = 1',
          '\tgenerate_random_counter dlva_playgame 1 2',
          '\tif I_EventCounter dlva_playgame = 1', '\t\tconsole_command add_money -5000', '\t\thistoric_event play_lost', '\tend_if',
          '\tif I_EventCounter dlva_playgame = 2', '\t\tconsole_command add_money 5000', '\t\thistoric_event play_won', '\tend_if',
          '\tset_counter dlva_ev_game 0', 'end_monitor', '',
          '; dungeon: a disobedient lord in a settlement with a dungeon, while the king holds his seat',
          'monitor_event CharacterTurnEnd FactionIsLocal', '\tand not IsFactionLeader', '\tand Trait Disobedient >= 1',
          '\tand Trait Reconciled_to_his_King < 1', '\tand Trait Thrown_in_Dungeon < 1',
          '\tand FactionLeaderTrait Seat_of_Power > 0', '\tand EndedInSettlement',
          '\tand SettlementBuildingExists >= dungeon', '\thistoric_event dungeon_prepare', 'end_monitor',
          'monitor_event CharacterSelected CharacterIsLocal', '\tand not IsFactionLeader', '\tand Trait Disobedient >= 1',
          '\tand Trait Reconciled_to_his_King < 1', '\tand Trait Thrown_in_Dungeon < 1',
          '\tand FactionLeaderTrait Seat_of_Power > 0', '\tand EndedInSettlement',
          '\tand I_EventCounter dungeon_prepare = 1', '\thistoric_event dungeon true',
          '\tset_event_counter dungeon_prepare 0', '\tset_counter dlva_ev_dungeon 1', 'end_monitor',
          'monitor_conditions I_EventCounter dungeon_accepted = 1', '\tand I_CompareCounter dlva_ev_dungeon = 1',
          '\te_select_character', '\tconsole_command give_trait this Thrown_in_Dungeon 1',
          '\tset_counter dlva_ev_dungeon 0', 'end_monitor',
          'monitor_conditions I_EventCounter dungeon_declined = 1', '\tand I_CompareCounter dlva_ev_dungeon = 1',
          '\te_select_character', '\tconsole_command give_trait this Reconciled_to_his_King 1',
          '\tconsole_command add_money -3000', '\tset_counter dlva_ev_dungeon 0', 'end_monitor', '',
          '; money lender: 20000 now, 1000 a turn for 40 turns (10 years)']
    for b in ('synagogue', 'merchant_bank'):
        L += ['monitor_event FactionTurnStart FactionIsLocal', '\tand I_CompareCounter dlva_ev_loan_paid = 1',
              '\tand FactionBuildingExists >= ' + b, '\tand Treasury < 0', '\tand RandomPercent < 40',
              '\thistoric_event money_lender true', '\tset_counter dlva_ev_loan_paid 0', 'end_monitor']
    L += ['monitor_event FactionTurnStart FactionIsLocal', '\tand I_EventCounter money_lender_declined = 1',
          '\tand I_CompareCounter dlva_ev_loan_paid = 0', '\tset_counter dlva_ev_loan_paid 1',
          '\tset_event_counter money_lender_declined 0', 'end_monitor',
          'monitor_conditions I_EventCounter money_lender_accepted = 1', '\tand I_CompareCounter dlva_ev_turn = 1',
          '\tand I_CompareCounter dlva_ev_loan_paid = 0', '\tinc_counter dlva_ev_payback 1',
          '\tif I_CompareCounter dlva_ev_payback = 1', '\t\tconsole_command add_money 20000', '\tend_if',
          '\tif I_CompareCounter dlva_ev_payback > 1', '\t\tconsole_command add_money -1000', '\tend_if',
          '\tif I_CompareCounter dlva_ev_payback > 41', '\t\tset_counter dlva_ev_loan_paid 1', '\t\tset_counter dlva_ev_payback 0',
          '\t\tset_event_counter money_lender_accepted 0', '\tend_if', '\tset_counter dlva_ev_turn 0', 'end_monitor', '',
          '; mercenary trader: opens one of the 8 mercenary camp offers for 2 turns',
          'monitor_event FactionTurnStart FactionIsLocal', '\tand FactionBuildingExists >= camp',
          '\tand I_CompareCounter dlva_ev_camp_turn = 0', '\tand RandomPercent < %d' % P,
          '\thistoric_event mercenary_trader true', 'end_monitor',
          'monitor_conditions I_EventCounter mercenary_trader_accepted = 1', '\tand I_CompareCounter dlva_ev_camp = 1',
          '\tconsole_command add_money -1000', '\tgenerate_random_counter dlva_mercenary 1 8']
    for i in range(1, 9):
        L += ['\tif I_EventCounter dlva_mercenary = %d' % i]
        L += ['\t\tset_event_counter merc%d %d' % (j, 1 if j == i else 0) for j in range(1, 9)]
        L += ['\tend_if']
    L += ['\tset_counter dlva_ev_camp 0', '\tset_counter dlva_ev_camp_turn -2', 'end_monitor', END, '']
    return '\r\n'.join(L)

def main(live, out):
    p = os.path.join(live, 'world', 'maps', 'campaign', 'imperial_campaign', 'campaign_script.txt')
    t = open(p, 'rb').read().decode('latin-1')
    if BEGIN.split(':')[0] in t: sys.exit('already applied')
    for e in EVENTS:
        if 'historic_event %s true' % e in t: sys.exit('live script already offers %s: re-audit first' % e)
    i = t.rfind('wait_monitors')
    if i < 0 or t.count('wait_monitors') != 1: sys.exit('wait_monitors anchor')
    t = t[:i] + block() + '\r\n' + t[i:]
    q = os.path.join(out, 'world', 'maps', 'campaign', 'imperial_campaign')
    os.makedirs(q, exist_ok=True)
    open(os.path.join(q, 'campaign_script.txt'), 'wb').write(t.encode('latin-1'))
    print('patched ->', out)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])

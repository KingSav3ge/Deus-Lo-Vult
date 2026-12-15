#!/usr/bin/env python3
"""Offline decision-order checks for the v3 archetype trees (not an engine emulation).

    python -B Ascendance_AI/design-1180-v3/check_archetypes.py <staged source descr_campaign_ai_db_ex.xml>
"""
import sys
import xml.etree.ElementTree as ET

ORDER = {'Allied': 0, 'Neutral': 1, 'AtWar': 2, 'false': 0, 'true': 1}
STRINGS = {'target_faction', 'target_religion'}
INVADE = {'invade_none', 'invade_raids', 'invade_opportunistic', 'invade_start', 'invade_buildup', 'invade_immediate'}
DEFENSE = {'defend_minimal', 'defend_normal', 'defend_raid', 'defend_fortified', 'defend_deep', 'defend_frontline'}


def val(v):
    if v in ORDER:
        return ORDER[v]
    return float(v)


def decide(label, state, section='invasion_decisions'):
    out = {}
    for rule in label.find(section).findall('decision_entry'):
        ok = True
        for tag, cmp in (('min_entry', lambda a, b: a >= b), ('max_entry', lambda a, b: a <= b)):
            b = rule.find(tag)
            if b is None:
                continue
            for k, v in b.attrib.items():
                if k not in state:
                    ok = False  # unknown condition in this check: treat as not matching
                    continue
                ok &= (state[k] == v) if k in STRINGS else cmp(val(state[k]), val(v))
        if not ok:
            continue
        a = rule.find('faction_attitude').attrib
        for k, v in a.items():
            out[k] = str(int(out.get(k, '0')) + int(v)) if k in ('invade_priority', 'pts_alliance') else v
        if a.get('continue') != 'true':
            return out
    return out


BASE = dict(stance='Neutral', is_protectorate='false', trusted_ally_protectorate='false', has_ceasehostilities='false',
            num_turns_ceasfire='99', target_faction='x', target_religion='catholic', is_neighbour='true',
            turn_number='40', num_enemies='0', faction_standing='-0.5', frontline_balance='3.5', military_balance='3.5',
            production_balance='2.0', free_strength_balance='2.0', target_num_enemies='0', enemy_excommunicated='false',
            most_desirable='false', strongest_neighbour='false', rand='0.9', num_settlements='5',
            borders_all_our_regions='false', target_is_shadow='false', target_weakest_neighbour='false',
            target_human='false', trusted_ally_enemy='false')


def main():
    root = ET.parse(sys.argv[1]).getroot()
    for e in root.iter('faction_attitude'):
        assert e.get('invade', 'invade_none') in INVADE | {'true', 'false'}, e.attrib
        assert e.get('defense', 'defend_normal') in DEFENSE, e.attrib
    rebel = 'slave' if any(e.get('target_faction') == 'slave' for e in root.iter('min_entry')) else 'independents'
    L = {l.get('name'): l for l in root.findall('faction_ai_label')}
    S = lambda **kw: BASE | kw
    checks = [
        ('crusader prefers Muslim neighbour', 'asc_spain', S(target_religion='islam', frontline_balance='1.4'), lambda r: r['invade'] == 'invade_buildup'),
        ('crusader presses holy war', 'asc_elo', S(stance='AtWar', target_religion='islam', frontline_balance='1.3', military_balance='1.0'), lambda r: r['invade'] == 'invade_immediate'),
        ('crusader reluctant vs Catholic (low roll)', 'asc_portugal', S(rand='0.3'), lambda r: r['invade'] == 'invade_none'),
        ('crusader still weak = no war', 'asc_spain', S(target_religion='islam', frontline_balance='0.9'), lambda r: r['invade'] == 'invade_none'),
        ('jihad prefers Christian neighbour', 'asc_egypt', S(target_religion='catholic', frontline_balance='1.3'), lambda r: r['invade'] == 'invade_buildup'),
        ('merchant raids in war', 'asc_venice', S(stance='AtWar', frontline_balance='1.5', military_balance='1.2'), lambda r: r['invade'] == 'invade_raids' and r.get('want_peace') == 'true'),
        ('merchant no conquest at 2x', 'asc_genoa', S(frontline_balance='2.2', military_balance='2.2'), lambda r: r['invade'] == 'invade_none'),
        ('merchant courts friends', 'asc_pisa', S(faction_standing='0.1'), lambda r: r.get('want_ally') == 'true'),
        ('raider raids most desirable', 'asc_turks', S(most_desirable='true', frontline_balance='1.1'), lambda r: r['invade'] == 'invade_raids'),
        ('overlord offers protection', 'asc_hre', S(rand='0.5'), lambda r: r.get('want_offer_protect') == 'true' and r['invade'] == 'invade_none'),
        ('client courts strongest neighbour', 'asc_bosnia', S(strongest_neighbour='true'), lambda r: r.get('want_be_protect') == 'true'),
        ('opportunist strikes distracted', 'asc_hungary', S(target_num_enemies='1', frontline_balance='1.3'), lambda r: r['invade'] == 'invade_buildup'),
        ('opportunist waits otherwise', 'asc_hungary', S(rand='0.5'), lambda r: r['invade'] == 'invade_none'),
        ('highland raids in war', 'asc_wales', S(stance='AtWar', frontline_balance='1.1', military_balance='1.0'), lambda r: r['invade'] == 'invade_raids'),
        ('community never starts wars', 'asc_dlva_cahokia', S(), lambda r: r['invade'] == 'invade_none'),
        ('community still takes rebels', 'asc_dlva_cahokia', S(target_faction=rebel, frontline_balance='2.5', military_balance='1.5'), lambda r: r['invade'] == 'invade_buildup'),
        ('safety: allied never invaded', 'asc_spain', S(stance='Allied', target_religion='islam'), lambda r: r['invade'] == 'invade_none'),
        ('safety: opening turns', 'asc_egypt', S(target_religion='catholic', turn_number='3'), lambda r: r['invade'] == 'invade_none'),
        ('safety: weak at war sues for peace', 'asc_elo', S(stance='AtWar', target_religion='islam', military_balance='0.5', frontline_balance='1.3'), lambda r: r.get('want_peace') == 'true'),
        ('kingdom unchanged', 'asc_poland', S(frontline_balance='2.0', military_balance='1.2'), lambda r: r['invade'] == 'invade_buildup'),
    ]
    failed = 0
    for name, lab, state, ok in checks:
        r = decide(L[lab], state)
        good = bool(r) and ok(r)
        failed += not good
        print(('PASS ' if good else 'FAIL ') + name + ('' if good else '  -> ' + str(r)))
    d = decide(L['asc_bosnia'], S(stance='AtWar', frontline_balance='0.4', military_balance='0.4'), 'defend_decisions')
    good = d.get('want_be_protect') == 'true'; failed += not good
    print(('PASS' if good else 'FAIL') + ' client asks for protection when overwhelmed', '' if good else d)
    print('%d checks, %d failed' % (len(checks) + 1, failed))
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()

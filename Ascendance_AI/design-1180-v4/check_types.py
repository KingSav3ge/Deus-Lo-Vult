#!/usr/bin/env python3
"""Offline decision-order checks for the v4 behaviour types (not an engine emulation).

    python -B Ascendance_AI/design-1180-v4/check_types.py <staged source descr_campaign_ai_db_ex.xml>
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
    inv = lambda want: (lambda r: r.get('invade') == want)
    has = lambda k, v='true': (lambda r: r.get(k) == v)
    W = dict(stance='AtWar')
    checks = [
        ('crusader_state presses war on Muslims', 'asc_elo', S(**W, target_religion='islam', frontline_balance='1.3', military_balance='1.0'), inv('invade_immediate')),
        ('crusader_state leagues with Catholics', 'asc_tripoli', S(rand='0.9', faction_standing='0.0'), has('want_ally')),
        ('reconquista prefers Muslim neighbour', 'asc_spain', S(target_religion='islam', frontline_balance='1.4'), inv('invade_buildup')),
        ('reconquista spares Catholics on low roll', 'asc_portugal', S(rand='0.3'), inv('invade_none')),
        ('baltic crusader targets pagans', 'asc_denmark', S(target_religion='pagan', frontline_balance='1.5'), inv('invade_buildup')),
        ('jihad sultanate prefers Christians', 'asc_egypt', S(target_religion='catholic', frontline_balance='1.3'), inv('invade_buildup')),
        ('reformist caliphate presses war', 'asc_moors', S(**W, target_religion='catholic', frontline_balance='1.3', military_balance='1.0'), inv('invade_immediate')),
        ('prestige caliphate never starts wars', 'asc_abbasids', S(target_religion='catholic', faction_standing='-0.5'), inv('invade_none')),
        ('maritime republic raids in war', 'asc_venice', S(**W, frontline_balance='1.5', military_balance='1.2'), lambda r: r['invade'] == 'invade_raids' and r.get('want_peace') == 'true'),
        ('maritime republic no conquest at 2x', 'asc_genoa', S(frontline_balance='2.2', military_balance='2.2'), inv('invade_none')),
        ('trade republic raids in war', 'asc_flanders', S(**W, frontline_balance='1.5', military_balance='1.2'), inv('invade_raids')),
        ('communal league builds coalition vs strongest', 'asc_milan', S(strongest_neighbour='true'), lambda r: r.get('alliance_against') == '8'),
        ('expanding commune takes desirable target', 'asc_florence', S(most_desirable='true', frontline_balance='1.6'), inv('invade_buildup')),
        ('steppe raider raids desirable', 'asc_lit', S(most_desirable='true', frontline_balance='1.1'), inv('invade_raids')),
        ('steppe horde all-out offensive', 'asc_mongols', S(**W, frontline_balance='1.3', military_balance='1.0'), inv('invade_immediate')),
        ('frontier sultanate prefers Christians', 'asc_turks', S(target_religion='orthodox', frontline_balance='1.3'), inv('invade_buildup')),
        ('imperial overlord offers protection', 'asc_hre', S(rand='0.5'), lambda r: r.get('want_offer_protect') == 'true' and r['invade'] == 'invade_none'),
        ('embattled empire offers protection', 'asc_byzantium', S(rand='0.5'), has('want_offer_protect')),
        ('ascendant monarchy strikes distracted', 'asc_france', S(target_num_enemies='1', frontline_balance='1.4'), inv('invade_buildup')),
        ('dynastic empire offers protection', 'asc_england', S(rand='0.5'), has('want_offer_protect')),
        ('client survivor courts protector', 'asc_bosnia', S(strongest_neighbour='true'), has('want_be_protect')),
        ('restive vassal rises when overlord busy', 'asc_scotland', S(strongest_neighbour='true', target_num_enemies='1', frontline_balance='1.0'), inv('invade_opportunistic')),
        ('imperial fief courts overlord', 'asc_bohemia', S(strongest_neighbour='true', rand='0.3'), has('want_be_protect')),
        ('successor remnant never expands', 'asc_zengids_mosul', S(target_religion='catholic'), inv('invade_none')),
        ('opportunist waits otherwise', 'asc_hungary', S(rand='0.5'), inv('invade_none')),
        ('golden age kingdom vs Muslims', 'asc_timurids', S(target_religion='islam', frontline_balance='1.3'), inv('invade_buildup')),
        ('norman sea power strikes distracted', 'asc_sicily', S(target_num_enemies='1', frontline_balance='1.5'), inv('invade_buildup')),
        ('highland defender counterattacks with edge', 'asc_wales', S(**W, frontline_balance='1.6', military_balance='1.0'), inv('invade_opportunistic')),
        ('inward realm never starts wars', 'asc_norway', S(), inv('invade_none')),
        ('divided realm spares Catholics on low roll', 'asc_poland', S(rand='0.5'), inv('invade_none')),
        ('tribute state raids desirable', 'asc_mayans', S(target_religion='sun', most_desirable='true', frontline_balance='1.3'), inv('invade_raids')),
        ('community never starts wars', 'asc_dlva_cahokia', S(), inv('invade_none')),
        ('community still takes rebels', 'asc_dlva_cahokia', S(target_faction=rebel, frontline_balance='2.5', military_balance='1.5'), inv('invade_buildup')),
        ('safety: allied never invaded', 'asc_mongols', S(stance='Allied'), inv('invade_none')),
        ('safety: opening turns quiet', 'asc_egypt', S(target_religion='catholic', turn_number='3'), inv('invade_none')),
        ('safety: weak at war sues for peace', 'asc_elo', S(**W, target_religion='islam', military_balance='0.5', frontline_balance='1.3'), has('want_peace')),
    ]
    failed = 0
    for name, lab, state, ok in checks:
        r = decide(L[lab], state)
        good = bool(r) and ok(r)
        failed += not good
        print(('PASS ' if good else 'FAIL ') + name + ('' if good else '  -> ' + str(r)))
    for name, lab in (('client asks protection when overwhelmed', 'asc_bosnia'), ('crusader state asks protection when overwhelmed', 'asc_antioch')):
        d = decide(L[lab], S(**W, frontline_balance='0.4', military_balance='0.4'), 'defend_decisions')
        good = d.get('want_be_protect') == 'true'; failed += not good
        print(('PASS ' if good else 'FAIL ') + name + ('' if good else str(d)))
    print('%d checks, %d failed' % (len(checks) + 2, failed))
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()

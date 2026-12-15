#!/usr/bin/env python3
"""DLVA personality archetypes v3: new campaign-AI decision trees beyond the stock template.

Each archetype adds rules to the asc_* label that Ascendance_AI/build.py generates.
Rules are inserted at fixed anchors so the builder's safety rules (alliances,
protectorates, ceasefires, papal protection, peace when weak, opening
consolidation, war limits) always keep precedence. Nothing forces a war.
"""
import xml.etree.ElementTree as ET

ARCHETYPES = {
    'kingdom': 'Stock DLVA behaviour: expand into weak neighbours when strong enough.',
    'crusader': 'Prefers wars against Muslim and pagan neighbours, presses attacks on them, and turns on the excommunicated; reluctant to attack fellow Catholics.',
    'jihad': 'Prefers wars against Christian neighbours and presses attacks on them; reluctant to attack fellow Muslims.',
    'merchant': 'Seeks peace early, raids rather than besieges, conquers only with overwhelming strength and courts friendly powers.',
    'raider': 'Raids its most tempting neighbour, hits and withdraws, defends by counter-raiding.',
    'overlord': 'Offers much weaker neighbours protectorate status before conquering them, at war or at peace.',
    'client': 'Seeks a strong protector and alliance with its strongest neighbour; asks to become a protectorate when overwhelmed.',
    'opportunist': 'Strikes neighbours already fighting someone else, and sits still when they are not distracted.',
    'highland': 'Fortifies and holds; counterattacks only with a clear edge and otherwise raids.',
    'community': 'Defends its own lands, fights rebels nearby, and never starts wars against other powers.',
    'papal': 'Native papal template (unchanged).',
}

RELIGION_FOES = {'crusader': ('islam', 'pagan'), 'jihad': ('catholic', 'orthodox')}
RELIGION_KIN = {'crusader': 'catholic', 'jihad': 'islam'}

STOP = dict(invade='invade_none', invade_priority='0', can_force_invade='false')


def _entry(title, low=None, high=None, **attitude):
    out = [ET.Comment(' v3 archetype: ' + title + ' ')]
    e = ET.Element('decision_entry')
    if low:
        ET.SubElement(e, 'min_entry', {k: str(v) for k, v in low.items()})
    if high:
        ET.SubElement(e, 'max_entry', {k: str(v) for k, v in high.items()})
    ET.SubElement(e, 'faction_attitude', {k: str(v) for k, v in attitude.items()})
    out.append(e)
    return out


def _both(**kw):
    return kw, dict(kw)


def _anchor(parent, text):
    for i, child in enumerate(parent):
        if child.tag is ET.Comment and text in (child.text or ''):
            return i
    raise ValueError('Anchor missing in generated label: ' + text)


def _insert(parent, anchor_text, entries):
    i = _anchor(parent, anchor_text)
    for node in [n for group in entries for n in group]:
        parent.insert(i, node)
        i += 1


def apply(label, archetype, p):
    """Add archetype rules to one generated faction_ai_label element."""
    if archetype not in ARCHETYPES:
        raise ValueError('Unknown archetype: ' + str(archetype))
    if archetype in ('kingdom', 'papal'):
        return 0
    inv = label.find('invasion_decisions')
    dfn = label.find('defend_decisions')
    sr = float(p['strength_required'])
    ip = int(p['invasion_priority'])
    limit = str(p['max_existing_enemies'])
    war, peace, defence = [], [], []
    if archetype in RELIGION_FOES:
        for faith in RELIGION_FOES[archetype]:
            war.append(_entry('press holy war on a ' + faith + ' enemy',
                              dict(stance='AtWar', target_religion=faith, frontline_balance='1.2'),
                              dict(stance='AtWar', target_religion=faith),
                              invade='invade_immediate', invade_priority='850'))
            peace.append(_entry('prefer a ' + faith + ' neighbour as the next target',
                                dict(target_religion=faith, frontline_balance=round(max(1.2, sr - 0.2), 2),
                                     military_balance='1.0', free_strength_balance='1.0'),
                                dict(target_religion=faith, num_enemies=limit),
                                invade='invade_buildup', invade_priority=str(min(ip + 120, 1000))))
        if archetype == 'crusader':
            peace.append(_entry('turn on an excommunicated neighbour',
                                dict(enemy_excommunicated='true', frontline_balance=str(sr)),
                                dict(enemy_excommunicated='true', num_enemies=limit),
                                invade='invade_opportunistic', invade_priority=str(min(ip + 60, 1000))))
        kin = RELIGION_KIN[archetype]
        peace.append(_entry('reluctant to attack co-religionists (half of evaluations)',
                            dict(target_religion=kin), dict(target_religion=kin, rand='0.5'), **STOP))
    elif archetype == 'merchant':
        war.append(_entry('decisive attack only with overwhelming strength',
                          dict(stance='AtWar', frontline_balance='2.5', military_balance='1.5'), dict(stance='AtWar'),
                          invade='invade_immediate', invade_priority='750'))
        war.append(_entry('otherwise raid and blockade rather than besiege',
                          dict(stance='AtWar'), dict(stance='AtWar'),
                          invade='invade_raids', invade_priority='450', want_peace='true'))
        peace.append(_entry('court friendly powers', dict(faction_standing='0.0'), None,
                            want_ally='true', pts_alliance='100', **STOP))
        peace.append(_entry('conquest only with overwhelming strength',
                            None, dict(frontline_balance='2.5'), **STOP))
        defence.append(_entry('seek peace early in any war', *_both(stance='AtWar'),
                              defense='defend_normal', want_peace='true', **{'continue': 'true'}))
    elif archetype == 'raider':
        war.append(_entry('raid an enemy we can match', dict(stance='AtWar', frontline_balance='0.8'), dict(stance='AtWar'),
                          invade='invade_raids', invade_priority='700'))
        peace.append(_entry('raid the most tempting neighbour',
                            dict(most_desirable='true', frontline_balance='1.0', free_strength_balance='1.0'),
                            dict(most_desirable='true', num_enemies=limit),
                            invade='invade_raids', invade_priority=str(min(ip + 100, 1000))))
        defence.append(_entry('counter-raid instead of holding a line', dict(stance='AtWar', frontline_balance='0.7'),
                              dict(stance='AtWar'), defense='defend_raid'))
    elif archetype == 'overlord':
        war.append(_entry('offer protectorate to a crushed enemy while pressing the attack',
                          dict(stance='AtWar', frontline_balance='3.0', military_balance='3.0'), dict(stance='AtWar'),
                          invade='invade_immediate', invade_priority='800', want_offer_protect='true'))
        peace.append(_entry('offer protection to a much weaker neighbour before any conquest',
                            dict(frontline_balance='3.0', military_balance='3.0'), dict(rand='0.7'),
                            want_offer_protect='true', want_ally='true', **STOP))
    elif archetype == 'client':
        peace.append(_entry('court the strongest neighbour', *_both(strongest_neighbour='true'),
                            want_ally='true', pts_alliance='150', want_be_protect='true', **STOP))
        defence.append(_entry('ask for protection when overwhelmed',
                              dict(stance='AtWar'), dict(stance='AtWar', frontline_balance='0.6', military_balance='0.6'),
                              defense='defend_deep', want_peace='true', want_be_protect='true'))
    elif archetype == 'opportunist':
        peace.append(_entry('strike a neighbour already at war elsewhere',
                            dict(target_num_enemies='1', frontline_balance=round(max(1.1, sr - 0.3), 2),
                                 free_strength_balance='1.0'),
                            dict(num_enemies=limit),
                            invade='invade_buildup', invade_priority=str(min(ip + 150, 1000))))
        peace.append(_entry('wait while the neighbour is undistracted (most evaluations)',
                            None, dict(target_num_enemies='0', rand='0.75'), **STOP))
    elif archetype == 'highland':
        war.append(_entry('counterattack only with a clear edge',
                          dict(stance='AtWar', frontline_balance='1.5', military_balance='1.0'), dict(stance='AtWar'),
                          invade='invade_opportunistic', invade_priority='600'))
        war.append(_entry('otherwise raid', *_both(stance='AtWar'), invade='invade_raids', invade_priority='400'))
        defence.append(_entry('hold fortified lines in war', dict(stance='AtWar', frontline_balance='0.5'),
                              dict(stance='AtWar'), defense='defend_fortified'))
    elif archetype == 'community':
        war.append(_entry('raid only, no conquest campaigns', *_both(stance='AtWar'),
                          invade='invade_raids', invade_priority='350', want_peace='true'))
        peace.append(_entry('never start a war against another power', **STOP))
    if war:
        _insert(inv, 'Strong existing-war offensive.', war)
    if peace:
        _insert(inv, 'Directed expansion requires spare forces and production.', peace)
    if defence and archetype == 'client':
        # A client asks for protection before the generic peace-seeking emergency rules.
        pos = 0
        for node in [n for group in defence for n in group]:
            dfn.insert(pos, node)
            pos += 1
    elif defence:
        # After the builder's two emergency peace rules, before native defence logic.
        i = 0
        seen = 0
        for i, child in enumerate(dfn):
            if child.tag == 'decision_entry':
                seen += 1
                if seen == 2:
                    break
        pos = i + 1
        for node in [n for group in defence for n in group]:
            dfn.insert(pos, node)
            pos += 1
    return len(war) + len(peace) + len(defence)

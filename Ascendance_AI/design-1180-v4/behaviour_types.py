#!/usr/bin/env python3
"""DLVA campaign-AI behaviour types v4: 30 decision-tree types plus an M2EX betrayal tag each.

A type is a list of rule primitives added to the faction's asc_* label after
Ascendance_AI/build.py has written it. Insertion anchors keep the builder's
safety rules first: alliances, protectorates, ceasefires, papal protection,
peace when weak, opening consolidation and the war limit. Nothing forces a war.
"""
import xml.etree.ElementTree as ET

STOP = dict(invade='invade_none', invade_priority='0', can_force_invade='false')
CHRISTIAN = ('catholic', 'orthodox')
NON_CATHOLIC_FOES = ('islam', 'pagan')


def _e(title, low=None, high=None, **att):
    e = ET.Element('decision_entry')
    if low:
        ET.SubElement(e, 'min_entry', {k: str(v) for k, v in low.items()})
    if high:
        ET.SubElement(e, 'max_entry', {k: str(v) for k, v in high.items()})
    ET.SubElement(e, 'faction_attitude', {k: str(v) for k, v in att.items()})
    return [ET.Comment(' v4 type: ' + title + ' '), e]


def both(**kw):
    return kw, dict(kw)


def pri(p, bonus):
    return str(max(50, min(int(p['invasion_priority']) + bonus, 1000)))


def need(p, delta=0.0, floor=1.1):
    return round(max(floor, float(p['strength_required']) + delta), 2)


# ---- primitives: each returns (section, entries); section is war | peace | defend_first | defend
def holy_war(p, foes, press=850, prefer=120):
    out = []
    for f in foes:
        out.append(('war', _e('press war on a ' + f + ' enemy', dict(stance='AtWar', target_religion=f, frontline_balance='1.2'),
                              dict(stance='AtWar', target_religion=f), invade='invade_immediate', invade_priority=str(press))))
        out.append(('peace', _e('prefer a ' + f + ' neighbour as target',
                                dict(target_religion=f, frontline_balance=need(p, -0.2), military_balance='1.0', free_strength_balance='1.0'),
                                dict(target_religion=f, num_enemies=p['max_existing_enemies']),
                                invade='invade_buildup', invade_priority=pri(p, prefer))))
    return out


def spare_kin(p, faith, roll='0.5'):
    return [('peace', _e('reluctant to attack ' + faith + ' neighbours', dict(target_religion=faith),
                         dict(target_religion=faith, rand=roll), **STOP))]


def hunt_excommunicated(p):
    return [('peace', _e('turn on an excommunicated neighbour', dict(enemy_excommunicated='true', frontline_balance=need(p)),
                         dict(enemy_excommunicated='true', num_enemies=p['max_existing_enemies']),
                         invade='invade_opportunistic', invade_priority=pri(p, 60)))]


def overwhelm_only(p, ratio='2.5'):
    return [('war', _e('decisive attack only with overwhelming strength',
                       dict(stance='AtWar', frontline_balance=ratio, military_balance='1.5'), dict(stance='AtWar'),
                       invade='invade_immediate', invade_priority='750')),
            ('peace', _e('no conquest below overwhelming strength', None, dict(frontline_balance=ratio), **STOP))]


def raid_in_war(p, priority='450', peace=True, edge='0.0'):
    att = dict(invade='invade_raids', invade_priority=priority)
    if peace:
        att['want_peace'] = 'true'
    return [('war', _e('raid rather than besiege', dict(stance='AtWar', frontline_balance=edge), dict(stance='AtWar'), **att))]


def court_friends(p, standing='0.0', pts='100'):
    return [('peace', _e('court friendly powers', dict(faction_standing=standing), None, want_ally='true', pts_alliance=pts, **STOP))]


def court_faith(p, faith, pts='120'):
    return [('peace', _e('league with ' + faith + ' neighbours', dict(target_religion=faith, faction_standing='-0.2'),
                         dict(target_religion=faith), want_ally='true', pts_alliance=pts, **STOP))]


def early_peace(p):
    return [('defend', _e('seek peace early in any war', *both(stance='AtWar'), defense='defend_normal', want_peace='true',
                          **{'continue': 'true'}))]


def raid_desirable(p, ratio='1.0', bonus=100):
    return [('peace', _e('raid the most tempting neighbour', dict(most_desirable='true', frontline_balance=ratio, free_strength_balance='1.0'),
                         dict(most_desirable='true', num_enemies=p['max_existing_enemies']),
                         invade='invade_raids', invade_priority=pri(p, bonus)))]


def conquer_desirable(p, ratio=None, bonus=150, mode='invade_buildup'):
    r = ratio or need(p, -0.2)
    return [('peace', _e('march on the most desirable target', dict(most_desirable='true', frontline_balance=r, free_strength_balance='1.0'),
                         dict(most_desirable='true', num_enemies=p['max_existing_enemies']),
                         invade=mode, invade_priority=pri(p, bonus)))]


def raid_matched(p, priority='700'):
    return [('war', _e('raid an enemy we can match', dict(stance='AtWar', frontline_balance='0.8'), dict(stance='AtWar'),
                       invade='invade_raids', invade_priority=priority))]


def counter_raid(p):
    return [('defend', _e('counter-raid instead of holding a line', dict(stance='AtWar', frontline_balance='0.7'), dict(stance='AtWar'),
                          defense='defend_raid'))]


def hammer(p, edge='1.5', priority='850'):
    return [('war', _e('all-out offensive once ahead', dict(stance='AtWar', frontline_balance=edge, military_balance='1.0'),
                       dict(stance='AtWar'), invade='invade_immediate', invade_priority=priority))]


def offer_protect(p, roll='0.7', war=True):
    out = [('peace', _e('offer protection to a much weaker neighbour first', dict(frontline_balance='3.0', military_balance='3.0'),
                        dict(rand=roll), want_offer_protect='true', want_ally='true', **STOP))]
    if war:
        out.insert(0, ('war', _e('offer protectorate to a crushed enemy', dict(stance='AtWar', frontline_balance='3.0', military_balance='3.0'),
                                 dict(stance='AtWar'), invade='invade_immediate', invade_priority='800', want_offer_protect='true')))
    return out


def seek_protector(p, roll=None):
    high = dict(strongest_neighbour='true')
    if roll:
        high['rand'] = roll
    return [('peace', _e('court the strongest neighbour as protector', dict(strongest_neighbour='true'), high,
                         want_ally='true', pts_alliance='150', want_be_protect='true', **STOP))]


def protection_when_overwhelmed(p):
    return [('defend_first', _e('ask for protection when overwhelmed', dict(stance='AtWar'),
                                dict(stance='AtWar', frontline_balance='0.6', military_balance='0.6'),
                                defense='defend_deep', want_peace='true', want_be_protect='true'))]


def strike_distracted(p, bonus=150, delta=-0.3):
    return [('peace', _e('strike a neighbour already at war elsewhere',
                         dict(target_num_enemies='1', frontline_balance=need(p, delta), free_strength_balance='1.0'),
                         dict(num_enemies=p['max_existing_enemies']), invade='invade_buildup', invade_priority=pri(p, bonus)))]


def wait_undistracted(p, roll='0.75'):
    return [('peace', _e('wait while the neighbour is undistracted', None, dict(target_num_enemies='0', rand=roll), **STOP))]


def strike_overlord_when_busy(p):
    return [('peace', _e('rise against the strongest neighbour when it is busy elsewhere',
                         dict(strongest_neighbour='true', target_num_enemies='1', frontline_balance='0.9', free_strength_balance='1.0'),
                         dict(strongest_neighbour='true', num_enemies='0'), invade='invade_opportunistic', invade_priority=pri(p, 200)))]


def fortify(p, edge='0.5'):
    return [('defend', _e('hold fortified lines in war', dict(stance='AtWar', frontline_balance=edge), dict(stance='AtWar'),
                          defense='defend_fortified'))]


def counterattack(p, edge='1.5'):
    return [('war', _e('counterattack only with a clear edge', dict(stance='AtWar', frontline_balance=edge, military_balance='1.0'),
                       dict(stance='AtWar'), invade='invade_opportunistic', invade_priority='600'))]


def no_elective_war(p):
    return [('peace', _e('never start a war against another power', **STOP))]


def deep_defence(p):
    return [('defend', _e('defend in depth when threatened', dict(stance='AtWar'), dict(stance='AtWar', frontline_balance='1.0'),
                          defense='defend_deep'))]


def alliance_against_strongest(p):
    return [('peace', _e('build a coalition against the strongest neighbour', *both(strongest_neighbour='true'),
                         alliance_against='8', **STOP))]


def patient(p, roll='0.5'):
    return [('peace', _e('patient: no new war in some evaluations', None, dict(rand=roll), **STOP))]


# ---- the 30 types: (description, betrayal tag for M2EX set_ai_personality, primitives)
TYPES = {
    'papal_arbiter': ('Native papal template: protects Catholics, works through allies and excommunication.', 'steadfast', []),
    'crusader_state': ('Embattled crusader principality: holds castles, presses wars on Muslims, leans on Christian allies, asks for protection when overwhelmed.', 'loyal',
                       lambda p: holy_war(p, ('islam',), prefer=60) + spare_kin(p, 'catholic', '0.8') + court_faith(p, 'catholic') + fortify(p) + protection_when_overwhelmed(p)),
    'reconquista_crown': ('Expanding crusading crown: prefers Muslim and pagan targets, turns on the excommunicated, half the time spares Catholics.', 'neutral',
                          lambda p: holy_war(p, NON_CATHOLIC_FOES) + hunt_excommunicated(p) + spare_kin(p, 'catholic')),
    'baltic_crusader': ('Northern crusader or military order: wars on pagans across the Baltic, pressures Orthodox neighbours, rarely attacks Catholics.', 'neutral',
                        lambda p: holy_war(p, ('pagan',), prefer=150) + holy_war(p, ('orthodox',), press=700, prefer=40) + spare_kin(p, 'catholic', '0.7')),
    'jihad_sultanate': ('Unifying jihad sultanate: marches on its most desirable target (its rivals are the Zengids and Jerusalem), prefers wars on Christians and goes all-out once ahead.', 'opportunist',
                        lambda p: holy_war(p, CHRISTIAN) + conquer_desirable(p, bonus=120) + hammer(p, '1.6', '820')),
    'reformist_caliphate': ('Reforming caliphate: the strongest preference for war on Christians and the hardest-pressed holy wars of any type.', 'neutral',
                            lambda p: holy_war(p, CHRISTIAN, press=880, prefer=140) + hammer(p)),
    'prestige_caliphate': ('Seat of the caliphate: prestige and diplomacy, courts every Muslim power, fights only to defend.', 'steadfast',
                           lambda p: court_faith(p, 'islam', '150') + court_friends(p, '-0.1') + no_elective_war(p) + deep_defence(p)),
    'maritime_republic': ('Sea republic: raids and blockades rather than besieges, conquers only at 2.5x strength, quick to make peace, courts friends.', 'opportunist',
                          lambda p: overwhelm_only(p) + raid_in_war(p) + court_friends(p) + early_peace(p)),
    'trade_republic': ('Land trading republic or county: conquers only at 2.2x strength, raids enemies, seeks peace early, courts friendly powers, holds fortified lines.', 'neutral',
                       lambda p: overwhelm_only(p, '2.2') + raid_in_war(p, '420') + court_friends(p, '0.1', '120') + early_peace(p) + fortify(p, '0.8')),
    'communal_league': ('League of communes: builds coalitions against its strongest neighbour, leagues with Catholics, conquers only at 2.2x strength.', 'loyal',
                        lambda p: alliance_against_strongest(p) + court_faith(p, 'catholic', '140') + overwhelm_only(p, '2.2') + fortify(p)),
    'expanding_commune': ('Ambitious city commune: subdues weak neighbours nearby when strong, otherwise trades.', 'opportunist',
                          lambda p: conquer_desirable(p, bonus=100) + raid_in_war(p, '500', peace=False, edge='0.0') + court_friends(p, '0.2')),
    'steppe_raider': ('Nomad raiders: raid the most tempting neighbour, hit enemies they can match, counter-raid when attacked.', 'treacherous',
                      lambda p: raid_matched(p) + raid_desirable(p) + counter_raid(p)),
    'steppe_horde': ('Conquering horde: all-out offensives at only 1.2x strength, marches straight on the most desirable lands, counter-raids.', 'treacherous',
                     lambda p: hammer(p, '1.2', '900') + conquer_desirable(p, ratio='1.1', bonus=200, mode='invade_immediate') + counter_raid(p)),
    'frontier_sultanate': ('Turkic frontier power: prefers wars on Christians, raids enemies it can match, strikes neighbours distracted elsewhere.', 'opportunist',
                           lambda p: holy_war(p, CHRISTIAN, press=800, prefer=100) + raid_matched(p, '650') + strike_distracted(p, 100)),
    'imperial_overlord': ('Overlord empire: offers protection to small neighbours before conquest and to crushed enemies, all-out offensives at 1.8x.', 'steadfast',
                          lambda p: offer_protect(p) + hammer(p, '1.8', '820')),
    'embattled_empire': ('Great empire in crisis: defends in depth, prefers vassals to conquests, seeks peace early and often skips chances for new wars.', 'neutral',
                         lambda p: offer_protect(p, '0.8', war=True) + deep_defence(p) + early_peace(p) + patient(p, '0.4')),
    'ascendant_monarchy': ('Patient, rising crown: strikes rivals that are distracted elsewhere, offers protection to small neighbours, often skips other chances for war.', 'opportunist',
                           lambda p: strike_distracted(p, 180) + offer_protect(p, '0.5', war=False) + patient(p, '0.4')),
    'dynastic_empire': ('Composite dynastic realm: defends a scattered inheritance in depth, offers protection to small neighbours, all-out offensives only at 2x strength.', 'steadfast',
                        lambda p: offer_protect(p, '0.6') + deep_defence(p) + hammer(p, '2.0', '800')),
    'client_survivor': ('Small realm between giants: courts its strongest neighbour, asks for protection when overwhelmed.', 'loyal',
                        lambda p: seek_protector(p) + protection_when_overwhelmed(p) + fortify(p)),
    'restive_vassal': ('Unwilling vassal: bides its time and rises against the overlord when it is busy elsewhere.', 'treacherous',
                       lambda p: strike_overlord_when_busy(p) + fortify(p) + counterattack(p)),
    'imperial_fief': ('Loyal great fief: courts its strongest neighbour as protector, reluctant to attack Catholics, raids only weak tempting targets.', 'loyal',
                      lambda p: seek_protector(p, '0.6') + spare_kin(p, 'catholic', '0.6') + raid_desirable(p, '1.5', 60)),
    'successor_remnant': ('Remnant of a broken dynasty: leagues with Muslim kin, looks for a protector, never starts wars, holds fortified lines.', 'loyal',
                          lambda p: court_faith(p, 'islam', '120') + seek_protector(p, '0.5') + protection_when_overwhelmed(p) + no_elective_war(p) + fortify(p)),
    'opportunist': ('Opportunist: strikes neighbours already at war elsewhere, sits still otherwise.', 'opportunist',
                    lambda p: strike_distracted(p) + wait_undistracted(p)),
    'golden_age_kingdom': ('Rising kingdom in its golden age: prefers wars on Muslim neighbours, leagues with the Orthodox, all-out offensives at 1.4x.', 'neutral',
                           lambda p: holy_war(p, ('islam',), prefer=140) + court_faith(p, 'orthodox', '130') + hammer(p, '1.4', '850')),
    'norman_sea_power': ('Norman-style power: rich and bold, strikes neighbours distracted elsewhere, takes desirable targets, all-out offensives once ahead.', 'opportunist',
                         lambda p: strike_distracted(p, 170, -0.2) + conquer_desirable(p, bonus=80) + hammer(p, '1.6', '820')),
    'highland_defender': ('Highland or hill people: fortified defence, counterattacks only with a clear edge, otherwise raids.', 'steadfast',
                          lambda p: counterattack(p) + raid_in_war(p, '400', peace=False) + fortify(p)),
    'inward_realm': ('Realm absorbed in civil strife or isolation: avoids foreign wars, defends, makes peace readily.', 'neutral',
                     lambda p: no_elective_war(p) + early_peace(p) + fortify(p, '0.7')),
    'divided_realm': ('Fragmented realm of rival princes: usually refuses to fight Catholics or Orthodox, prefers wars on pagans.', 'neutral',
                      lambda p: holy_war(p, ('pagan',), press=750, prefer=100) + spare_kin(p, 'catholic', '0.8') + spare_kin(p, 'orthodox', '0.8')),
    'tribute_state': ('Mesoamerican tribute power: raids tempting neighbours and enemies it can match, conquers only at 2x strength.', 'opportunist',
                      lambda p: raid_desirable(p, '1.2', 120) + raid_matched(p, '650') + overwhelm_only(p, '2.0')),
    'community': ('Local community or chiefdom: defends its land, takes nearby rebel land, never starts wars on other powers, raids only.', 'neutral',
                  lambda p: raid_in_war(p, '350') + no_elective_war(p)),
}
BETRAYAL_TAGS = ('loyal', 'steadfast', 'neutral', 'opportunist', 'treacherous')
assert len(TYPES) == 30


def _anchor(parent, text):
    for i, child in enumerate(parent):
        if child.tag is ET.Comment and text in (child.text or ''):
            return i
    raise ValueError('Anchor missing: ' + text)


def apply(label, type_name, p):
    desc, tag, prims = TYPES[type_name]
    assert tag in BETRAYAL_TAGS
    if not prims:
        return 0
    parts = {'war': [], 'peace': [], 'defend_first': [], 'defend': []}
    for section, nodes in prims(p):
        parts[section].extend(nodes)
    inv, dfn = label.find('invasion_decisions'), label.find('defend_decisions')
    for section, parent, where in (('war', inv, 'Strong existing-war offensive.'),
                                   ('peace', inv, 'Directed expansion requires spare forces and production.')):
        i = _anchor(parent, where)
        for n in parts[section]:
            parent.insert(i, n); i += 1
    if parts['defend']:
        # After the builder's two emergency peace rules (the first two decision entries).
        seen, pos = 0, len(dfn)
        for i, child in enumerate(dfn):
            if child.tag == 'decision_entry':
                seen += 1
                if seen == 2:
                    pos = i + 1
                    break
        for n in parts['defend']:
            dfn.insert(pos, n); pos += 1
    for i, n in enumerate(parts['defend_first']):
        dfn.insert(i, n)
    return sum(len(v) for v in parts.values()) // 2

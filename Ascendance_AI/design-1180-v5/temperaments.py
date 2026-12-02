#!/usr/bin/env python3
"""DLVA AI v5 reign temperaments: the ruler's character re-rolls the faction's personality.

A faction keeps its v4 behaviour type (the decision tree in its asc_* label: what its
state is). Each ruler adds a temperament (how this reign plays it). On succession the
M2EX script module scores the new leader's attributes against every temperament,
adds the base type's affinities and a small deterministic roll, and takes away points
for temperaments, persona pairs and full personalities that other living factions
already hold, so the world never fills up with one personality.

A temperament sets, at run time:
  econ / mil   building and troop production personas (descr_strat's 8 x 7 words)
  shift        betrayal disposition shift on loyal..treacherous, from the base tag
  invade       multiplier on every invasion priority the long-term goal director computes
  holy         added priority against factions of another religion
  vengeance    added priority against the last faction this one fought
  distracted   added priority against factions already fighting two or more wars
  peace        0 never asks, 1 asks when fighting 2+ wars, 2 asks whenever at war
  alliance     1 wants alliances with partners and co-religionist neighbours, -1 refuses all
  protection   wants protection from its partners
  defend       defensive posture override (-1 keep, 3 frontline, 4 fortified, 5 in depth)
  raid         turns weak at-war targets into raids instead of sieges
  regions      which region type the AI should want more of (military/financial/cultural/growth/balanced)
  agents       multipliers on agent production biases
  w            weights on leader attributes (0-10 scale; chivalry is signed, dread = -chivalry)
"""

ATTRS = ('command', 'chivalry', 'dread', 'piety', 'authority', 'management', 'disloyal', 'young', 'old', 'sea', 'weak')
RANKS = ['loyal', 'steadfast', 'neutral', 'opportunist', 'treacherous']

T = {}


def t(key, name, desc, econ, mil, extra_mil, shift=0, invade=1.0, holy=0, vengeance=0, distracted=0, peace=0,
      alliance=0, protection=False, defend=-1, raid=False, regions='balanced', agents=None, **w):
    for k in w:
        assert k in ATTRS, k
    T[key] = dict(key=key, name=name, desc=desc, econ=econ, mil=mil, extra_mil=extra_mil, shift=shift, invade=invade,
                  holy=holy, vengeance=vengeance, distracted=distracted, peace=peace, alliance=alliance,
                  protection=protection, defend=defend, raid=raid, regions=regions, agents=agents or {}, w=w)


t('conqueror', 'Conqueror', 'A great captain with his realm in hand: wants land and takes it.',
  ['balanced', 'craftsman', 'bureaucrat'], ['napoleon', 'caesar', 'genghis'], ['heinrich', 'subotai'],
  shift=1, invade=1.3, vengeance=60, regions='military', agents={'diplomat': 0.8}, command=1.0, authority=0.6)
t('tyrant', 'Tyrant', 'Rules by fear: wars without pause, breaks treaties, kills rivals.',
  ['fortified', 'bureaucrat'], ['stalin', 'genghis'], ['vlad'],
  shift=2, invade=1.2, vengeance=120, peace=0, alliance=-1, defend=3, regions='military',
  agents={'assassin': 2.0, 'spy': 1.4, 'diplomat': 0.6}, dread=1.2, authority=0.4)
t('chivalric', 'Chivalric king', 'Bound by honour: keeps faith with allies and fights fair wars.',
  ['balanced', 'comfortable'], ['henry', 'caesar'], ['richard', 'robert'],
  shift=-1, invade=1.05, peace=1, alliance=1, regions='balanced', chivalry=1.0, command=0.5)
t('zealot', 'Zealot', 'Holy war above all: marches on unbelievers and heretics.',
  ['religious'], ['napoleon', 'henry', 'genghis'], ['saladin', 'alfonso'],
  shift=0, invade=1.1, holy=220, regions='military', agents={'priest': 1.8}, piety=1.0, command=0.6)
t('devout', 'Devout', 'A pious ruler who builds churches and avoids Christian bloodshed.',
  ['religious', 'comfortable'], ['smith', 'mao'], [],
  shift=-1, invade=0.75, holy=60, peace=1, alliance=1, regions='cultural', agents={'priest': 2.0, 'assassin': 0.5},
  piety=1.0, command=-0.4)
t('statesman', 'Statesman', 'Works through diplomacy, marriages and alliances; fights last.',
  ['bureaucrat', 'balanced'], ['smith', 'caesar'], [],
  shift=-1, invade=0.85, peace=2, alliance=1, regions='balanced', agents={'diplomat': 2.2, 'spy': 1.2},
  authority=0.8, management=0.4, command=-0.3)
t('merchant_prince', 'Merchant prince', 'Counts coin before glory: trade, markets and peace.',
  ['trader', 'sailor'], ['smith', 'mao'], ['doge'],
  shift=0, invade=0.7, peace=2, regions='financial', agents={'merchant': 2.4, 'diplomat': 1.3}, management=1.0, command=-0.5)
t('builder', 'Builder', 'Raises towns, roads and farms: grows the realm from within.',
  ['craftsman', 'comfortable', 'bureaucrat'], ['smith', 'caesar'], [],
  shift=-1, invade=0.8, peace=1, regions='growth', management=0.8, piety=0.2, command=-0.3)
t('cautious', 'Cautious', 'An old or wary ruler: fortifies, defends in depth, risks nothing.',
  ['fortified', 'balanced'], ['mao', 'smith'], [],
  shift=-1, invade=0.65, peace=1, defend=5, regions='military', old=1.0, command=-0.4)
t('schemer', 'Schemer', 'Plots and waits: spies, assassins and knives in distracted backs.',
  ['bureaucrat', 'trader'], ['mao', 'napoleon'], ['roger'],
  shift=2, invade=0.95, distracted=180, regions='financial', agents={'spy': 2.0, 'assassin': 1.8},
  disloyal=1.0, authority=0.3, chivalry=-0.3)
t('hothead', 'Young hothead', 'Young and restless: raids, rash wars and quick glory.',
  ['balanced', 'sailor'], ['genghis', 'napoleon'], ['knud'],
  shift=1, invade=1.25, distracted=60, raid=True, regions='military', young=1.0, command=0.5)
t('avenger', 'Avenger', 'Took the throne with a grudge: hunts the realm that wronged it.',
  ['fortified', 'craftsman'], ['stalin', 'napoleon'], ['arslan'],
  shift=0, invade=1.05, vengeance=320, regions='military', dread=0.4, command=0.6)
t('seafarer', 'Seafarer', 'Looks to the sea: fleets, ports and landings on distant shores.',
  ['sailor', 'trader'], ['napoleon', 'caesar'], ['doge', 'roger'],
  shift=1, invade=1.1, regions='financial', agents={'admiral': 2.5, 'merchant': 1.3}, sea=1.0, management=0.3, command=0.3)
t('reformer', 'Reformer', 'An administrator king: law, coin and order before adventure.',
  ['bureaucrat', 'craftsman'], ['caesar', 'smith'], ['tzar'],
  shift=-1, invade=0.9, peace=1, regions='balanced', agents={'diplomat': 1.3, 'merchant': 1.3},
  authority=0.6, management=0.6)
t('weakling', 'Weak ruler', 'A feeble or child ruler: seeks a protector and peace at any price.',
  ['comfortable', 'balanced'], ['mao', 'smith'], [],
  shift=-2, invade=0.55, peace=2, alliance=1, protection=True, defend=4, regions='growth', weak=1.0)
t('glory_seeker', 'Glory seeker', 'Lives for renown: crusades, jihads and great battles abroad.',
  ['religious', 'balanced'], ['henry', 'genghis'], ['richard', 'saladin', 'tahar'],
  shift=1, invade=1.15, holy=140, regions='military', chivalry=0.6, piety=0.5, command=0.5)

G = {
    'crusading': (['papal_arbiter', 'crusader_state', 'reconquista_crown', 'baltic_crusader', 'golden_age_kingdom'],
                  {'zealot': 0.6, 'glory_seeker': 0.6, 'chivalric': 0.3, 'merchant_prince': -0.2}),
    'jihad': (['jihad_sultanate', 'reformist_caliphate', 'frontier_sultanate'],
              {'zealot': 0.6, 'glory_seeker': 0.4, 'conqueror': 0.3}),
    'prestige': (['prestige_caliphate', 'papal_arbiter'], {'devout': 0.5, 'statesman': 0.5, 'hothead': -0.4}),
    'sea': (['maritime_republic', 'trade_republic', 'norman_sea_power'],
            {'merchant_prince': 0.6, 'seafarer': 0.6, 'schemer': 0.3, 'zealot': -0.3}),
    'commune': (['communal_league', 'expanding_commune'], {'merchant_prince': 0.4, 'statesman': 0.4, 'builder': 0.3}),
    'steppe': (['steppe_raider', 'steppe_horde', 'tribute_state'],
               {'hothead': 0.5, 'conqueror': 0.4, 'tyrant': 0.4, 'merchant_prince': -0.5, 'builder': -0.3,
                'devout': -0.3, 'seafarer': -0.6}),
    'imperial': (['imperial_overlord', 'embattled_empire', 'dynastic_empire', 'ascendant_monarchy'],
                 {'statesman': 0.4, 'reformer': 0.4, 'conqueror': 0.3}),
    'small': (['client_survivor', 'imperial_fief', 'successor_remnant', 'community', 'highland_defender',
               'inward_realm', 'divided_realm'], {'cautious': 0.4, 'weakling': 0.3, 'conqueror': -0.3}),
    'restive': (['restive_vassal', 'opportunist'], {'schemer': 0.6, 'hothead': 0.3}),
    'grudge': (['successor_remnant', 'highland_defender'], {'avenger': 0.4}),
}


def affinities():
    out = {}
    for types, bonus in G.values():
        for ty in types:
            d = out.setdefault(ty, {})
            for k, v in bonus.items():
                assert k in T, k
                d[k] = round(d.get(k, 0) + v, 2)
    return out


# Variety rules, shared by the script and the simulation.
CAPS = dict(per_temperament_div=16, per_temperament_extra=1, per_full=2, per_pair=4, soft=0.25, noise=1.2)

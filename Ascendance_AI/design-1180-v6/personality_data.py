#!/usr/bin/env python3
"""DLVA AI v6 personality layers. Every layer is a vector over the same knobs; the
script adds them up (weights in COMPOSE) and turns the sum into engine settings.

Layers, from slowest to fastest:
  base type    v4 decision tree in the faction's asc_* label (30, fixed per faction)
  era          world-wide winds, rolled at campaign start and every ERA_TURNS turns (12)
  ambition     national aim rolled per faction at campaign start, may shift on big events (36)
  temperament  the ruler's character, picked at each succession from his attributes and traits (44)
  quirks       every trait the ruler actually holds (TRAITS), plus Hates*/Fears* towards named realms
  mood         drift during a reign from battles, conquests, losses, excommunication and treasury (MOODS)

Knobs:
  aggr  invasion appetite        holy  war on other faiths      venge grudges (last foe, hated realms)
  oppo  strike the distracted    peace seek ceasefires          diplo seek alliances
  depend seek protection         defend defensive posture        raid  raids over sieges
  treach betrayal disposition    piety/trade/craft/comfort/bureau/naval/fort  building persona pull
  cav/elite/mass troop persona pull                             spy/assn/dipl/merc/prie/admi  agent focus
  mil/fin/cult/grow  region-type focus
"""

KNOBS = ['aggr', 'holy', 'venge', 'oppo', 'peace', 'diplo', 'depend', 'defend', 'raid', 'treach',
         'piety', 'trade', 'craft', 'comfort', 'bureau', 'naval', 'fort', 'cav', 'elite', 'mass',
         'spy', 'assn', 'dipl', 'merc', 'prie', 'admi', 'mil', 'fin', 'cult', 'grow']
LEADER = ['command', 'chivalry', 'dread', 'piety', 'authority', 'management', 'disloyal', 'young', 'old', 'weak', 'sea']

COMPOSE = dict(base=0.6, era=0.5, ambition=0.9, temperament=1.0, quirks=0.25, mood=0.8)
ERA_TURNS = 60

# ------------------------------------------------------------------ base types (v4)
BASE = {
    'papal_arbiter': dict(diplo=1, piety=1.2, prie=1.5, holy=0.4, peace=0.5),
    'crusader_state': dict(holy=1.2, defend=1, fort=1, elite=0.8, depend=0.5),
    'reconquista_crown': dict(holy=1.0, aggr=0.5, elite=0.6, piety=0.5, mil=0.5),
    'baltic_crusader': dict(holy=1.0, aggr=0.4, fort=0.6, elite=0.6),
    'jihad_sultanate': dict(holy=1.1, aggr=0.7, cav=0.8, mil=0.6),
    'reformist_caliphate': dict(holy=1.3, aggr=0.5, piety=0.8, prie=0.8),
    'prestige_caliphate': dict(diplo=1.0, peace=0.6, piety=0.8, bureau=0.6),
    'maritime_republic': dict(trade=1.3, naval=1.3, raid=0.6, merc=1.2, admi=1.2, fin=1.0, peace=0.4),
    'trade_republic': dict(trade=1.3, peace=0.7, merc=1.3, fin=1.0, raid=0.3),
    'communal_league': dict(diplo=0.9, trade=0.8, mass=0.6, defend=0.5, fin=0.5),
    'expanding_commune': dict(aggr=0.4, trade=0.8, oppo=0.5, mass=0.5, fin=0.5),
    'steppe_raider': dict(raid=1.3, cav=1.4, aggr=0.6, treach=0.8, peace=-0.4),
    'steppe_horde': dict(aggr=1.4, cav=1.4, treach=0.6, mil=1.0, peace=-0.6),
    'frontier_sultanate': dict(holy=0.7, raid=0.8, cav=1.0, oppo=0.5),
    'imperial_overlord': dict(aggr=0.4, bureau=1.0, elite=0.6, dipl=0.8, diplo=0.4),
    'embattled_empire': dict(defend=1.0, peace=0.7, bureau=0.8, fort=0.6, diplo=0.5),
    'ascendant_monarchy': dict(oppo=0.9, aggr=0.4, bureau=0.5, elite=0.5),
    'dynastic_empire': dict(defend=0.7, diplo=0.6, bureau=0.7, elite=0.5),
    'client_survivor': dict(depend=1.2, peace=0.9, defend=0.8, aggr=-0.6),
    'restive_vassal': dict(oppo=1.0, treach=1.0, spy=0.6),
    'imperial_fief': dict(depend=0.9, diplo=0.6, peace=0.5, elite=0.4),
    'successor_remnant': dict(depend=0.8, venge=0.6, defend=0.8, aggr=-0.4),
    'opportunist': dict(oppo=1.3, treach=0.6, spy=0.5),
    'golden_age_kingdom': dict(aggr=0.5, holy=0.5, craft=0.7, grow=0.6),
    'norman_sea_power': dict(oppo=0.8, naval=1.0, trade=0.6, elite=0.6, admi=0.8),
    'highland_defender': dict(defend=1.3, fort=1.0, mass=0.6, aggr=-0.4),
    'inward_realm': dict(peace=1.0, defend=0.7, aggr=-0.8, grow=0.6),
    'divided_realm': dict(peace=0.6, defend=0.5, treach=0.4, aggr=-0.4),
    'tribute_state': dict(raid=1.0, aggr=0.6, mass=0.8, prie=0.6),
    'community': dict(defend=1.0, peace=1.0, aggr=-0.9, mass=0.8),
}

# ------------------------------------------------------------------ eras: (key, name, line, filter, vec)
# filter: '' all, 'rel:catholic', 'rel:islam', 'rel:orthodox', 'type:<group>'
ERAS = [
    ('crusade', 'An Age of Crusade', 'The call to the cross rings through Christendom.', 'rel:catholic', dict(holy=1.2, aggr=0.3, elite=0.4)),
    ('jihad', 'An Age of Jihad', 'Preachers rouse the faithful against the Franks.', 'rel:islam', dict(holy=1.2, aggr=0.3, cav=0.3)),
    ('schism', 'A Bitter Schism', 'Rome and Constantinople trade anathemas.', 'rel:orthodox', dict(holy=0.8, venge=0.5)),
    ('merchants', 'An Age of Merchants', 'Fairs and banks make princes rich; war is bad for business.', '', dict(trade=0.8, peace=0.5, merc=0.6, fin=0.5)),
    ('iron', 'An Age of Iron', 'Every crown smells weakness in its neighbours.', '', dict(aggr=0.8, oppo=0.5, peace=-0.5, mil=0.5)),
    ('kings', 'An Age of Kings', 'Courts grow, laws are written, marriages bind realms.', '', dict(bureau=0.6, diplo=0.6, dipl=0.5)),
    ('peace', 'A Long Peace', 'Exhausted realms hang up their swords.', '', dict(peace=1.0, aggr=-0.6, grow=0.6, comfort=0.5)),
    ('steppe', 'Winds from the Steppe', 'The horse peoples stir beyond the rivers.', 'type:steppe', dict(aggr=1.2, raid=0.6, cav=0.5)),
    ('fear', 'Years of Fear', 'Famine and pestilence: lords look to their walls.', '', dict(defend=0.9, aggr=-0.5, fort=0.6, piety=0.4)),
    ('sea', 'An Age of Sail', 'Ships and harbours decide the fate of kingdoms.', '', dict(naval=0.9, admi=0.7, trade=0.3)),
    ('faith', 'An Age of Faith', 'Cathedrals rise and the clergy hold sway.', '', dict(piety=1.0, prie=0.8, cult=0.6)),
    ('treachery', 'An Age of Treachery', 'Oaths are cheap and daggers are busy.', '', dict(treach=0.8, spy=0.6, assn=0.6, oppo=0.4)),
]
TYPE_GROUPS = {
    'steppe': ['steppe_raider', 'steppe_horde', 'tribute_state', 'frontier_sultanate'],
    'crusading': ['papal_arbiter', 'crusader_state', 'reconquista_crown', 'baltic_crusader', 'golden_age_kingdom'],
    'jihad': ['jihad_sultanate', 'reformist_caliphate', 'frontier_sultanate'],
    'sea': ['maritime_republic', 'trade_republic', 'norman_sea_power'],
    'commune': ['communal_league', 'expanding_commune'],
    'imperial': ['imperial_overlord', 'embattled_empire', 'dynastic_empire', 'ascendant_monarchy'],
    'small': ['client_survivor', 'imperial_fief', 'successor_remnant', 'community', 'highland_defender', 'inward_realm', 'divided_realm'],
    'restive': ['restive_vassal', 'opportunist'],
}

# ------------------------------------------------------------------ ambitions: key -> (name, target kind, affinity groups, vec)
# target kind: '' none, 'rival' a profile rival (else a neighbour), 'partner' a profile partner (else a co-religionist neighbour)
AMBITIONS = {
    'hegemony': ('Hegemony over its region', '', {'imperial': 0.6, 'steppe': 0.3}, dict(aggr=1.0, elite=0.4, mil=0.6, bureau=0.3)),
    'unification': ('Unite its people under one crown', 'rival', {'small': 0.3, 'commune': 0.3}, dict(aggr=0.8, venge=0.4, mil=0.4)),
    'holy_war': ('Holy war against the unbeliever', '', {'crusading': 0.8, 'jihad': 0.8}, dict(holy=1.6, aggr=0.4, piety=0.5)),
    'reconquest': ('Recover lost lands', 'rival', {'crusading': 0.3, 'small': 0.3}, dict(venge=1.2, aggr=0.6, fort=0.3)),
    'conquest_of_rival': ('Conquer its great rival', 'rival', {'imperial': 0.3, 'restive': 0.3}, dict(venge=1.5, aggr=0.7, mil=0.5)),
    'trade_empire': ('A trading empire', '', {'sea': 0.9, 'commune': 0.6}, dict(trade=1.4, merc=1.0, peace=0.6, fin=0.8)),
    'naval_dominion': ('Mastery of the sea', '', {'sea': 0.8}, dict(naval=1.5, admi=1.2, raid=0.4, aggr=0.3)),
    'consolidation': ('Consolidate and build', '', {'imperial': 0.3, 'small': 0.2}, dict(grow=1.0, craft=0.8, peace=0.6, aggr=-0.4)),
    'isolation': ('Keep to itself', '', {'small': 0.5}, dict(peace=1.2, defend=0.8, aggr=-0.9, diplo=-0.3)),
    'survival': ('Survive at any cost', '', {'small': 0.6}, dict(depend=1.2, peace=1.0, defend=1.0, aggr=-0.8)),
    'revanche': ('Revenge for past humiliation', 'rival', {'restive': 0.3}, dict(venge=1.4, aggr=0.5, treach=0.3)),
    'vassalage': ('Shelter under a great patron', 'partner', {'small': 0.5}, dict(depend=1.5, diplo=0.8, peace=0.6, aggr=-0.6)),
    'great_alliance': ('Bind a great alliance', 'partner', {'imperial': 0.2, 'commune': 0.4}, dict(diplo=1.5, dipl=1.0, peace=0.4, treach=-0.6)),
    'frontier': ('Push the frontier outward', '', {'steppe': 0.5, 'crusading': 0.3, 'jihad': 0.3}, dict(aggr=0.9, raid=0.6, cav=0.5, mil=0.4)),
    'plunder': ('Wealth through plunder', '', {'steppe': 0.8}, dict(raid=1.5, aggr=0.5, treach=0.5, peace=-0.5)),
    'prestige': ('Glory and prestige', '', {'imperial': 0.3, 'crusading': 0.2}, dict(elite=1.0, aggr=0.4, cult=0.6, comfort=0.4)),
    'faith_beacon': ('A beacon of the faith', '', {'crusading': 0.3, 'jihad': 0.3}, dict(piety=1.4, prie=1.2, cult=0.8, holy=0.4, peace=0.3)),
    'learning': ('A realm of learning and law', '', {'imperial': 0.3, 'commune': 0.3}, dict(bureau=1.2, cult=0.9, dipl=0.6, peace=0.5)),
    'fortress_realm': ('An unbreakable fortress realm', '', {'small': 0.5, 'crusading': 0.3}, dict(fort=1.4, defend=1.2, aggr=-0.3)),
    'balance_of_power': ('Keep any one power from rising', '', {'commune': 0.4, 'imperial': 0.2}, dict(oppo=0.6, diplo=0.8, spy=0.6)),
    'opportunism': ('Profit from others\' wars', '', {'restive': 0.7}, dict(oppo=1.4, treach=0.7, spy=0.5)),
    'independence': ('Throw off the overlord', 'rival', {'restive': 0.8, 'small': 0.2}, dict(venge=1.0, treach=0.9, oppo=0.6)),
    'dynastic_union': ('Join crowns by marriage', 'partner', {'imperial': 0.3}, dict(diplo=1.2, dipl=0.8, peace=0.5, treach=-0.5)),
    'colonisation': ('Settle new lands', '', {'small': 0.2, 'steppe': 0.2}, dict(grow=1.3, aggr=0.3, mass=0.4)),
    'grain_and_gold': ('Grain and gold', '', {'commune': 0.3}, dict(grow=0.9, fin=0.9, trade=0.6, peace=0.5)),
    'warrior_cult': ('A warrior aristocracy', '', {'steppe': 0.3, 'crusading': 0.2}, dict(elite=1.2, aggr=0.7, mil=0.8)),
    'people_in_arms': ('A people in arms', '', {'commune': 0.4, 'small': 0.3}, dict(mass=1.4, defend=0.6, mil=0.6)),
    'holy_land': ('The Holy Land', '', {'crusading': 0.5, 'jihad': 0.5}, dict(holy=1.2, venge=0.4, elite=0.4)),
    'missionary': ('Convert the heathen', '', {'crusading': 0.3, 'jihad': 0.2}, dict(prie=1.5, piety=0.8, holy=0.6)),
    'spymaster': ('Rule through secrets', '', {'restive': 0.4, 'imperial': 0.2}, dict(spy=1.5, assn=1.0, treach=0.5, oppo=0.4)),
    'tribute': ('Exact tribute from neighbours', '', {'steppe': 0.5, 'imperial': 0.3}, dict(raid=0.8, aggr=0.6, fin=0.5)),
    'restoration': ('Restore a lost empire', 'rival', {'imperial': 0.4, 'small': 0.2}, dict(aggr=0.8, venge=0.8, bureau=0.4)),
    'trade_war': ('Break a commercial rival', 'rival', {'sea': 0.6}, dict(venge=0.9, naval=0.6, raid=0.5, trade=0.5)),
    'pilgrim_road': ('Guard the pilgrim roads', '', {'crusading': 0.3}, dict(defend=0.8, holy=0.5, fort=0.6, peace=0.3)),
    'steppe_khanate': ('Found a great khanate', '', {'steppe': 0.6}, dict(aggr=1.2, cav=1.2, treach=0.4)),
    'quiet_prosperity': ('Quiet prosperity', '', {'small': 0.3, 'commune': 0.2}, dict(comfort=1.2, grow=0.8, peace=0.9, aggr=-0.6)),
}

# ------------------------------------------------------------------ temperaments: key -> (name, w over LEADER, vec)
TEMPERAMENTS = {
    'conqueror': ('a conqueror', dict(command=1.0, authority=0.6), dict(aggr=1.4, mil=0.8, elite=0.4, venge=0.3)),
    'tyrant': ('a tyrant', dict(dread=1.2, authority=0.4), dict(aggr=1.0, venge=1.0, peace=-1.0, diplo=-1.0, treach=1.2, assn=1.4, mass=0.6)),
    'chivalric': ('a chivalrous king', dict(chivalry=1.0, command=0.5), dict(elite=1.2, diplo=0.6, treach=-1.0, peace=0.3)),
    'zealot': ('a zealot', dict(piety=1.0, command=0.6), dict(holy=1.6, prie=1.0, aggr=0.4, piety=0.6)),
    'devout': ('devout', dict(piety=1.0, command=-0.4), dict(piety=1.4, prie=1.4, peace=0.8, cult=0.8, aggr=-0.5)),
    'statesman': ('a statesman', dict(authority=0.8, management=0.4, command=-0.3), dict(diplo=1.4, dipl=1.6, peace=0.8, bureau=0.6)),
    'merchant_prince': ('a merchant prince', dict(management=1.0, command=-0.5), dict(trade=1.5, merc=1.6, peace=0.9, fin=1.0, aggr=-0.5)),
    'builder': ('a builder', dict(management=0.8, piety=0.2, command=-0.3), dict(craft=1.3, grow=1.2, comfort=0.5, peace=0.6, aggr=-0.4)),
    'cautious': ('cautious', dict(old=1.0, command=-0.4), dict(defend=1.4, fort=1.0, peace=0.6, aggr=-0.8)),
    'schemer': ('a schemer', dict(disloyal=1.0, authority=0.3, chivalry=-0.3), dict(spy=1.5, assn=1.2, oppo=1.2, treach=1.2)),
    'hothead': ('a young hothead', dict(young=1.0, command=0.5), dict(aggr=1.2, raid=0.9, oppo=0.4, peace=-0.6, cav=0.5)),
    'avenger': ('an avenger', dict(dread=0.4, command=0.6), dict(venge=2.0, aggr=0.5, peace=-0.6)),
    'seafarer': ('a seafarer', dict(sea=1.0, management=0.3, command=0.3), dict(naval=1.5, admi=1.6, trade=0.6, raid=0.4)),
    'reformer': ('a reformer', dict(authority=0.6, management=0.6), dict(bureau=1.4, dipl=0.6, merc=0.6, peace=0.4)),
    'weakling': ('weak', dict(weak=1.0), dict(depend=1.6, peace=1.2, aggr=-1.0, defend=0.6, comfort=0.6)),
    'glory_seeker': ('a glory seeker', dict(chivalry=0.6, piety=0.5, command=0.5), dict(holy=0.9, elite=1.0, aggr=0.7)),
    'warlord': ('a warlord', dict(command=0.9, dread=0.5), dict(aggr=1.1, raid=0.7, mass=0.8, treach=0.5)),
    'horse_lord': ('a horse lord', dict(command=0.7, young=0.3), dict(cav=1.8, raid=0.8, aggr=0.6)),
    'lawgiver': ('a lawgiver', dict(authority=0.7, piety=0.3, chivalry=0.3), dict(bureau=1.2, peace=0.6, treach=-0.8, cult=0.5)),
    'patron': ('a patron of the arts', dict(management=0.5, chivalry=0.3, old=0.2), dict(cult=1.5, comfort=1.0, peace=0.5)),
    'miser': ('a miser', dict(management=0.7, chivalry=-0.2), dict(fin=1.2, trade=0.6, peace=0.5, elite=-0.6, mass=0.5)),
    'spendthrift': ('a spendthrift', dict(young=0.4, management=-0.6), dict(comfort=1.4, elite=0.8, aggr=0.3)),
    'paranoid': ('paranoid', dict(dread=0.4, disloyal=0.4, old=0.3), dict(spy=1.6, defend=1.0, fort=0.8, diplo=-0.8, treach=0.4)),
    'peacemaker': ('a peacemaker', dict(chivalry=0.4, piety=0.4, command=-0.5), dict(peace=1.8, diplo=1.0, aggr=-1.0, treach=-0.8)),
    'expansionist': ('an expansionist', dict(authority=0.5, command=0.5, young=0.2), dict(aggr=1.0, grow=0.6, oppo=0.5)),
    'opportunist': ('an opportunist', dict(disloyal=0.6, management=0.3), dict(oppo=1.7, treach=0.8)),
    'crusader_king': ('a crusader king', dict(piety=0.7, chivalry=0.6, command=0.4), dict(holy=1.4, elite=1.0, diplo=0.4)),
    'pragmatist': ('a pragmatist', dict(management=0.5, authority=0.5), dict(trade=0.5, diplo=0.5, oppo=0.5, peace=0.3)),
    'recluse': ('a recluse', dict(old=0.5, weak=0.5), dict(peace=1.2, defend=0.8, diplo=-0.6, aggr=-0.8)),
    'diplomat': ('a born diplomat', dict(authority=0.5, chivalry=0.4), dict(dipl=2.0, diplo=1.6, peace=0.6)),
    'castellan': ('a castle-builder', dict(command=0.3, old=0.4, management=0.3), dict(fort=1.8, defend=1.0)),
    'raider_king': ('a raider king', dict(command=0.6, dread=0.3, sea=0.3), dict(raid=1.8, naval=0.4, aggr=0.5)),
    'grand_strategist': ('a grand strategist', dict(command=0.7, authority=0.5, management=0.3), dict(oppo=1.0, aggr=0.6, spy=0.6, elite=0.5)),
    'pious_warrior': ('a warrior of the faith', dict(piety=0.8, command=0.7), dict(holy=1.2, aggr=0.6, prie=0.5, mass=0.5)),
    'usurper': ('an insecure usurper', dict(disloyal=0.7, dread=0.3, young=0.2), dict(defend=0.8, spy=1.0, assn=0.8, depend=0.4, treach=0.8)),
    'peoples_king': ('a people\'s king', dict(chivalry=0.6, management=0.4), dict(grow=1.0, comfort=0.8, mass=0.8, peace=0.4)),
    'iron_chancellor': ('an iron-handed administrator', dict(authority=0.8, dread=0.3), dict(bureau=1.4, mil=0.6, aggr=0.4)),
    'gambler': ('a gambler', dict(young=0.4, disloyal=0.3), dict(oppo=1.0, aggr=0.8, treach=0.5, peace=-0.3)),
    'hermit_saint': ('a saintly hermit', dict(piety=1.0, old=0.4, command=-0.6), dict(piety=1.8, peace=1.2, prie=1.2, aggr=-1.0)),
    'mercenary_captain': ('a mercenary-minded captain', dict(command=0.6, management=0.4), dict(fin=0.8, aggr=0.6, elite=0.5, treach=0.4)),
    'puppet': ('a puppet of his court', dict(weak=0.8, young=0.4), dict(depend=1.2, peace=0.8, bureau=0.6, aggr=-0.6)),
    'avenging_saint': ('a holy avenger', dict(piety=0.7, dread=0.4), dict(holy=1.0, venge=1.2, aggr=0.4)),
    'shipwright': ('a shipwright king', dict(sea=0.8, management=0.6), dict(naval=1.4, craft=0.8, trade=0.6)),
    'steady_hand': ('a steady hand', dict(authority=0.4, management=0.4, chivalry=0.2), dict(defend=0.5, diplo=0.5, grow=0.5, bureau=0.5)),
}

# ------------------------------------------------------------------ traits (DLVA export_descr_character_traits): vec per level
TRAITS = {
    'GoodCommander': dict(aggr=0.4, elite=0.2), 'BadCommander': dict(aggr=-0.4, defend=0.3),
    'GoodAttacker': dict(aggr=0.5), 'BadAttacker': dict(aggr=-0.4), 'GoodDefender': dict(defend=0.5, fort=0.3),
    'BadDefender': dict(defend=-0.3), 'GoodAmbusher': dict(raid=0.4, oppo=0.3), 'GoodCavalryGeneral': dict(cav=0.6),
    'GoodInfantryGeneral': dict(mass=0.5), 'GoodSiegeAttacker': dict(aggr=0.4), 'GoodSiegeDefender': dict(fort=0.5, defend=0.3),
    'Disciplinarian': dict(elite=0.3, mil=0.3), 'GoodRiskyAttacker': dict(aggr=0.4, oppo=0.3), 'IndecisiveAttacker': dict(aggr=-0.4),
    'BattleDread': dict(venge=0.3, treach=0.2, mass=0.2), 'BattleChivalry': dict(elite=0.3, treach=-0.2),
    'StrategyDread': dict(aggr=0.3, treach=0.3), 'StrategyChivalry': dict(diplo=0.3, treach=-0.3),
    'CaptorDread': dict(venge=0.3), 'CaptorChivalry': dict(peace=0.2), 'RansomDread': dict(venge=0.2), 'RansomChivalry': dict(diplo=0.2),
    'EasternWarlord': dict(cav=0.5, aggr=0.4), 'FactionKiller': dict(aggr=0.6, venge=0.4),
    'CrusaderHistory': dict(holy=0.6), 'JihadHistory': dict(holy=0.6),
    'Brave': dict(aggr=0.3), 'Coward': dict(aggr=-0.5, defend=0.5, peace=0.4), 'Slothful': dict(aggr=-0.3, comfort=0.4),
    'Energetic': dict(aggr=0.3, grow=0.2), 'Berserker': dict(aggr=0.6, peace=-0.4), 'Xenophobia': dict(holy=0.4, diplo=-0.4),
    'Xenophilia': dict(diplo=0.4, trade=0.3), 'Drink': dict(comfort=0.3, bureau=-0.2), 'Sobriety': dict(bureau=0.2),
    'Feck': dict(comfort=0.3), 'Arse': dict(comfort=0.3), 'Girls': dict(comfort=0.3), 'Rabblerouser': dict(mass=0.4, aggr=0.2),
    'Epicurean': dict(comfort=0.5), 'Stoic': dict(defend=0.2), 'Austere': dict(fin=0.3, comfort=-0.3), 'Aesthetic': dict(cult=0.4),
    'Gambling': dict(oppo=0.4), 'Liar': dict(treach=0.4, spy=0.2), 'Embezzler': dict(fin=-0.3, treach=0.2),
    'DeceiverVirtue': dict(spy=0.4, treach=0.3), 'Upright': dict(treach=-0.4), 'Corrupt': dict(treach=0.3, bureau=-0.2),
    'Authoritarian': dict(bureau=0.4, mil=0.2), 'NonAuthoritarian': dict(peace=0.2), 'Generous': dict(diplo=0.3, comfort=0.2),
    'Miserly': dict(fin=0.4), 'ExpensiveTastes': dict(comfort=0.4, elite=0.2), 'Cheapskate': dict(fin=0.3, mass=0.2),
    'Superstitious': dict(piety=0.3), 'Pragmatic': dict(trade=0.2, diplo=0.2), 'Insane': dict(aggr=0.4, treach=0.4),
    'Deranged': dict(aggr=0.5, treach=0.5), 'Bloodthirsty': dict(aggr=0.5, venge=0.4, peace=-0.3), 'Haemophobic': dict(peace=0.5, aggr=-0.4),
    'Anger': dict(venge=0.4, aggr=0.2), 'Intelligent': dict(bureau=0.3, oppo=0.2), 'Despoiler': dict(raid=0.5),
    'Genocide': dict(aggr=0.4, venge=0.4), 'GloriousFool': dict(aggr=0.5, oppo=-0.3), 'TooOldToFight': dict(peace=0.3, defend=0.3),
    'Senile': dict(peace=0.3, bureau=-0.3), 'Cultured': dict(cult=0.4), 'Gregarious': dict(diplo=0.3), 'Introvert': dict(diplo=-0.2),
    'PublicAtheism': dict(piety=-0.4), 'PublicFaith': dict(piety=0.4), 'TouchedByTheGods': dict(piety=0.6, holy=0.3),
    'AdoredByPope': dict(piety=0.4, diplo=0.2), 'PopesEnforcer': dict(holy=0.5), 'Cursed': dict(piety=-0.3),
    'ReligiousActivity': dict(piety=0.3, prie=0.3), 'GoodAdministrator': dict(bureau=0.4), 'BadAdministrator': dict(bureau=-0.3),
    'InspiringSpeaker': dict(mass=0.3, diplo=0.2), 'GoodEngineer': dict(fort=0.3, craft=0.2), 'HarshRuler': dict(treach=0.2, mil=0.2),
    'KindRuler': dict(comfort=0.3, peace=0.2), 'GoodBuilder': dict(craft=0.5, grow=0.2), 'GoodTaxman': dict(fin=0.4),
    'GoodFarmer': dict(grow=0.5), 'GoodMiner': dict(craft=0.3, fin=0.2), 'GoodTrader': dict(trade=0.5, merc=0.3),
    'Just': dict(treach=-0.3), 'Unjust': dict(treach=0.3), 'GoodDiplomacy': dict(diplo=0.4, dipl=0.4), 'BadDiplomacy': dict(diplo=-0.4),
    'TourneyKnight': dict(elite=0.4), 'HorseRacer': dict(cav=0.3), 'AssassinMaster': dict(assn=0.6), 'SpyMaster': dict(spy=0.6),
    'Trusting': dict(treach=-0.3, diplo=0.2), 'Paranoia': dict(spy=0.4, defend=0.3, diplo=-0.3), 'ZH_Navigator': dict(naval=0.5),
    'H_Smuggling': dict(trade=0.3, treach=0.2), 'Excommunication': dict(venge=0.3, piety=-0.3), 'Humane': dict(peace=0.3),
    'Hardened': dict(aggr=0.2, venge=0.2), 'Hates_Father': dict(treach=0.2), 'Badblood': dict(treach=0.3, venge=0.2),
    'Loyal': dict(treach=-0.3), 'Disloyal': dict(treach=0.4), 'Offensive_To_Nobles': dict(treach=0.2, mass=0.2),
    'WifeIsWise': dict(diplo=0.2), 'WifeIsNoble': dict(diplo=0.2), 'WifeIsBitch': dict(venge=0.2), 'ExRebel': dict(treach=0.4),
    'VictorVirtue': dict(aggr=0.3), 'BattleScarred': dict(defend=0.2), 'MilitaryEducation': dict(mil=0.3, aggr=0.1),
    'CivilianEducation': dict(bureau=0.3), 'StrategicSkill': dict(oppo=0.3), 'PoliticsSkill': dict(diplo=0.3, dipl=0.2),
    'RhetoricSkill': dict(dipl=0.3), 'LogisticalSkill': dict(mil=0.3),
}
# Hates<X>/Fears<X>: X is a vanilla faction name, catholic/orthodox/islam/heretic/pagan, or slave.
HATE_ALIASES = {'hre': 'holy_roman_empire', 'byzantium': 'byzantine_empire', 'kiev': 'kyiv', 'elo': 'jerusalem',
                'milan': 'lombard_league', 'russia': 'novgorod', 'mongols': 'mongols', 'turks': 'rum', 'egypt': 'ayyubids',
                'moors': 'almohads', 'spain': 'castile', 'aztec': 'mexica'}

# ------------------------------------------------------------------ moods (drift inside a reign; script computes which apply)
MOODS = {
    'triumphant': ('flushed with victory', dict(aggr=0.8, oppo=0.4, peace=-0.4)),
    'humiliated': ('smarting from defeat', dict(venge=1.0, defend=0.5, peace=0.3)),
    'expanding': ('drunk on conquest', dict(aggr=0.6, treach=0.3, mil=0.4)),
    'shrinking': ('losing ground', dict(peace=0.8, depend=0.8, defend=0.8, aggr=-0.6)),
    'excommunicated': ('under the ban of the Church', dict(venge=0.8, treach=0.5, piety=-0.5)),
    'rich': ('rich', dict(elite=0.6, aggr=0.4, comfort=0.4)),
    'bankrupt': ('bankrupt', dict(peace=0.8, raid=0.6, fin=1.0, elite=-0.6, mass=0.6)),
    'beleaguered': ('beset by enemies', dict(peace=1.0, defend=0.8, diplo=0.6)),
}

CAPS = dict(ambition_div=36, ambition_extra=2, temperament_div=44, temperament_extra=2, per_pair=4, soft=0.3, noise=1.2)

# ------------------------------------------------------------------ v6.1: every trait and ancillary, read from its game effects
# One point of an in-game effect -> these knobs. Negative effect values invert the pull
# (Chivalry -2 is dread). Hand-tuned TRAITS flavour is added on top, per level.
EFFECT_KNOBS = {
    'Command': dict(aggr=0.25, mil=0.1), 'Authority': dict(bureau=0.15, aggr=0.08), 'Piety': dict(piety=0.25, prie=0.1),
    'Loyalty': dict(treach=-0.15), 'MovementPoints': dict(raid=0.02, cav=0.02), 'Charm': dict(dipl=0.2, diplo=0.05),
    'PersonalSecurity': dict(defend=0.05, spy=0.05), 'Subterfuge': dict(spy=0.2, assn=0.1, treach=0.05),
    'TaxCollection': dict(fin=0.15), 'Fertility': dict(grow=0.05), 'LocalPopularity': dict(comfort=0.1),
    'Law': dict(bureau=0.15), 'Trading': dict(trade=0.25, merc=0.1), 'Influence': dict(diplo=0.15, dipl=0.1),
    'Finance': dict(fin=0.1, trade=0.1), 'Violence': dict(aggr=0.1, venge=0.1), 'Purity': dict(piety=0.1),
    'Unorthodoxy': dict(piety=-0.1), 'LineOfSight': dict(oppo=0.05), 'Attack': dict(aggr=0.2), 'Defence': dict(defend=0.2),
    'BribeResistance': dict(treach=-0.05), 'NavalCommand': dict(naval=0.3, admi=0.2), 'SiegeEngineering': dict(aggr=0.08, craft=0.05),
    'SiegeAttack': dict(aggr=0.12), 'SiegeDefence': dict(fort=0.2), 'Ambush': dict(raid=0.15, oppo=0.1),
    'Construction': dict(craft=0.2), 'CavalryCommand': dict(cav=0.3), 'InfantryCommand': dict(mass=0.3),
    'GunpowderCommand': dict(craft=0.1, elite=0.05), 'ArtilleryCommand': dict(craft=0.1), 'Farming': dict(grow=0.2),
    'Mining': dict(craft=0.1, fin=0.1), 'TroopMorale': dict(aggr=0.05, mil=0.05), 'Looting': dict(raid=0.2),
    'TrainingUnits': dict(mil=0.2), 'TrainingAgents': dict(spy=0.05, dipl=0.05), 'Assassination': dict(assn=0.2),
    'Eligibility': dict(diplo=0.05), 'PublicSecurity': dict(defend=0.05), 'Bribery': dict(dipl=0.1), 'Health': dict(grow=0.05),
    'Unrest': dict(peace=-0.03), 'Squalor': dict(comfort=-0.03), 'NightBattle': dict(oppo=0.1),
}
CHIVALRY_POS = dict(elite=0.12, diplo=0.08, treach=-0.1)
CHIVALRY_NEG = dict(venge=0.12, treach=0.12, mass=0.08, aggr=0.05)
ANC_TYPES = {
    'Military': dict(aggr=0.15, mil=0.15), 'Relic': dict(piety=0.2, holy=0.1), 'Relic_Sword': dict(holy=0.15, elite=0.1),
    'Religion': dict(piety=0.2, prie=0.15), 'pks_Religion': dict(piety=0.2), 'Security': dict(defend=0.1, spy=0.1),
    'Academic': dict(bureau=0.15, cult=0.1), 'Money': dict(fin=0.15, trade=0.1), 'Court': dict(diplo=0.1, bureau=0.1),
    'Entertain': dict(comfort=0.15), 'Sex': dict(comfort=0.1), 'office': dict(bureau=0.15), 'Steed': dict(cav=0.15),
    'Naval': dict(naval=0.2), 'ZH_Naval': dict(naval=0.2), 'H_Naval': dict(naval=0.2, trade=0.1), 'Diplomacy': dict(dipl=0.2),
    'Politics': dict(diplo=0.15), 'kingmaker': dict(treach=0.15, oppo=0.1), 'pks_chiv': dict(elite=0.15),
    'royal_regalia': dict(elite=0.05, bureau=0.05), 'royal_banner_regalia': dict(elite=0.05, mil=0.05),
}
# Realm adjectives used by trait names (Royal_Blood_English, WifeisGreek, VanquisherMoors...) -> DLVA factions
ADJ = {
    'english': ['england'], 'england': ['england'], 'flemish': ['flanders'], 'flanders': ['flanders'], 'irish': ['ireland'],
    'french': ['france'], 'france': ['france'], 'elo': ['jerusalem'], 'hre': ['holy_roman_empire'], 'spanish': ['castile'],
    'spain': ['castile'], 'sicilian': ['sicily'], 'sicily': ['sicily'], 'venetian': ['venice'], 'venice': ['venice'],
    'milanese': ['lombard_league'], 'milan': ['lombard_league'], 'scottish': ['scotland'], 'highlanders': ['scotland'],
    'greek': ['byzantine_empire'], 'byzantine': ['byzantine_empire'], 'roman': ['papal_states'], 'armenian': ['cilicia'],
    'armenia': ['cilicia'], 'russian': ['novgorod', 'vladimir'], 'russia': ['novgorod', 'vladimir'], 'kievan': ['kyiv'],
    'kiev': ['kyiv'], 'lithuanian': ['lithuania'], 'moorish': ['almohads'], 'moors': ['almohads'], 'turkish': ['rum'],
    'turks': ['rum'], 'egyptian': ['ayyubids'], 'fatamids': ['ayyubids'], 'danish': ['denmark'], 'denmark': ['denmark'],
    'portuguese': ['portugal'], 'portugal': ['portugal'], 'polish': ['poland'], 'poland': ['poland'], 'hungarian': ['hungary'],
    'hungary': ['hungary'], 'norwegian': ['norway'], 'norway': ['norway'], 'georgian': ['georgia'], 'georgia': ['georgia'],
    'mongols': ['mongols'], 'aztecs': ['mexica'], 'aztec': ['mexica'], 'teutons': ['teutonic_order'], 'byzantium': ['byzantine_empire'],
    'egypt': ['ayyubids'], 'milan_': ['lombard_league'], 'papal_states': ['papal_states'], 'scotland': ['scotland'],
    'slave': [],
}
# trait-name prefix -> relationship kind (checked longest first)
REL_PREFIX = [('SonVanquisher', 'contempt'), ('Vanquisher', 'contempt'), ('Vendetta', 'feud'), ('Hates', 'hate'),
              ('Fears', 'fear'), ('Royal_Blood_', 'kin'), ('Royal_Relation_', 'kin'), ('Wifeis', 'kin'), ('WifeIs', 'kin')]

# ------------------------------------------------------------------ v6.2: switching behaviour type mid-game
# phrase shown to the player when a faction moves to this type (asc_type_<type> label); 'native' = back to its own
TYPE_SWITCH = {
    'embattled_empire': 'is beset on all sides and turns to defend what remains',
    'successor_remnant': 'is breaking apart; what is left fights only to survive',
    'client_survivor': 'is too weak to stand alone and looks for a protector',
    'divided_realm': 'falls into a succession crisis; its great lords go their own ways',
    'imperial_overlord': 'has grown into an empire and means to rule its neighbours',
    'steppe_horde': 'has become a conquering horde',
    'ascendant_monarchy': 'rises under an ambitious ruler, watching for weak neighbours',
    'restive_vassal': 'defies the Church and anyone who would rule it',
    'jihad_sultanate': 'proclaims a holy war',
    'reconquista_crown': 'takes up the cross against its unbelieving neighbours',
    'native': 'recovers and returns to its old ways',
}

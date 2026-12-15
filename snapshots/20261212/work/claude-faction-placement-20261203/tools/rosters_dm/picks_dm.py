# Dormant breakaway slots (2026-12-05): Mod Features' spec - all 8 own these 6 units; donor = art/EDB/modeldb source.
UNITS=['NE Late Bodyguard','Musketeers','Arquebusiers','Pike Militia','Town Militia','Conquistadores']
DONOR={'usa':'england','mexico':'castile','brazil':'portugal','gran_colombia':'castile','central_america':'castile','haiti':'france','new_spain':'castile','peru':'castile','north_america_colony':'england','west_indies_colony':'castile','new_granada':'castile','brazil_colony':'portugal'}
CULT={'usa':'northern_european','haiti':'northern_european','north_america_colony':'northern_european'}
CULT.update({f:'southern_european' for f in DONOR if f not in CULT})
# EDB/modeldb donors: own donor plus the factions that already own each unit's models (castile for Conquistadores/Musketeers, england for NE Late Bodyguard)
PICKS={f:([d,'castile','england','france','portugal'],UNITS) for f,d in DONOR.items()}

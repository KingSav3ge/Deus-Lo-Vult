# Stage: faction picker strengths and weaknesses, 2026-12-03 (NOT installed)
Rule (Ian): Strengths = concrete advantages (strong unit type, specific unit, economy, position). Weaknesses = what the faction lacks or the cons of its 1180 situation.
Source table: names/strengths-1180.txt (id|strength|weakness), 115 live factions + 42 batch-2 minors. Units named from each faction's live EDU roster.
Build: python tools/build_sw.py <live data> stage-sw/data  -> both expanded.txt mirrors (aa2c1ba3 -> 5b99f788, english 8299e8cf -> 19538077).
45 live factions had no strengths/weaknesses keys at all (Kyiv, Hejaz, Cumans, the 22 batch-1 factions, ...); they get them now. Legacy vanilla keys (KIEV_, HRE_, TURKS_ ...) untouched.
Install (game closed, Ian's approval): python tools/install_stage.py stage-sw/data stage-sw/BASE.json

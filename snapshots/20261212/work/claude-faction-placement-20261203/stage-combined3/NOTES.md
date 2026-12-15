# Combined batch-3 install, assembled 2026-12-04 (NOT installed)
Game-root layout, 36 files, all replacing live files; stage-combined3-BASE.json pins live base + staged hash for each.
- placement batch 3 (on live strat fee60398): sm_factions 3846094b, descr_character, model_strat, banners, accents, descr_ex (max_factions 167), campaign_script, expanded.txt x2 (names + strengths for the 10)
- families: descr_strat 093db195 + a 3-unit garrison in each new leader's army (this file 0b0d990e), descr_names bc20c015, names.txt 4df22505 / 7ad07a5b
- rosters: EDU 88ebfdea, EDB e1552ce0, modeldb 484ee402 (includes the 86-gap texture fix), local names .nut 5193d145 (ck3-gaps version, +15 names)
- logos: strategy.sd.xml 8a02b00c, shared.sd.xml 8536c103, two page TGAs in data/ui and the 7 culture interface folders
- victory: descr_win_conditions 58e891f6
Checks: 167 factions = sm = strat = lists; 954 settlements; 64 asc_type ai_labels kept; 1140 unit lines all owned in the staged EDU.
Install: python tools/install_combined.py stage-combined3 stage-combined3-BASE.json (game closed; backup + receipt; --rollback)
then cards: python ..\claude-rosters-20261204-batch3\tools\install_cards_b3.py "<mod>" ..\claude-rosters-20261204-batch3\CARD-PLAN-B3.json (178 cards; 3 Duklja units have no donor card)

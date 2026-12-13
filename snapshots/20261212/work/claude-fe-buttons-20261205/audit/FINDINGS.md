# Faction picker audit (12-05)

Source checked: Ian's screenshots (Pictures\Screenshots\Screenshot (116-134).png, 14:08 local).

1. The faction picker in M2EX does NOT use menu\symbols\fe_buttons_24/48 (our generated buttons).
   It draws each faction's strategy logo: the logo_index sprite (FACTION_LOGO_BB_<ID>) from ui\strategy.sd.xml,
   on stratpage_dlva_02.tga. Every icon in screenshot 118 matches that sprite exactly (england, france, hre,
   castile, venice, sicily triskelion, antioch red cross...).
   fe_symbols_80, ui\faction_symbols and loading_screen\symbols\symbol128_* are round DLV shields (32-34 files, old
   names); none of them is what the picker shows.
2. all187.png / all187.csv: every faction's picker icon as the game shows it, classed by origin
   (bbstyle\out2\plan.json + herald-ids.txt):
   - 139 herald-redrawn (flat shield + banner, accurate arms)
   - 29 painted Battle Balance originals (england, france, hre, venice, sicily, scotland, denmark, ...);
     11 of them are another faction's BB art (lombard_league=MILAN, byzantine_empire=BYZANTIUM, almohads=MOORS,
     ayyubids=EGYPT, georgia=TIMURID, kyiv=KIEV, lithuania=LIT, teutonic_order=TEUTONS, jerusalem=ELO,
     cilicia=ARMENIA, hejaz=HEDJAZ)
   - 19 converted from old circle logos (castile, novgorod, rum, aragon, barons_alliance, bulgaria, chichimeca,
     cumans, kalmar_union, khwarezm, mayans, tlaxcalans, wales, timurids, bohemia, ryazan, desmond, ife, burgundy)
   Odd ones Ian saw: ayyubids and hejaz (round seal, no shield), ryazan (map-like painted banner), desmond and
   burgundy (multicolour, smeared), ife (blue globe), novgorod/rum (old circle art cut into a shield).
3. The fix is in the logo sprites (owned by the Factions thread), not the fe_buttons.

# Paradox refinement pass 1 (2026-12-04)
Rebuilt on live strat 57f504c4 (map stage9); was 781833e0 and EDU 81b858af. If map stage8 lands first, rebuild:
  python tools/move_owners.py LIVE OUT gazetteer/own-moves-paradox1.txt ; python tools/garrison_heirs.py OUT/.../descr_strat.txt STAGE/...
  python tools/trim_ownership.py LIVE OUT gazetteer/roster-trims-paradox.txt
## Ownership (CK3 1178 realms + history)
Trebizond -> byzantine_empire; Tadmur (Palmyra), Kharga, Siwa, Tabuk -> ayyubids. Rebel garrison removed, 2 peasants + general added.
## Heir
Jerusalem: Guy of Lusignan wed to Sibylle (Easter 1180), Guillaume of Montferrat record dropped. Supersedes stage-heirs.
## Roster trims (EDU ownership only; none used in starting armies)
ife, benin: Arab Cavalry, Dismounted Arab Cavalry, ME Ballista, ME Catapult, ME Mangonel (forest kingdoms, tsetse belt, no siege engines)
kilwa: Arab Cavalry, Dismounted Arab Cavalry (Swahili coast had no horse arm)
cumans, volga_bulgaria: Sipahis (iqta cavalry, not steppe)
estonians, semigallians, prussians: Halberd Militia; perm, mordvins: Halberd Militia + EE Crossbow Militia
## Checked and left alone
Rulers of 49 CK3-matched factions agree with 1180 (CK3 is 1178: al-Mustadi->an-Nasir, Kanem, Zagwe all fine).
Four non-kin heirs (Antioch, Cumans, Norway, Novgorod) are intended.
## For other threads
Map: Oslo/Viken sits at 61.2N 22.3E (Finland) and Le_Mans/Maine at 47.2N 1.4W (Nantes area).
Builds and Units: all 30 Americas factions share the same 6 generic units; CK3/EU5 gaps: Schiltron, Hobelars, Teulu, Mesnaderos, Mubarizun.
## Fatal fix (from 16:40 log)
4 rebel generals had no name ("sub_faction norway, general, ...") at Maste, Eser, Iguvium, Grodno -> "Descr link error: couldn't find matching character type id" right after General Anselm. Named them: makuria Georgios/Zacharias, papal_states Benedictus, polotsk Andrei.

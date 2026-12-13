# Batch-3 leaders and families (4 Dec 2026), NOT installed

Rebuilt 4 Dec ~04:00Z on placement's stage-batch3 (descr_strat b1636c5e, itself on live fee60398, descr_names 51265112) and live names text
(abbdec2c / 37ddac87). The placement thread installs the whole batch together; these four files replace
placement's descr_strat and descr_names in that combined install. Rebuild if any base changes:
`campaigns/royal-families-1180/batch1/build_batch3.sh <placement strat> <placement descr_names> <live data> <workdir>`.

| Stage file | sha8 | Base (in `base/`) |
|---|---|---|
| data/world/maps/campaign/imperial_campaign/descr_strat.txt (also shallow copy `stage/descr_strat.txt`) | 093db195 | placement b1636c5e |
| data/descr_names.txt | bc20c015 | placement 51265112 |
| data/text/names.txt | 4df22505 | live abbdec2c |
| data/text/english/names.txt | 7ad07a5b | live 37ddac87 |

Only the ten new factions change (characters, records, relatives; 44 names added). Validator: 0 problems.
The name-restore script is unchanged (still 95 rows; live ae4eec18).

| Faction | Leader (age) | Heir / kin | Status |
|---|---|---|---|
| duklja | Mihailo Vojislavljevic (40), Mihailo III, prince c.1180-1186/89 | none (wife Desislava, no children recorded) | historical, single adult |
| estonians | Lembitu of_Lehola (25), elder of Sakala, d. 1217 | brother Unnepewe (20), attested | proposal |
| semigallians | Gaitis Zemgalis (40) | Vilkis (32) | generic |
| prussians | Tulis Sambas (40) | Gedune (32) | generic |
| perm | Sylan Perem (40) | Myrsa (32) | generic |
| mordvins | Kuzyai Moksha (40) | Ardas (32) | generic |
| damot | Ganna Damot (40) | Kumsa (32) | generic |
| shewa | Malasmai Makhzumi (50), Sultan Malasma'i, 1180-1183 | Husein Gidaya (40), next sultan 1183-1193, not kin (notable) | proposal |
| manden | Bakon Keita (50), Bello Bakon of the Keita tradition | son Nare_Fa Keita (18), Maghan Kon Fatta, Sundiata's father | proposal |
| djenne | Konboro Nono (40), Koi Konboro, first Muslim king (date disputed) | Seku (30), invented | proposal |

Generic and invented kin are linked into the leader's tree through placeholder dead parents, so no heir warnings
except Shewa (non-kin successor, the designed fallback) and single-adult Duklja.

**Bodyguards used** (the rosters thread must give these factions ownership): Greek Bodyguard (duklja); Lit Bodyguard
(estonians, semigallians, prussians, perm, mordvins, matching rosters); ME Bodyguard (damot, shewa, manden, djenne).

# AI personalities v7-4 — live analysis 1 (2026-12-04, ~22:30-22:50Z)

Read-only on the game install. Nothing installed, committed or pushed.
Work folder: `C:\Users\ian_c\Documents\DLVA\work\ai-personalities-v7-4`.

## 1. Source

`git fetch origin claude/project-thread-bce8ca` OK. Detached worktree at `src\` =
`b2f53f50` (2026-12-04 03:44:57Z) "AI v7.3: own designs and generic labels for the 64 wave-2 realms".

## 2. Game log

Only one log exists: `GAME\system.log.txt`, 22,125,711 bytes, mtime 2026-12-04 16:40:28 AST = **20:40:28Z**
(run 20:38:29Z–20:40:28Z). No MOD\ or logs\ variants.

**This run predates the current install**: live descr_strat is from 21:44Z / 22:30Z, campaign_script 21:48Z.

- No `[REIGN]` lines at all, no `dlva_ai_reigns`, no `script: mod loaded` lines. ("REIGN" case-insensitive only
  hits "Independent Sovereignties".) So neither "[REIGN] module loaded" nor "[REIGN] ready:" appeared.
- Squirrel came up clean: `Quirrel VM up: 4.41.0`, `loading Squirrel plugin 'base' (script/manifest.nut, entry main -> script/main.nut)`.
  No Squirrel/Quirrel compile or runtime errors.
- main.nut requires `script/modules/*` only on the first `campaignMapLoaded` or `battleTick`. **The campaign never
  loaded**: the game died while parsing descr_strat characters (`WORLD::parse_characters`), so no end of turn.
- Log does **not** end with sprites_close() (the only sprites_close lines are 288-289, at startup). It ends with fatal asserts:

```
16:40:28.533 [script.err] [error] Script Error in mods/Deus_Lo_Vult_Ascendance_Beta_1180/data/world/maps/campaign/imperial_campaign/descr_strat.txt, at line 23358, column 82
you have chosen an invalid tile(1798, 1372) for Askook (slave)
16:40:28.533 [core.assert] [fatal] ERROR: src\game\world.cpp(1191)
...
New Character - Faction(slave) - subfaction(holy_roman_empire) general(General Anselm)
attaching army(8a5500:slave) to region(320)
lesser general(General Anselm:8bb800) eliminated from game
16:40:28.535 [core.assert] [fatal] ERROR: src\game\character_db.cpp(957)
Descr link error: couldn't find matching character type id.
  at src/game/character_db.cpp (958): CHARACTER_DB::find_character_type+19C
  at src/game/world.cpp (1184): WORLD::parse_characters+2A4D
16:40:28.535 [core.assert] [fatal] ASSERT FAILED: src\game\character_db.cpp(1026): index < CT_NUM_CHARACTERS
16:40:28.535 [core.assert] [fatal] ASSERT FAILED: src\core\ca_libs\include\core_utils.h(2238): n < N
16:40:28.535 [core.assert] [fatal] ASSERT FAILED: src\core\ca_libs\include\core_dynamic_array.h(474): (0 <= i) && (i < used)
```

Other descr_strat script errors in that run (line numbers of the old strat):
```
line 692   The character record Lord Renaud is set as faction heir but is not in the family tree.
line 4093  The character record Bey Gzak is set as faction heir but is not in the family tree.
line 5651  The character record Count Guy is set as faction heir but is not in the family tree.
line 12578 The character record Jarl Orm is set as faction heir but is not in the family tree.
line 14207 The character record Knyaz Vladimir is set as faction heir but is not in the family tree.
line 22365 you have chosen an invalid tile(907, 645) for Taima (slave)
line 22898 you have chosen an invalid tile(900, 1237) for Nayati (slave)
line 23147 you have chosen an invalid tile(709, 1288) for Nahele (slave)
line 23358 you have chosen an invalid tile(1798, 1372) for Askook (slave)
```
Plus startup-only `descr_font_db.txt` script errors (lines 18-20) and ~40 trait-parsing warnings in
export_descr_character_traits.txt (lines 16970-19462). The Taima/Nayati/Nahele/Askook slave characters are no
longer in the live descr_strat, so that crash was probably fixed by a later install; this needs a fresh game run to confirm.

## 3. Live hashes (sha256, first 8)

| file | hash | expected | size | mtime UTC |
|---|---|---|---|---|
| GAME\script\modules\dlva_ai_reigns.nut | 824b8ee8 | 824b8ee8 ✓ | 370,849 | 12-04 03:49 |
| MOD\data\descr_campaign_ai_db_ex.xml | 6aaa6db8 | 6aaa6db8 ✓ | 1,735,874 | 12-02 11:10 |
| CAMP\descr_strat.txt | 781833e0 at 22:33Z → **57f504c4** by ~22:45Z | | 754,059 → 755,672 | 21:44 → 22:30 |
| CAMP\campaign_script.txt | cb7f9dc0 | | 102,440 | 12-04 21:48 |
| MOD\data\descr_sm_factions.txt | e3f510b7 | | 139,947 | 12-04 21:49 |
| MOD\data\descr_religions.txt | aed8b5dd | | 1,070 | 12-03 02:47 |
| MOD\data\export_descr_character_traits.txt | 0f8deee9 | | 1,139,069 | 12-04 21:49 |
| MOD\data\export_descr_ancillaries.txt | 89ea1bb9 | | 835,058 | 12-04 21:49 |

Another thread replaced descr_strat during this analysis. I re-ran steps 4 and 6 on 57f504c4 and got identical
faction-level results. The snapshot holds 57f504c4.

## 4. Coverage (identical on 781833e0 and 57f504c4)

- (a) **167** faction blocks (incl. slave). The AI db has 143 distinct `faction_ai_label` names. The nut DATA has 156 factions.
- (b) Missing or unknown ai_label: **0**.
- (c) Wave-2: **64/64** still carry `asc_type_<type>`.
- (d) Waking 8: every header pair matches the design. Several newer realms share these labels:
  makuria→makuria, damot, manden (religious mao); cumans (balanced genghis); hedjaz→hejaz, shewa (religious smith);
  persians (bureaucrat genghis); berbers→berbers, djenne (sailor genghis); utes, apachean, chichimeca (balanced mao).
- (e) **10** descr_strat factions are not in the live nut DATA (the nut has nothing that descr_strat lacks):

| faction | culture | religion | capital region | header | ai_label |
|---|---|---|---|---|---|
| duklja | greek | catholic | Kotor_Province | fortified smith | asc_serbia |
| estonians | eastern_european | pagan | Tartu_Province | balanced genghis | asc_lit |
| semigallians | eastern_european | pagan | Region_316_province | balanced genghis | asc_lit |
| prussians | eastern_european | pagan | Gepidae_Kome_Province | balanced genghis | asc_lit |
| perm | eastern_european | pagan | DLVA8_EA_Eastern_Highland_Fringe_01_Region | balanced genghis | asc_lit |
| mordvins | eastern_european | pagan | Boudini_Province | balanced genghis | asc_lit |
| damot | african | african | DLVA8_EA_Horn_01_Region | religious mao | asc_makuria |
| shewa | african | islam | DLVA8_EA_Horn_06_Region | religious smith | asc_hedjaz |
| manden | african | african | DLVA8_EA_Upper_Guinea_03_Region | religious mao | asc_makuria |
| djenne | african | islam | DLVA8_EA_Gold_Coast_Bight_01_Region | sailor genghis | asc_berbers |

(descr_strat has no religion lines. Religion is taken from descr_sm_factions.)

Full 167-row faction table: `steps4-5-57f504c4.md`.

## 5. Faiths

- descr_religions.txt defines 15: catholic, orthodox, islam, judaism, pagan, heretic, shia, oriental, tengriism,
  spirit, sun, protestant, african, ibadi, nestorian.
- Faiths used by the 167 factions (sm_factions): catholic 48, islam 41, spirit 26, orthodox 17, sun 12, african 7,
  pagan 6, oriental 3, shia 3, tengriism 2, heretic 1, ibadi 1.
- Faith names in the nut DATA: `DATA.faiths` = {pagan, spirit, sun, catholic, orthodox, islam, heretic}; `rel.faiths[]`
  in traits Fears*/Hates*/JihadHistory/AdoredByPope/CrusaderHistory and ancs hospitalgm/santiagogm/templargm/
  vlad_tepes/teutongm; ambition filters `rel:catholic`, `rel:islam`, `rel:orthodox`. DATA.factions entries have no faith field.
- **Live faiths that DATA does not know: shia (hamdanids, uyunids, uyunids_qatif), ibadi (nabhani), oriental (cilicia,
  makuria, zagwe), tengriism (cumans, mongols), african (benin, daju, damot, ife, kano, manden, soso)**; plus unused
  judaism, protestant, nestorian.
  Effect in code: `desired_type` switches to jihad_sultanate only on `rel == "islam"`, so shia and ibadi rulers never do.
  `rel:islam` ambitions skip shia and ibadi. Partner and same-faith checks compare religionId exactly, so shia and islam
  count as different faiths, and so do oriental and orthodox. Hates/Fears-faith quirks never target these faiths.
  Nothing crashes on an unknown faith; the faith simply has no effect.

## 6. Dry-run build

- `build_v7.py --runtime-db <live db> ...` → **SystemExit: `Installed AI database is not v4 or v6.2; stop and inspect`**.
  Live db sha256 `6aaa6db8e0f5d1c1d2ce15bdd826ff2a7307a7052aed5cd2a8a3fafb65b5afa6` is v7's own install output
  (INSTALL-RECEIPT "after"). INSTALLED_OK only holds 5b499684 (v4) and e104d814 (v4 + v6.2). out-v7 was not created.
- Extra run, done read-only and outside the brief: I fed build_v7 the pre-v7 backup
  `work\ai-personalities-1180-v7-20261202\backup-original\descr_campaign_ai_db_ex.xml` (e104d814) with the live
  campaign_script, writing to `out-v7-from-backup`. It passed: profiles_changed = the waking 8.
  The rebuilt AI db matches the live db except for line endings.
  The rebuilt campaign_script **lacks the 74 wave-2 `set_ai_personality` lines** (live lines 95-168, qara_khitai…uyunids_qatif)
  that v7.3's apply_wave2_labels added. A v7.4 build must keep them or re-add them.
- `build_reigns_v7.py --v7 out-v7-from-backup` with live strat, traits, ancillaries and sm_factions → **built, no problems list**:
  nut 375,240 bytes, `"nohorse": 38, "factions": 92` (the count of profiles; DATA.factions = 166).
  Compared with the live nut: it adds the 10 factions from 4(e) through label donors (`inherited_from`). It adds traits
  DLVA_Enduring, FaithSteward, Hegemon, HolyCitiesKeeper, ImperialCrown, MerchantPrince (prestige module) and 9 trait_levels.
  Five factions change only through propagated rivals and partners: hungary (+duklja partner), and moscow, poland,
  russia, teutonic_order (+estonians, mordvins, perm, prussians, semigallians as rivals).
  **The inherited designs are poor fits**, the same problem v7.3 fixed for wave 2:
  damot and manden get partners=byzantine_empire and rivals=ayyubids (from makuria); shewa gets rivals=jerusalem;
  djenne gets partners=abbasids, ayyubids and rivals=almohads; the 5 Baltic/Volga pagans are steppe_raider and treacherous
  with rivals=poland (from asc_lit); duklja gets serbia's profile (opportunist; partner hungary, rival byzantium).
- The build is not byte-deterministic: two runs differ only in the key order of DATA.faiths (set ordering).
- `simulate_v7.py out-reigns\...nut 10` (400 turns):
  - 70 living: temp 3, amb 3, pair 4, sig 1, distinct_sig_min 70, nohorse cavalry 0, distinct starts 9/10/10
  - 78 living: temp 3, amb 4, pair 4, sig 2, distinct_sig_min 77, nohorse cavalry 0, starts 9/10/10
  - 166 living: temp 5, amb 6, pair 4, sig 1, distinct_sig_min 166, nohorse cavalry 0, starts 9/10/10
  - Live nut for comparison: same at 70 and 78; at 156 temp 5, amb 6, pair 4, sig 1, distinct_sig_min 156.

## 7. Files

- `live-snapshot\`: descr_strat (57f504c4), descr_campaign_ai_db_ex.xml (6aaa6db8), dlva_ai_reigns.nut (824b8ee8),
  descr_sm_factions (e3f510b7), descr_religions (aed8b5dd), campaign_script (cb7f9dc0).
- `analyze_live.py` (steps 4-5), `steps4-5-781833e0.md`, `steps4-5-57f504c4.md`, `out-v7-from-backup\`,
  `out-reigns\`, `out-reigns-57f504c4\`, `simulate-out-reigns.txt`, `simulate-live-nut.txt`.

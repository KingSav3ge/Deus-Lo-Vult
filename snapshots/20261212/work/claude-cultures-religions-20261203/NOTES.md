# Cultures and religions (2026-12-03)

Plan doc: https://claude.ai/artifact/6b4LNscQsyFPiozx8GHSGE

Ian's answers (02:07Z): 1 faith list yes + extras (ibadi, nestorian); 2 tree test yes; 3 cultures yes (nativeindian, african, steppe); 4 "historical compromise" -> read as: Shia-ruled factions take `shia` (no Jihad, as historically), Sunni states stay `islam`; Shia shares in regions.

## Tree test
`python tools/tree_test.py apply` (game closed) patches whatever EDB is live: adds tree 129 `dlva_tree_test` (religion shia, 100 florins, 1 turn, any Old World city), 4 text lines, 10 icons copied from the synagogue.
Dry-run on a copy of live: EDB c579c2c6 -> 402bf8bb, rollback restores c579c2c6.
Pass = campaign loads, building appears and builds, Shia appears in that settlement's religion pie after a few turns.
`python tools/tree_test.py rollback` before any other EDB install (it refuses if EDB changed since).

## Faith stage (built, not installed)
`python tools/build_faiths.py <OUT>` builds from whatever is live (BASE_DATA env overrides): descr_religions (+african, ibadi, nestorian appended), lookup, text/religions.txt display names, 3 new pips (placeholders recoloured from sun/shia/oriental), descr_sm_factions religion lines from faction-faiths-1180.txt (26 live switches; new-slot ids apply once present), descr_regions via tools/region_faiths.py. Writes BASE.json (base hashes + new_files).
trial-stage/ = built on live (regions adc032a0). trial-stage/faiths-report.csv = per-region zone, majority before/after, rules hit, shares.
Majority after (954 settled): spirit 308, catholic 186, islam 153, african 91, orthodox 89, sun 68, tengriism 24, pagan 14, shia 9, oriental 7, ibadi 5.
Live data errors fixed by rule/name: Rus heartland pagan-majority placeholders (Moscow, Vladimir, Polotsk...), Volodymyr catholic, Bilyar orthodox (Volga Bulgaria -> islam 70), Nidaros pagan, Turku orthodox, Tartu catholic, 24 heretic + 228 pagan Americas.
Internal settlement ids are reused (internal Minsk = Turku): match names on display name only.
NOT yet: EDB temple retags/new trees (after tree test: temple_pagan -> sun; new trees for spirit, shia, oriental, african or repurpose), trait/ancillary Shia duplicates, cultures. Ship faction switches + regions + temples together (unrest if faction faith differs from temples/regions).
install_stage.py does not copy new files (pips): installer for this stage must also copy BASE.json new_files.

## Trait copies
tools/patch_triggers.py SRC OUT: copies every trigger with positive Character/TargetReligion islam -> _shia, _ibadi; orthodox -> _oriental. Live: 239 ancillary + 19 trait copies. Idempotent. Folded into build_faiths.py (step 6).

## Cultures (built as trial-cult/, not installed)
tools/clone_culture.py SRC OUT NEW PARENT [factions]: appends descr_cultures block (portrait_mapping = parent; keeps indices), adds NEW beside PARENT in every EDB factions list, ExcludeCultures lines, descr_offmap_models blocks, copies ui/PARENT (not portraits/cities) with #PARENT_ -> #NEW_, sets faction culture. Chain runs into one OUT; base hashes are split across CULTURE-*.json (union them).
Trial on live: nativeindian (96 EDB lists, 598 ui files), african (358 lists, 892 files), steppe (358, 892); 425 MB.
Faction assignments (from faction-faiths-1180.txt culture column): nativeindian etowah moundville santarem (+apachean, utes already); african makuria kanem ghana kilwa gao soso kano ife benin daju zagwe (none live yet: batch 1); steppe mongols cumans.
RISK: african/steppe are engine-new cultures (M2EX says uncapped, no doc on battle settlement folders). Needs a launch test incl. a settlement battle at a steppe/african town. nativeindian is a Kingdoms culture (low risk).
Install order: tree test -> faith stage (+EDB temples) -> cultures. Everything rebuilds on live at install (batch-1 lands first).
Ian 02:16Z: yes to open questions -> Zagwe + Makuria african culture; Americas heretic -> spirit/sun by zone.

## Faith leaders + holy wars (Ian 02:19Z go-ahead)
script/dlva_faiths.nut -> <game>/script/modules/ (shared M2EX squi folder; main.nut requires every module, errors are caught and logged "MOD FAILED").
Leader = faction of the faith holding the first seat (FAITHS table, region names); favour 0-10 per faction (::persistent.dlvaFaiths); holy wars for non-native faiths (declare by leader on a holy city held by another faith, AI join chance, DLVA_HolyWarrior for generals within 45 tiles, win on capture by the faith, fail at 24 turns, cooldown 16; event counter dlva_holy_war_<faith>). Screen: "Faiths" button top right (tabs Your Faith / Holy Wars / World); console sq ::dlva_faiths_toggle(), sq ::dlva_faiths_probe().
Traits DLVA_FaithHead, DLVA_FaithFavour (Anathema/Disfavoured/Favoured/Blessed), DLVA_HolyWarrior, DLVA_HolyVictor: faith-traits.txt + faith-traits-text.txt, inserted by build_faiths.py step 7 before the first Trigger; text in export_VnVs.txt.
API learned from GrimReality/AiExtended sources (Medieval 2 Total War Modding/features/source_modules/2bb54716e15c6e7b73cd/campaign/sub): fac.religionName, fac.characterRecordCount/characterRecord(i), rec.addTrait/removeTrait/traitLevel, rec.character.x/y, sett.religion(id), ::UI.canvas/onDraw/drawRect/hitRect/textColoured, ::persistent. Untested in game: no squirrel compiler here, so first launch = syntax test (check system.log for "[FAITHS] loaded" or "MOD FAILED [dlva_faiths]").
Not yet: holy-war recruit pools in EDB keyed on the event counter; AI anathema.

## Coordinator FYI 21:33Z
CK3 reference thread staged a descr_regions faith fix for 27 regions (work/ck3-reference/faith-fix-20261203, not installed). If this thread rebuilds descr_regions (region_faiths.py), re-run its fix_faiths.py on the new live file afterwards.

## 2026-12-04 staging (Ian: continue local work, stage only)
- Launch log 12:52-13:12Z (2026-12-03): 129 trees loaded, campaign ran. dlva_faiths failed to compile (438 shadowed local `w`); crash thread installed the fix 16:22 local (live f7f90468, synced to script/). tools/nut_lint.py (shadowing, brackets) + tools/nut_forward.py: module now clean.
- English text shadows root: text/english/religions.txt lacked african/ibadi/nestorian. Aging thread owns the VnVs english sync.
- stage-temples/ (tools/build_temples.py, reads live sm_factions; RE-RUN at install time, batch 3 + harmonize restore + placement batch 3 change live): removes tree test, gates 8 main temple trees by faith, new trees temple_shia(+castle) temple_ibadi temple_oriental(+castle) temple_african temple_spirit, temple_pagan -> sun, names in both export_buildings, english religions.txt, 9 descr_strat starting temples retyped. 129 -> 135 trees. Dry-run install+rollback OK on a copy. install_faiths.py now handles delete_files and only moves map.rwm for descr_regions.
- stage-cultures/ built on top of stage-temples (EDB base b1f90d21): nativeindian (etowah moundville santarem), african (11 factions), steppe (mongols cumans); 2426 new ui files. Rebuild after the temple install with clone_culture chain, then needs launch test incl. settlement battle.
- tools/temple_audit.py: lists factions without a temple of their faith.
- 2026-12-04 17:15Z rebuilt on batch-3 live (EDB e1552ce0, strat 0b0d990e, sm 3846094b): stage-temples EDB -> bfc4db72 (135 trees), strat -> bab01cb0; ball_court/temazcal/skull_rack/observatory retagged pagan->sun; batch-3 realms covered (5 Baltic/Finnic pagans on temple_velnias, damot+manden temple_african, shewa+djenne temple_muslim, duklja temple_catholic). English religions added by tools/add_english_religions.py after build_temples (build_temples doesn't do it itself). Dry-run install+rollback identical. stage-cultures rebuilt via sh tools/build_cultures_stage.sh (adds damot, manden to african).
- Install order: build_temples.py stage-temples; add_english_religions.py stage-temples; install_faiths.py stage-temples; then build_cultures_stage.sh; install_faiths.py stage-cultures.
- 2026-12-04 17:49Z temple stage INSTALLED on Ian's install: EDB bfc4db72, strat bab01cb0, english religions 48fbb7f4; backup-faiths-20261204-134907. Tree test gone. Cultures stage next (rebuild first).
- 2026-12-04 19:30Z Ian 'Eu5 culture work': tools/eu5_culture_audit.py -> eu5-culture-audit.csv (faction culture vs EU5 1337 culture of held regions via gfx tags). Proposed (awaiting Ian): nativeindian all 19 N. American spirit communities; african + djenne, shewa; steppe + volga_bulgaria, qara_khitai, sultan_shah; greek georgia, alania; southern aragon, toulouse; eastern bohemia. Leave crusader states, rum, khwarezm, mordvins, Armenian-pop emirates, carinthia, cumans.
- 2026-12-04 20:55Z Ian approved EU5 moves ('Culture groups can have art copied among them'). stage-cultures rebuilt on live (no longer stacked on stage-temples): nativeindian 18 (N. American; 4 S. American stay mesoamerican), african 15 (+djenne shewa), steppe 5 (+volga_bulgaria qara_khitai sultan_shah), greek +georgia alania, southern +aragon toulouse, eastern +bohemia. EDB bfc4db72->98438914, sm 3846094b->e3f510b7, 2422 new ui files. Not installed.
- 20:58Z rosters EDU companion folded in (tools/edu_culture_fix.py, EDU 88ebfdea -> 81b858af, 17 ownership lines +african, steppe); build_cultures_stage.sh runs it.
- 2026-12-04 21:00Z Ian wants finer, regional cultures (Spain = several Iberian cultures). Engine: culture is per faction only (squirrel has game.cultureName only). Proposed A regional culture tags as hidden resources (EuRex precedent) + script assimilation/screen, B more faction clones, C both; awaiting A/B/C. Draft regional-cultures-draft.csv: 967 settled, 102 without EU5 culture, 460 EU5 cultures / 116 groups -> must group further; hidden-resource cap (vanilla 64) under M2EX unproven -> needs a launch test like the tree test.
- 2026-12-04 21:45Z Ian chose C (regional + faction cultures). tools/regional_cultures.py -> regional-cultures-1180.csv: 77 regional cultures (EU5 folded, 1180 fixes: Al-Andalus/Balearics andalusi, Khwarezm, Anatolia, Merv...), 954 on-map settled regions tagged, 98 orphan entries untagged. Iberia: castilian, leonese, galician_portuguese, catalan, aragonese, basque, andalusi.
- stage-regional-tags (tools/build_regional_tags.py, rebuild on live at install): EDB hidden_resources 49 -> 127 (rc_* + rc_check last), test tree dlva_rc_test (needs rc_check; 136 trees), descr_regions resource lines + rc tags (LF file), text both copies, synagogue icons. EDB bfc4db72->e5e6f8d8, regions 724ae7c5->c79f22f4. Cap test: Regional Culture Test buildable in own cities = >64 hidden resources OK. Then: remove test tree, add effects (regional units/unrest/assimilation/Cultures tab via nut table).
- 21:35Z Ian: reuse base tags to fit 64. Audit: 14 of 49 tags used nowhere; 23 live in regions (atlantic, rfrankfurt9, 18 lm_*, rich_res_1-3); 12 (america 23 EDB lines, metropolis 20, desert, 9 wonder r* tags) are in EDB conditions but on NO region = dead conditions (America buildings never unlock). Switched to pair encoding: rcg_1..9 x rcs_1..9 (culture = group AND slot), dropped 8 RTW/guild leftovers -> 59 declared, no cap test/test tree. stage-regional-tags EDB bfc4db72->(hidden line only), regions 724ae7c5->fa1d003a.

## 2026-12-04 21:28Z coordinator note
Map stage7 (awaiting Ian) adds Yerevan, Gelon, Hu to descr_regions and removes Hano plus two Arctic fill pairs. Whichever installs second: rerun regional_cultures.py (regenerates the CSV from live descr_regions, nearest-centroid fill) THEN build_regional_tags.py on live. Check the new regions get sensible tags (Yerevan should be armenian; add FIX entries if the nearest-centroid guess is wrong).

## 2026-12-04 21:44Z Ian approved all staged installs (cited via coordinator): order map stage7 -> cultures (+EDU fix) + regional tags rerun -> aging. Wait for coordinator "stage7 live", then rebuild on live and install. Dead america/wonder tag fix may go in if staged and checked.

## 2026-12-04 ~22:00Z combined stage
stage-combined = cultures (rebuilt on live: EDCT base df9b4fb9 careers v2, sm 3846094b, EDU 88ebfdea, EDB bfc4db72) + regional tags (descr_regions base 7a2cf12c stage7, 954 regions; Wasteland skipped) stacked via EDB_SRC env in build_regional_tags.py. CSV regenerated (old in backup-religion-tests/regional-cultures-1180.pre-stage7.csv). Install via install_faiths.py was blocked by auto-mode classifier; asked Ian for "install" in thread.

## Orders batch 1 (staged)
script/dlva_orders.nut (lint clean): counters dlva_teutonic_hospital/founded (1190/1198, Catholic Acre), dlva_sword_brethren (1202, Catholic Koknese/Tervete/Tartu), Kulm grant 1226-1260 via settlement.changeOwner(teutonic_order,true) on first Catholic AI host of Bydgoszcz/Danzig/Calisia(Plock)/Konigsberg(Wizna) + create_unit garrison + war on Prussian owner (UNPROVEN: does changeOwner revive a dead_until_resurrected faction with no character? test sq ::dlva_orders_test_emerge() on a throwaway save), dlva_livonian_branch 1237, dlva_levant_lost 1250+, tokus_end_knights_templar 1307 (France alive+Catholic, +8000), dlva_nizari_end (Qazvin taken by Tengri/mongols 1256+). tools/build_orders_stage.py: EDB Teutonic chapter levels + event_counter dlva_teutonic_founded 1, Hashishim pools + not dlva_nizari_end. stage-orders built on stage-combined EDB; REBUILD on live after combined installs.

## 2026-12-04 22:53Z local 17:52 INSTALLED stage-combined (Ian typed Install in thread)
backup-faiths-20261204-175256. EDB bfc4db72->cd8588e6, cultures 3aab93f2->c87f6526, sm 3846094b->e3f510b7, EDCT df9b4fb9->0f8deee9, ancillaries c69e8107->89ea1bb9, offmap a54af908->dc444864, EDU 88ebfdea->81b858af, descr_regions 7a2cf12c->08593679, 2422 new UI files. No map.rwm present. stage-orders rebuilt on new live (base cd8588e6), NOT installed.

## Art gap found after install
African and Steppe (cloned from middle_eastern) lack 137 building pictures whose middle_eastern art lives only in vanilla packs (farms, castle, city_hall, guilds...). tools/culture_art_gap.py measures; tools/build_culture_art_fix.py copies from tests/native-20261113-installed650-01/game/data (unpacked vanilla) -> stage-culture-art, 1006 new files, parity with middle_eastern. Install blocked by classifier pending Ian "install". nativeindian has no gap.
INSTALLED 2026-12-04 18:29 local: stage-culture-art (1006 new files), backup-faiths-20261204-182941. Gap now 0.

## Guild batch 2 staged 12-04
tools/build_cultural_guilds.py -> stage-cultural-guilds: merchants/masons/theologians open to mesoamerican+nativeindian (9 levels), 14 EDG triggers 0900-0913 (markets, palaces, ball courts, pyramids), 108 text lines (culture names for meso/native/african/steppe), 54 art files from middle_eastern. Not installed. stage-orders and this both edit EDB: install one, rebuild the other.

## Handoffs from coordinator 22:32Z
- virgin_soil hidden_resource + epidemic effect (Mod Features tech diffusion; 59/64 slots used, 5 free)
- Reformation and colonial-mission event scripts, design https://claude.ai/artifact/GkpTmT8Dx8tHnKiWmHuuNv
- African spheres: Arabized north, central jungle, south, east coast, west coast

## 22:34Z map stage9 live (strat 57f504c4). Stage10 coming: 16 region splits + 18 wasteland folds (descr_regions, map_regions, strat). After it lands: rerun regional_cultures.py + build_regional_tags.py (EDB hidden line already has rcg/rcs -> script exits "regional tags already declared"; need a descr_regions-only retag mode).
build_regional_tags.py now has a retag-only mode (auto when rcg/rcs are declared): strips old rcg/rcs from each resource line and re-adds; dry run on live = no diff (idempotent). After stage10: py -3.13 tools/regional_cultures.py regional-cultures-1180.csv; py -3.13 tools/build_regional_tags.py stage-regional-retag; install.

## 2026-12-04 18:41 local INSTALLED stage-cultural-guilds (backup-faiths-20261204-184154) then stage-orders (backup-faiths-20261204-184155, dlva_orders.nut in game script/modules). Neither touches EDCT/EDAN/strat/EDU.

## Stage10 retag staged: stage-regional-retag (base descr_regions c767b8d9), 9 resource lines change (restored regions get their own culture). FIX added: Hanover low_german, Timisoara magyar, Copper Inuit arctic. Awaiting Ian install.
INSTALLED 18:45 local stage-regional-retag: descr_regions c767b8d9->1e73dce6, backup-faiths-20261204-184534.

## 23:01Z map stage11 staged: Montferrat, Brandenburg, Chimor copy parent rc tags. After install: rerun regional_cultures.py + build_regional_tags.py retag; check Brandenburg (low_german in 1180 under Albert the Bear) and Montferrat (north_italian), Chimor (andean).

## African spheres staged 12-04 (aligned with dlva_tech tech-1180.txt)
tools/build_african_spheres.sh -> stage-african-spheres: east_african (from african: kilwa zagwe shewa damot makuria), north_african (from middle_eastern: almohads berbers fezzan), african stays West+Sahel; central/south have no factions (regional tags only). Bases: cultures c87f6526, offmap dc444864, sm e3f510b7, EDAN 2a8c3720, EDB 93b7e26e, EDCT f65e90e2, EDU live; 2818 new files incl 503 pack art for north_african. Takes cultures 10 -> 12; recommend a launch with 10 first. New tools: edu_culture_pairs.py; finish_cultures_stage.py takes stage dir arg.

## Staged 12-04 late: stage-missions (dlva_missions.nut from script/dlva_missions.template.nut via tools/build_missions_stage.py; Reformation 1515+ needs dlva_tech press; 94 Protestant-zone regions by rc high/low_german czech english norse sami finnic baltic; 308 Americas regions; religion share setter probed among st.setReligion / setReligionShare / region.setReligion; readers st.religion / religionShare / getReligion) and stage-virgin-soil (tools/build_virgin_soil.py: hidden 60/64, growth -4 happiness -3 on 10 core levels). M2EX.exe embeds API docs: give_settlement console, faction spawnArmy/createCharacter, settlement setGuildStanding, change_population_religion (faction-wide), set_religion, faction_emerge, dump_docudemon console writes docs to documentation/.

## stage-late (tools/build_late_stage.sh): virgin_soil EDB + dlva_missions.nut + dlva_orders.nut v2 (changeOwner then give_settlement fallback; spawnArmy leader Hermann Balk with Ritterbruder via ::units.indexOf + ::Enum.CharacterType.namedCharacter on an adjacent tile). API ref: work/m2ex-capabilities/api.d.nut.20261031 (settlement.religion(id)/setReligion(id,v) confirmed). Ian updated to Dec 4 M2EX build. Rebuild at install (Factions batch 4 touching EDB).

## INSTALLED 12-04 22:13 local stage-late: EDB 35e2e9ab->7031ccb9 (virgin_soil 60/64), dlva_missions.nut + dlva_orders.nut v2; backup-faiths-20261204-221346.

## INSTALLED stage11 retag 22:31 local: descr_regions b834a175->bef23e99, map.rwm moved, backup-faiths-20261204-223138.

## 12-05 UI compat: new M2EX build removed ::UI; Mod Features compat layer dlva_00_ui_compat.nut. Source dlva_faiths.nut: ::UI. -> ::dlvaUI., ::EX.fonts -> ::dlvaUI.fonts (pre copy in backup-religion-tests). orders/missions use no UI. Rebuild on live after their fix installs.

## INSTALLED 12-04 22:57 local agent portraits stopgap (540 new files), backup-faiths-20261204-225722. Art request in stage-agent-portraits/ART-REQUEST.txt.

## Voices stage (2026-12-05) — STAGED stage-voices (tools/build_voices.py)
- Source: Sources/DLV 6.0/DLV 6.0/data. DLV's voice files = vanilla + additions: units_voice +86 unit blocks (DLV units incl. Flemish, Irish, Georgian, Lithuanian, dismounted orders), stratmap_voice + East_European Princess (mp3s exist in base Voice3).
- Built as NEW mod files: M2EX base file + DLV's added blocks at DLV's positions; DLV's deletions (elephants, AS bombards, Afghan javelins, Polish Nobles) NOT carried. 85 unit blocks + 1 type block. Princess header indent normalised (DLV had 14 spaces; broke first parse).
- Missing-unit refs are tolerated (base already has 48 refs to units not in EDU).
- DLV sounds/Voice.dat|idx, audio.dat|idx are 24-byte empty SND.PACK stubs: nothing to restore. Log: SOUND_DB open text=1 events_pack=0, so loose text is read; mod data/sounds/Voice pack "loading error" warning is harmless.
- descr_sounds_accents.txt: 18 culture-led moves (steppe->Mongolian; Toulouse/Brittany/Hainaut/Antioch/Tripoli->French; Aragon/Spain->Mediterranean; Wales->Scottish; Bulgaria/Bohemia/Sweden/Iceland/Kalmar/Greenland->East_European). Faction thread's build_slots appends new factions by template, compatible.
- Install: python tools/install_faiths.py stage-voices (rebuild first if accents changed).
- INSTALLED 2026-12-05 04:05Z (accents 71e99057->5b2d532e, backup-faiths-20261205-000457).

## Archive 2026-12-05 04:10Z
Moved 14 installed stages, trials, tree-test-backup and backups up to 20261204-184534 to D:/DLVA-archive/work-2026-12-superseded/claude-cultures-religions-20261203 (rollback for those: run install_faiths --rollback from there). Kept backups 221346+ and stages african-spheres + voices.
TEXT RULE (12-05): text now lives only in data/text/english; edit english only (old tools wrote root + english; fix TXT_P lists before reuse).

## Native voices (2026-12-05) STAGED stage-voices-native (tools/build_voices_native.py)
Kingdoms Uncompromised data/sounds/Voice.dat+idx (104 MB, SND.PACK v5, 739 Native recordings) as mod sounds/Voice pack; Native accent sections appended to units (713 files), stratmap (419), soldier (489, new file on M2EX base); accent Native = 41 mesoamerican+nativeindian factions (off Mongolian). KU Irish/Welsh/Jerusalem/Antioch accents reuse English/Scottish/French samples: not carried. All referenced samples verified present in KU Voice.idx or base banks.
- Native voices INSTALLED 04:16Z (accents 3898e4c1, units_voice 1fe82b9b, strat b6a7deb7; backup-faiths-20261205-001605).
- African spheres INSTALLED 04:16Z on Ian "Install all", WITHOUT the 10-culture launch check (12 cultures now): cultures efd8d69a, EDB f981a3fe, EDAN ba08047a, EDCT 1ff51078, offmap e6022c65, sm_factions 569ce289, EDU 94f22bb0; 2971 new files; backup-faiths-20261205-001627. FIRST ROLLBACK CANDIDATE if launch fails.

## Faith councils INSTALLED 2026-12-05 19:17Z (stage-councils, Ian "Go and install")
dlva_faiths.nut a3031671 -> e80506c5 (backup-faiths-20261205-151730, .before copy). Councils elect leaders for 13 faiths (priest piety votes, x2 at seats/holy; fallback holdings+favour), Orthodox Emperor confirms top 3, protector+tribute for factionless faiths (judaism, nestorian, heretic, protestant until a state exists), war kinds holy/mandate(tengri)/flower(sun)/none. Council tab in Faiths panel. Lint only; not launch-tested.

## Culture mechanics STAGED 2026-12-05 19:40Z (stage-culture-mechanics, Ian "Go")
game-script/modules/dlva_cultures.nut (new, Culture page "Ways of Your People") + 7 traits (tools/build_culture_mechanics.py on EDCT ec0f93fd, english VnVs 7540c5c3). Install: python tools/install_faiths.py stage-culture-mechanics (rebuild first if EDCT/VnVs moved). Changes from proposal: Saharan caravans = per peaceful north_african/african pair (no caravan-town region names on the map); steppe winter pastures = town population (unit max size not readable).
INSTALLED 19:24Z: dlva_cultures.nut a3fce891, EDCT ec0f93fd->cbd9307c, VnVs 7540c5c3->d10c5c21, backup-faiths-20261205-152418.

## Quirrel fix STAGED 12-05 20:30Z (stage-quirrel-fix): cultures forward ref (dlva_cultures_resolve moved above onTurn) + ::rand -> require("math").rand helper in cultures and faiths. Launch 15:55 local: cultures MOD FAILED, faiths loaded. ui_compat also failed (not ours).
Quirrel fix INSTALLED 20:26Z: cultures e25c236e, faiths 6f232c23, backup-faiths-20261205-162551.

## 12-07 pre-launch check
tools/quirrel_check.py (forward use, base, delete, bare ::rand): 0 findings on all 20 live modules (incl. Codex 12-06/12-07 edits: faiths 277cb208, cultures 7402a3a1). 11 faith+culture traits before first Trigger in live EDCT with english text; 35 faith seat regions exist. FOUND: cultures create_unit used Mamluks/Mutatawwi'a for factions outside EDU ownership (15 middle_eastern lack any mamluk type): STAGED stage-culture-units (cultures 7402a3a1 -> 23b8e679, per-faction MAMLUK_UNIT/RIBAT_UNIT from culture-units.json).

## Culture depth (12-07, proposed; waiting on Ian "go")
culture-depth/rc_to_ck3.csv: 77 regional cultures -> CK3 cultures (ethos/traditions/MAA) or hand traditions (Americas, Nilotic, Central African). Plan: tradition -> EDB effects gated on rcg/rcs pair; cultural MAA -> recruit pools only for owners in EDU ownership; culture-clash unrest fading with turns held (squirrel); Culture page lists ruled regional cultures; tag the 98 untagged regions.

## Culture depth STAGED 12-07 ~23:10Z (stage-culture-depth, tools/build_culture_depth.py on live EDB d190dd07 -> dd9fa460, nut dlva_culture_depth c3c4cb20)
77 rc: ethos + <=3 CK3 traditions as EDB effects on all 10 core_building/core_castle levels (gated rcg/rcs), 76 cultural regiment pools (levels 2+, owners from EDU ownership), new dlva_culture_depth.nut (Peoples of the Realm page, culture clash +1 turmoil/yr for 20 yrs outside family). REPORT.txt lists every culture. Install: python tools/install_faiths.py stage-culture-depth.

INSTALLED 12-07 23:24Z: culture-units (cultures 23b8e679, backup-faiths-20261207-192417) + culture depth (EDB dd9fa460, depth c3c4cb20, backup-faiths-20261207-192424).

## Depth pass 2 STAGED 12-07 ~23:55Z
- stage-faith-ways (tools/build_faith_ways.py): dlva_faith_ways.nut 646cf4ac (Ways of the Faith page, order 7; one practice per faith), 4 traits DLVA_Pilgrim/SkyFavour/PerkunasBlessing/SpiritGuide. EDCT cbd9307c -> 207c0bf9, VnVs 6245ecfa -> 3b727de9.
- stage-culture-depth v2: all 77 rc with 3 traditions + regiment (~fillers in rc_to_ck3.csv, samoyed Woodsmen, plains fixed), rc_desc.txt portraits on the Peoples page. EDB dd9fa460 -> 2104fb27, depth nut c3c4cb20 -> 483ed2cb. Builder lifts the live earlier build via culture-depth/added-lines-<hash>.txt. v1 kept in stage-culture-depth-v1.
- faith ways rebuilt 12-08 ~03:00Z on EDCT 09be3ba1 -> f53245be (VnVs 6245ecfa -> 3b727de9 unchanged). Culture depth v2 still on EDB dd9fa460 (live).
- faith ways INSTALLED 12-08 02:58Z (EDCT f53245be, VnVs 3b727de9, nut 646cf4ac, backup-faiths-20261207-225730). Depth v2 held for Builds EDB install.
- depth v2 INSTALLED 12-08 03:06Z on merged-roster EDB 4d1ed465 -> bc4e9cfa (live pools kept, effects only + 4 samoyed pools), nut 483ed2cb, backup-faiths-20261207-230524. Americas Bowmen still a live owned type (40 owners); only mexica/tarascans map to Aztec Archers.
- stage-missions-regions 12-08 20:56Z: removes 3 dead regions from dlva_missions (verify #10), built on verify scriptfix missions 88db62fa -> 3cb1392f. Install only once live missions == 88db62fa: python tools/install_faiths.py stage-missions-regions.
- missions regions INSTALLED 12-08 21:10Z (missions 3cb1392f)
- stage-faith-trace 12-09 (tools/build_faith_trace.py on live): faiths 41e3499e -> 0dce0b9a (turn-0 election/protector log, per-turn summary, isLeader()/isHeir() fix, holy war 0.08->0.03, max 2 wars, joiners within 220 tiles, max 4), faith_ways 77bfc4bd -> 4827e238 (per-turn summary). WHAT-TO-LOOK-FOR.txt.
- faith trace INSTALLED 12-09 02:33Z (faiths 0dce0b9a, faith_ways 4827e238)
- stage-music-ebii 12-09 (tools/build_music_ebii.py): 7 CC BY-SA 0 A.D. tracks (Omri Lahav) as sounds/music/0AD_*.mp3 into middle_eastern STRATMAP_SUMMER; descr_sounds_music 2fed9eb0 -> df2496b6; CREDITS-EBII.md. Waits for Ian test + install.
- music EBII INSTALLED 12-09 17:03Z (music df2496b6, 7 x 0AD_*.mp3, CREDITS-EBII.md also copied to mod root, backup-faiths-20261209-130227)
- 12-12 local: stage-metropolis STAGED (tools/build_metropolis.py): `metropolis` appended to 56 regions, descr_regions bef23e99 -> cd3c7c4a, list in stage-metropolis/CITIES.md. Nothing else changes. No American regions (EDB `or hidden_resource metropolis` lines may skip the culture check). Install: python tools/install_faiths.py stage-metropolis (moves map.rwm). america/desert/9 wonder tags only proposed.
- 12-12 local: Ian "stage it all together" -> stage-region-tags STAGED (tools/build_region_tags.py), supersedes stage-metropolis: metropolis 56, nine wonder tags, america 228 (by map position, excludes the 78 native-tagged Central Asian strip regions + Greenland), desert 116 (>=50% painted desert). descr_regions bef23e99 -> 842c4475, 389 lines. america also switches on DLV's +8 happiness/law/loyalty at every wall level (DLV had it in 9 regions): flagged to Ian. Install: python tools/install_faiths.py stage-region-tags
- 12-12 local: tools/edb_region_tag_fix.py (run after build_region_tags.py) adds the EDB half. 14 `or` lines (armourers, farms+3, camps) repeat `and factions {..} and event_counter governor_present 1` after each `or` term, truth-table proved; NO parentheses (no M2TW source mod uses them in EDB, engine support unknown). Two ready stages, install ONE: stage-region-tags (america +8, EDB 61b29261 -> c570ea44) or stage-region-tags-b1 (america +1, EDB -> d24ef654). Same descr_regions 842c4475.
- 2026-12-13 01:52Z stage-region-tags-b2 INSTALLED on Ian's "+2" (america +2): EDB 61b29261 -> ccd7b348, descr_regions bef23e99 -> 842c4475, backup-faiths-20261212-215213. Not yet launched. +8 and +1 stages superseded.
- 2026-12-13 02Z merge plan step 5 (music): stage-music-merge STAGED (tools/build_music_merge.py), descr_sounds_music df2496b6 -> e0291f50, add only, 25 mp3s (56 MB): 18 Kingdoms tracks via VKU (15 Americas) + 7 Aeranis_WI tracks from BCBuff pack. Full tag inventory: music-merge/inventory.csv (tools/music_inventory.py). NOT staged: Tsardoms (255, mostly commercial recordings: Vangelis Alexander, Enya, KCD, Civ, Ensemble Organum...; supersedes music-tsardoms/PLAN.md), other ~184 untagged BCBuff tracks (origin unknown), 3 Aeranis_RJ (Rajput, no Indian music type). Install: python tools/install_faiths.py stage-music-merge
- 2026-12-13 02:15Z stage-music-merge INSTALLED on Ian's "install": music e0291f50, backup-faiths-20261212-221527, CREDITS-MUSIC.md in mod root. Not yet launched.

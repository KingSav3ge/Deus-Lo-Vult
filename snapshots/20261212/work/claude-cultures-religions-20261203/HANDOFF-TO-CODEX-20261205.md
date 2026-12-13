# Handoff from Claude to Codex: cultures, religions, guilds, orders, voices

Written 2026-12-05 19:10Z by Claude (thread "Expand cultures and religions"), for Codex to write up as repository documentation.

## A. Repository record (proposed entry for `AGENT-HANDOFF.md`, newest first)

```text
## 2026-12-05T19:10Z — Claude — cultures, religions, guilds, military orders, voices
Status: released-partial
Baseline: 1bce76fa19d85157ad148284a803ee1ee5e90bb1   Branch: none (no repository edits)   Head: 1bce76fa19d85157ad148284a803ee1ee5e90bb1
Changed: no repository files. All work went straight into the Steam install
  (mods/Deus_Lo_Vult_Ascendance_Beta_1180/data and <game>/script/modules), each install
  on Ian's own "install", with a backup and a hash-guarded rollback (tools/install_faiths.py --rollback <backup>).
  Builders, stages, receipts and NOTES.md: Documents/DLVA/work/claude-cultures-religions-20261203.
Checks run: offline only. Every stage was rebuilt on live, and its base hashes were checked at install;
  installed files were read back by hash. nut_lint.py was run on dlva_faiths/orders/missions. Native voice samples were checked against the Voice.idx files.
Not verified: no battle, save/reload or end-turn checks by me. Ian's 12-05 09:37-09:45 local launch (Castile, turn 1 end,
  AI turn, autosave, clean exit) covered the 11 cultures, faiths, temples, guilds, orders and missions
  (all nuts loaded). Native voices were installed after that launch and have not been heard in game.
  Holy wars, faith leaders, Kulm/Teutonic emergence, Reformation and colonial missions have not been seen firing.
Open issues: see section C.
Next step for the next agent: write the documentation in section B into the repository (docs/ or systems-integration),
  carrying the live hashes in section D. Then reconcile the repository source with the live install; the repository
  does not have any of this yet.
For Codex to record in Forge: work item "Cultures + religions expansion": installed, partially runtime-observed
  (launch 12-05 09:37 local, turn 1 clean). Validation: campaign-start + end-turn observed by Ian on the 12-05 build;
  battle and save/reload not observed.
```

## B. What to document (the details)

### Religions (14 active)
- Declared in `descr_religions.txt` (live aed8b5dd): catholic, orthodox, islam (Sunni), shia, ibadi, oriental (Miaphysite), church_of_the_east (Nestorian), judaism, pagan (now Baltic/Finnic/European pagan), tengriism, spirit (Native North American), sun (Mesoamerican/Andean, former meso "pagan" moved here), african, heretic, protestant (Reformation only).
- Ian's call (12-03): Shia factions use `shia` and lose the Jihad, because Jihad is hardcoded to `islam` and crusades to `catholic`. That is a deliberate historical compromise.
- Per-faction religions are in descr_sm_factions. Region shares are in descr_regions `religions` lines, which the map thread owns; I only edit those lines.
- Script: `script/modules/dlva_faiths.nut` adds faith heads, a favour trait and scripted holy wars for non-catholic/islam faiths with their own screens. Traits DLVA_FaithHead/FaithFavour/HolyWarrior/HolyVictor are in EDCT.

### Temples
- Main temple trees are gated by faith for all factions. There are 7 new faith trees (shia, ibadi, oriental, nestorian, tengri, spirit, african); the meso trees moved to sun, and 9 starting temples in descr_strat were retyped. english religion names come from add_english_religions.py.
- Launch evidence: 135 and more EDB trees load (12-04), so the 128 cap does not apply under M2EX. The EDB is now about 152 trees after the DLV-cut restore.

### Cultures (11 declared in descr_cultures)
- Before this work: northern_european, southern_european, eastern_european, middle_eastern, greek, mesoamerican (plus nativeindian, which was half-built).
- Added or completed: nativeindian (completed), african (West coast + Sahel), steppe, east_african (kilwa, zagwe, shewa, damot, makuria), north_african (almohads, berbers, fezzan). EU5-audit faction moves between cultures are in NOTES.md.
- Earlier messages said "12 cultures"; the live file declares 11.
- New cultures are clones made with clone_culture.py: they copy ui, settlement and offmap models plus the EDB/EDU culture lists. build_culture_art_fix.py fills building pics from the parent culture, and edu_culture_pairs.py adds the culture to every unit line that has the parent culture.
- Regional (sub-faction) cultures: 77 EU5 cultures encoded as hidden-resource pairs rcg_N + rcs_M (9x9 grid; the order is in regional_cultures_list.py and is append-only). There are 59 hidden resources plus virgin_soil (60 of the 64 cap). Rerun build_regional_tags.py in retag-only mode after any map change.

### Guilds and military orders
- Cultural guild names sit on the shared guild trees (EDB supports per-culture and per-faction level names), so the mesoamerican, nativeindian, african and steppe cultures now get guilds.
- `dlva_orders.nut`: Teutonic chapter gate (`dlva_teutonic_founded`), Hashishim gate (`dlva_nizari_end`) and v2 leader spawn. The Kulm emergence through changeOwner has not been proven; test it with `::dlva_orders_test_emerge()` in the console.
- `dlva_missions.nut`: Reformation (protestant) and colonial missions.

### Voices
- `descr_sounds_accents.txt` (3898e4c1) has 18 culture-led accent moves and the new `accent Native` for 41 mesoamerican and nativeindian factions.
- The DLV 6.0 unit and strat voice additions are restored on top of the M2EX base files.
- The Native recordings come from Kingdoms Uncompromised: mod `data/sounds/Voice.dat` + `Voice.idx` (SND.PACK v5, 739 samples). There are Native sections in units_voice, stratmap_voice and a new soldier_voice. The other KU accents (Irish, Welsh, Jerusalem, Antioch) only reuse English, Scottish and French samples, so I didn't carry them.

### Standing rules from Ian (record these)
- ROCSS and Kingdoms Uncompromised are donors for everything, the same as DLV and base.
- Game text lives only in `data/text/english`. Some older builder tools (build_faiths.py, build_temples.py and the TXT_P lists) still write to root text, so fix them before reusing them.

## C. Open issues
1. Native voices have not been heard in game yet. Check system.log for `sounds/Voice` loading errors.
2. The fixes thread installed fixes for the priest-type assert for the north/east African cultures (character.cpp 7544) and for the 432 rejected non-catholic FactionStanding lines (12-05 17:55Z, work/claude-six-fixes-20261205). Neither has been launch-tested.
3. Holy wars, faith leaders, Kulm emergence, Reformation and missions: none has been seen firing.
4. The guild plan batches 3-4 (new guild trees, HQ levels with units) are still not built. Knights of Rhodes and Nizari still need faction slots.
5. Dead EDB hidden-resource tags (america, metropolis, desert, the wonder r* tags) are unresolved.
6. African agent names were reported in the 12-05 assessment.

## D. Live hashes at handoff (sha256, first 8)
descr_religions aed8b5dd · descr_cultures efd8d69a · descr_sm_factions 569ce289 · descr_regions bef23e99 · EDB 5b7ead60 (later threads) · EDU 284c23f5 · accents 3898e4c1 · units_voice 1fe82b9b · stratmap_voice b6a7deb7.
The latest backups are backup-faiths-20261205-001605 (Native voices) and backup-faiths-20261205-001627 (African spheres). Older backups are in D:/DLVA-archive/work-2026-12-superseded/claude-cultures-religions-20261203.

## Paste-ready summary for Ian to carry to Codex

```text
Handoff from Claude to Codex — cultures, religions, guilds, orders, voices (2026-12-05 19:10Z)
Repo: KingSav3ge/Deus-Lo-Vult main 1bce76fa19d85157ad148284a803ee1ee5e90bb1, unchanged by Claude (no branch).
All work is installed in the Steam mod only, with backups and rollbacks. Builders and notes are in
Documents/DLVA/work/claude-cultures-religions-20261203; full details are in HANDOFF-TO-CODEX-20261205.md.
What's live:
- 14 religions (shia/ibadi/oriental/nestorian/tengri/spirit/sun/african added; Shia gets no Jihad, by Ian's choice).
- Faith-gated temples (7 new trees).
- 11 cultures, including east_african and north_african, plus 77 regional cultures as rcg/rcs hidden pairs.
- Cultural guilds; dlva_faiths/orders/missions nuts.
- Native accent from Kingdoms Uncompromised for 41 American factions.
Observed: Ian's 12-05 launch, turn 1 clean with all nuts loaded. Not observed: battle, save/reload, holy wars,
Kulm emergence, Reformation, Native voices.
Live hashes: religions aed8b5dd, cultures efd8d69a, sm_factions 569ce289, accents 3898e4c1.
Please: write this up as repository docs and bring the repo source in line with live.
Forge: record the work item as installed and partially runtime-observed.
Ian's rules: ROCSS + KU are donors for everything; game text lives in data/text/english only.
```

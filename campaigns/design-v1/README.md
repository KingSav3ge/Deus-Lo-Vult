# Nine-campaign design specifications

Current accepted years: **1066,1096,1185 / 1220,1280,1337 / 1378,1428,1444**. Ian accepted1428 replacing1415. Exact dates and engine seasons are still unselected. These specifications are design/research inputs, not native scenarios.

The tested research-input baseline is `e39441e0552e20cfdfa2eb29151af509b75e2e60`. Publication is based on newer main `c8881a316448547b57436c8ca2e889a7af652ec4`; all19 existing context blobs remain exact, preserving the English naming integration. The earlier PR9 is merged and its branch was removed. This successor preserves that history, the canonical1180 fixture, native/map assets, AI profiles, default overlay and all existing research/failed receipts.

## Opening recommendations

| Year | Campaign | Recommended phase | Main focus |
|---|---|---|---|
| 1066 | Crowns and River Cities | After Harold's coronation, before the main invasions | North Sea and Channel |
| 1096 | Roads to Jerusalem | Before principal expedition departures | Anatolia and Byzantine approaches |
| 1185 | Black Sea Crossroads | Before the Norman campaign and principal succession crises unfold | Black Sea, Balkans and Caucasus |
| 1220 | The Eastern Storm | Before the Bukhara/Samarkand captures within1220 | Transoxianan oases and steppe approaches |
| 1280 | Gold and the Western Sea | Before the principal Castile–Granada frontier campaign | Represented Sahel and Saharan links |
| 1337 | Northern Frontiers | Before the Aquitaine confiscation phase | Baltic and Polish–Lithuanian frontier |
| 1378 | Lords of the Steppe | Earlier1378 with competing Jochid authorities and an unfolding papal crisis | Volga–Black Sea and Rus' |
| 1428 | War for the Valley | Before Azcapotzalco's defeat and before assuming a completed Triple Alliance | Basin of Mexico |
| 1444 | Contested Empires | Before the main ratification/campaign and Ottoman abdication phases | Balkan–Danubian theatre |

Recommendations are proposed phase choices, not accepted dates. Each alternative changes which claims, governments, forces and relationships need reconstruction. See `campaign-details.json` for faction priorities, three theatres per campaign, setup decisions, six starting-state research fields and player-directed strategic goals.

## Data and political identities

`rosters.json` carries364 actor/research identities and1590 year-memberships. Core/regional candidates, constituents, frameworks, conditional entries and research reserves are distinct. The pool exceeds the current93-entry native fixture in some years; no general engine capacity, slot allocation or simultaneous playability is certified. Shared crowns retain member governments; no composite and constituent may receive duplicate ownership automatically.

`1428-valley-evidence.json` adds seven scoped claims and seven access-qualified sources. Coyoacan, Xochimilco and Chalco receive separate review rows. Xochimilco's circa1428 defeat and circa1430 reconquest accounts remain unresolved; they may concern distinct campaigns. Coalition formation, military victory and later tribute/control are separate matters. The Tovar source is an institutional caption of a retrospective image, not a manuscript transcription or exact-date witness. The Barlow PDF timed out; indexed excerpts do not count as full critical-edition comparison. INAH's Chalco full page/PDF returned403; indexed text is retained as limited evidence.

`place-review.json` carries20 read-only locality reviews. Some Mesoamerican province IDs and settlement labels name different places. For example, `Chalco_Milli_province` carries `Tututepec_Altepetl_settlement`. This is a semantic/coordinate review gate, not proof of corrupt geography. No string match becomes historical ownership, and no map workstream files are edited.

## Build and checks

```sh
node tools/build_campaign_design.mjs . /absolute/path/to/empty-output
node tests/test_campaign_design.mjs . /absolute/path/to/new-test-output
```

Use Node18 or later. The builder reads an exact24-file contract: four design JSON inputs, current crosswalk/registry/source catalogue,16 unchanged research packets and its own source. It rejects missing inputs, invalid joins, unexpected years, unresolved-date promotion, invented native fields and forced historical outcomes. Outputs are nine inert JSON dossiers and an exact input/output hash inventory. Failed validation writes no complete dossier set. Generated dossiers are not installable game files.

The67 observed checks include24 required-input deletion probes, malformed data/relationship/chronology cases, output-path guards and two byte-identical builds. Read `campaigns/audit/batch-030-design-validation.json` for actual outcomes. These are new design-tool checks, not the old Python suite or independent receipt-guard clearance. Native editor/campaign/battle/end-turn/save-reload observations remain not_run.

## Earlier1415 review inventory

The legacy `config/campaign-bookmarks.json`, production Python review builder, nine old review scenarios and their1415 research receipts are deliberately preserved for exact historical replay. The accepted design selection above supersedes1415 for future campaigns. Migrating that old inventory to1428 requires a separate compatible source change and full existing Python regression/build checks; they could not run here because no working Python interpreter or managed cloud executor was exposed. Do not advertise the old inventory as the revised nine-start native setup.

## Next bounded work

1. Qualify the selection migration while keeping1415 evidence as historical context.
2. Compare the1428 Indigenous annals/critical editions and resolve local Basin of Mexico identities against coordinates.
3. Research starting rulers/holdings/diplomacy/armies for chosen opening phases; do not populate native state from a document's title or a battle's calendar date.
4. Resolve Sahelian, Caribbean and North American local actor reserves and actual native slots. Keep exact source-access and date uncertainty visible.

## 1066 — Crowns and River Cities

**Setup decisions:** England and Normandy cannot be merged before the chosen conquest phase. Norwegian royal tenure, a claim to England and an actual expedition are different facts. North American centres need local political reach rather than modern ethnic borders.

**Strategic goals (design):** Secure a durable crown and viable regional settlement without requiring a historical winner. Build North American regional influence through local routes and neighbours, not assumed contact with Europe.

- **rulers:** Reuse the succession/Norman–Norwegian packets; query the chosen phase for crowned ruler, claimant and commander separately.
- **holdings:** Reconstruct English earldoms, Norman authority and dated local North American catchments; do not apply current1180 owners.
- **diplomacy:** Separate succession claims from active war; research Scandinavian, Scottish and Welsh relationships.
- **armies:** Research actual mustering and fleet readiness by phase; leave strengths, unit lists and start positions null.
- **institutions:** Witan, earldoms, ducal vassals and distinct Indigenous governing arrangements need dated scope.
- **religion:** Keep Latin Christian institutions and local Indigenous traditions distinct; no uniform culture/religion conversion from conquest.

## 1096 — Roads to Jerusalem

**Setup decisions:** Crusading contingents are expeditions, not territorial Jerusalem/Antioch/Edessa/Tripoli factions. Shared León–Castile and Aragon–Navarre crowns retain constituent identities. Normandy's crusading pledge and Portugal's county grant need chosen-phase treatment.

**Strategic goals (design):** Establish or defend a viable eastern foothold through campaign choices. Keep Iberian and local Middle Eastern powers viable outside the crusading storyline.

- **rulers:** Distinguish home rulers, papal legates and contingent commanders; establish actual1096 tenures before assignment.
- **holdings:** Reconstruct Byzantine/Rum and Syrian boundaries; later Crusader possessions cannot be backdated.
- **diplomacy:** Research Byzantine passage agreements and regional rivalries; common religion is not automatic alliance.
- **armies:** Represent several historically dated contingents; avoid one instantly assembled crusader army or invented troop numbers.
- **institutions:** Papal instruction and legatine authority are different from direct papal government of every expedition.
- **religion:** Research local Christian/Muslim institutions and communities; do not assign territorial sovereignty by confession.

## 1185 — Black Sea Crossroads

**Setup decisions:** Bulgaria is conditional on the rebellion phase, not a full-year pre-existing state. Cyprus under Isaac is distinct from the later Lusignan kingdom. Acre charters and regency attestations do not themselves certify universal continuous government.

**Strategic goals (design):** Maintain or expand a Black Sea/Caucasian regional power through local alliances and defence. Navigate succession and truce politics without a compulsory historical collapse.

- **rulers:** Query Baldwin IV/Baldwin V, regency and Byzantine succession against the chosen phase; research Georgia/Cilicia separately.
- **holdings:** Separate Norman operational gains from durable sovereignty; resolve Cyprus and Bulgarian emergence geographically.
- **diplomacy:** Research truce clauses and local dependencies rather than calendar-triggered Ayyubid/Frankish war.
- **armies:** Identify documented expedition and garrison locations; no automatic sack, victory or ruler death.
- **institutions:** Royal minority/regency, charters, imperial offices and Georgian/Cilician institutions require separate evidence.
- **religion:** Preserve Latin, Greek, Armenian and Muslim institutions without equating religious identity to control.

## 1220 — The Eastern Storm

**Setup decisions:** Distinguish a city's siege/capture from full durable control of a region. Mongol western expedition does not require off-map Chinese/Mongolian heartlands. Earlier khutba or office reports do not certify1220 allegiance or blanket religious change.

**Strategic goals (design):** Defend, evade or exploit the invasion through actual routes and surviving centres. Let regional powers survive or form alternative coalitions without scripted Mongol victories.

- **rulers:** Separate commanders, dynastic sovereigns and local governors; resolve Muhammad/Jalal al-Din transition before assignment.
- **holdings:** Compare critical chronicle editions for Bukhara/Samarkand and surrounding towns; selected boundary changes ownership candidates.
- **diplomacy:** Research local negotiations, surrender terms and dependencies individually; no forced universal resistance or submission.
- **armies:** Reconstruct surviving columns/garrisons by phase; no inferred strengths from later battle narratives.
- **institutions:** Urban religious offices, provincial government and Ayyubid branch institutions need distinct evidence.
- **religion:** Institutional intervention and khutba allegiance are not population-wide conversion.

## 1280 — Gold and the Western Sea

**Setup decisions:** 1280 is retained; do not pre-split Naples and island Sicily from the1282 revolt. Mali's presence does not establish one precise ruler or its later maximum borders. A defeat involving an order does not automatically dissolve the order or erase every local holder.

**Strategic goals (design):** Build a viable Sahel–Maghreb or western Mediterranean power through regional connections. Make frontier recovery and political survival possible without preordained battle results.

- **rulers:** Prioritise critical Mali regnal chronology and individual Maghrebi dynasties; do not adopt a speculative exact Mansa.
- **holdings:** Establish represented Sahelian towns and Maghrebi/Iberian frontiers; current labels/owners are not historical proof.
- **diplomacy:** Research tribute, cross-strait intervention and shared-crown relations by date.
- **armies:** Reconstruct frontier forces and order assets independently; no troop totals inferred from casualty traditions.
- **institutions:** Separate Santiago/other order offices, fiscal directives and reported later appointments.
- **religion:** Different Islamic dynastic institutions and local Christian/North African communities require regional detail.

## 1337 — Northern Frontiers

**Setup decisions:** Sweden and Norway share a monarch but retain separate kingdoms. Aquitaine confiscation is not automatic French occupation of every English-held town. No Serbian Empire, Duchy of Milan or intact Ilkhanate is backdated into1337.

**Strategic goals (design):** Build durable Baltic influence or defend a contested regional position. Resolve Anglo-French claims through play without mandatory historical war duration or conquest.

- **rulers:** Verify grand-princely/royal tenure and order leadership; Novgorod is not a monarchy with an invented king.
- **holdings:** Research Baltic fortresses, Mazovian divisions and Gascon occupation separately from nominal claims.
- **diplomacy:** Prioritise Gascon Rolls and local instruments; formal acts and actual war/occupation require separate fields.
- **armies:** Research local levies, order contingents and garrisons; no standing full-strength armies by assumption.
- **institutions:** Military orders, town governments, feudal jurisdiction and royal councils are distinct systems.
- **religion:** Separate pagan Lithuanian political authority, Christian subjects and order institutions; no confession-based automatic war.

## 1378 — Lords of the Steppe

**Setup decisions:** Mamai's military authority is not a khan's title or possession of the entire Jochid realm. Kalmar and the later Burgundian Low Countries bloc are not already established. Serbian/Bulgarian successor states must remain distinct instead of a single medieval national state.

**Strategic goals (design):** Consolidate a sustainable regional authority amid competing claimants. Allow Muscovite, Lithuanian, Tverian, Jochid and Caucasian alternatives without fixed historical winners.

- **rulers:** Separate Jochid claimants, effective commanders and regional princes; resolve chronology before assigning one Horde ruler.
- **holdings:** Research rival regional centres and tribute catchments; do not infer a single fixed frontier for mobile confederations.
- **diplomacy:** Distinguish tribute, dynastic relations, alliance and direct administration; record papal obedience separately.
- **armies:** Reconstruct specific military followings and logistics; no forced Kulikovo or later unification outcome.
- **institutions:** Papal petitions, issue dates and curial acts do not prove reception, enforcement or local compliance.
- **religion:** Rival papal obediences remain within overlapping Latin Christian communities, not two automatic territorial religions.

## 1428 — War for the Valley

**Setup decisions:** A coalition, a formal alliance and control of former Tepanec dependencies are separate steps. Coyoacan resistance and disputed Xochimilco chronology prevent a single date-only annexation sweep. Chalco's later conflicts cannot be backdated into complete1428 annexation. Hussite coalitions in Europe remain active regional candidates;1428 is not a relabelled1415 setup.

**Strategic goals (design):** Overthrow, preserve or replace regional hegemony through chosen coalitions. Keep Purépecha, Maya and other Mesoamerican states viable without a compulsory Triple Alliance victory.

- **rulers:** Compare Itzcoatl's accession traditions, Texcoco restoration/claim and Maxtla's authority without inventing day-specific tenure.
- **holdings:** Audit Basin of Mexico coordinates and semantic crosswalk identities before assigning any native town.
- **diplomacy:** Separate tributary relations, military coalitions, alliance membership and independent local government.
- **armies:** Research separate altepetl forces and lake/land routes; no invented regiment lists, strengths or ceremonial-war API.
- **institutions:** Research member governments and tribute distribution; union/federation mechanics remain an unimplemented design.
- **religion:** Represent distinct local ritual institutions without reducing political identities to a single 'Aztec religion' ownership rule.

## 1444 — Contested Empires

**Setup decisions:** Poland/Hungary's shared crown is date-dependent; Lithuania has a separate government. Murad's command at Varna and Mehmed's sovereign title are not automatically the same role. Serbian restoration and League of Lezhe formation require chosen-phase treatment. Neither later Chalco subjugation nor Mayapan's disputed end is a fixedJanuary ownership change.

**Strategic goals (design):** Build a durable Balkan or Black Sea position through diplomacy and campaigning. Allow regional survival and alternative coalitions without forced Varna or Constantinople outcomes.

- **rulers:** Separate Ottoman sovereign, military commander and diplomatic issuer; verify Wladyslaw's tenure and Casimir's Lithuanian government.
- **holdings:** Reconstruct Serbian restoration and disputed fortresses city by city; avoid nominal treaty claims becoming actual possession.
- **diplomacy:** Compare Murad's document, reciprocal ratification, oath and reception evidence; no universal peace date inferred.
- **armies:** Research crusading/Ottoman contingents and surviving garrisons for selected phase; no forced Varna defeat.
- **institutions:** Royal minorities, rival claims, military leagues and restored governments need separate records.
- **religion:** Religious leadership and crusading claims do not automatically align every polity or transfer its subjects.



## Current geography-first order

Read `docs/GEOGRAPHY-FIRST-WORK-ORDER.md`: geography/topography qualification precedes location qualification, which precedes faction territorial assignment. Historical research may proceed independently. This candidate moves no towns or ports and finalizes no ownership.

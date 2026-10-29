# DLVA project handoff — current reconciliation, 2026-10-29

This is the integration handoff for **Deus Lo Vult: Ascendance**, built on DLV 6.2 for Medieval II: Total War — Kingdoms with M2EX. It reconciles the user's older features-chat handoff with the delivered v8 checkpoint and the workstream assignments below. The attached handoff is preserved as source material; its old upload-repair commands are not current work instructions.

## Workstream ownership

| Workstream | Design owner | Expected handoff to integration |
| --- | --- | --- |
| AI personalities | [Personality development chat](https://chatgpt.com/s/cx_6ae34f9af4148191ae4aab3ecc821b57) | Profiles, behavioral rationale, canonical faction/era mappings, source references and validation results |
| Map regions | [Region development chat](https://chatgpt.com/s/cx_6ae34faf93588191bea0348703c9f68e) | Versioned native rasters, region definitions, stable ID crosswalks, settlement/port coordinates and geographic evidence |
| Map fixes | [Active map-fix chat](https://chatgpt.com/s/cx_6ae3b0dd70f48191b70e004bf2c117e0) | Native file or commit handoff against an identified baseline; systems religion migrations are applied after geometry reconciliation |
| Faction registry | [Faction registry chat](https://chatgpt.com/share/6ae35068-be4c-83e9-a516-ea6891a90785) | Canonical identities, dated phases, aliases, predecessors/successors, constituent relationships, citations and uncertainties |
| Systems and integration | This development workspace | DLV/M2EX source audits, engine adapters, campaign systems, event implementation, cross-file integration and regression evidence |

These are the user's routing decisions. Linked conversations do not automatically synchronize with this workspace. Their current content is not imported merely because a URL is recorded. Changes should arrive as a versioned file set or reviewable repository commit, with the baseline identified. The integration workspace checks consistency and raises concrete conflicts; it does not silently redesign another workstream's accepted output.

The registry supplies historical identity and chronology; the map supplies physical regions and crosswalks; the personality workstream supplies behavioral preferences. Those are separate inputs. A culture label does not establish a sovereign state, a region label does not establish a medieval capital, and a personality preference does not require a scripted conquest.

## Current delivered checkpoint

| Item | Verified v8 state |
| --- | --- |
| Standalone archive | `downloads/ascendance-geography-factions-v8.zip` (clean repository package) |
| Archive SHA-256 | See `downloads/ascendance-geography-factions-v8.zip.sha256`; original v8 source archive: `f1ea0615f38013ff7e081d70f239048854d838f3362082f43238a5dd96615878` |
| Active campaign | `Ascendance_Editing`; **editor placement dataset, not a complete playable campaign** |
| Canvas | 2762 × 1520; existing geography translated 432 tiles east |
| Faction entries | 93, including the technical rebel entry |
| Custom personality profiles | 109; definitions and active AI XML preserved from v7 |
| Region definitions / city markers | 1803 / 1781 |
| Assigned regions / physical ports | 547 / 608 |
| Geographic district catalogue | 482 districts; most new districts await political assignments |
| Preserved placements | All 545 previous town payloads; two new Innu subdivisions inherit their existing owner |
| Reference registry / formation designs | 351 research rows / 33 designs; these are not 351 engine factions or implemented formations |
| Validation | 58 current integration checks; original baseline had 40 data and 16 archive checks |
| Runtime status | Windows GUI, installed M2EX capacity, campaign loading and gameplay untested |

The current geography includes two unassigned Ife and Benin core districts approved as the default map, plus the restored northern North American/Alaskan and Greenland footprints, Hawaiian islands, California/Baja coast repairs, coastal depth bands and expanded African coverage. The support sources include the compatible Americas proposal and all 121 Europe/Africa source districts, refined for size, travel distance and substantial detached components. This does not imply that the entire real-world continents or every historical polity are represented.

Original named donor terrain is protected; modern elevation and Köppen guidance improve the new/study terrain. These are broad physical/ecological guides, not reconstructions of exact 1180 climate, vegetation or glacier boundaries. Greenland's interior ice and the Northwest Passage remain inaccessible. The original river, trade and fog layers are retained after translation; a detailed new river network remains work to do.

Current evidence: `validation/workstream-handoffs-integration.json` and `reports/workstream-handoff-receipt.json`. Original pre-split baseline evidence: `reports/v8-integration/independent-validation.json`, `reports/v8-integration/source-package-archive-validation.json`, and the checkpoint's `manifest-standalone.json`, `NEW-GEOGRAPHIC-REGIONS.csv`, `CAMPAIGN-SUPPORT-POLICY.json` and `reference-only/current-v8/`.

## Chronology and support policy

- Major historical content and development: through **1780**.
- Minimal event-support scope: through **January 1, 1800**.
- Play is intended to continue beyond those dates. Neither support cutoff is a scripted campaign stop.
- Current scenario: `1180 summer`, `timescale 0.50`, technical `end_date 9999 winter`. The distant end date avoids a deadline at the support cutoffs; unlimited engine-calendar behavior is not verified.
- The historical database covers 1000–1799. The earlier **1000, 1180, 1320 and 1548** dates were rough intervals and now serve as registry research snapshots. They are not fixed campaign-start requirements. Future bookmarks should use significant historical turning points; no playable bookmark has been selected. The installed summer 1180 dataset is an editing fixture.

The user’s examples—Norman invasion (1066), First Crusade (call/departure context, 1095–1096), Western Schism (1378) and Fall of Constantinople (1453)—are candidate anchors, not selected starts. For each, choose before/during/after the event and reconstruct that world state. See `config/campaign-bookmarks.json`.

The 1800 date describes intended support coverage, not completed event content. Exact daily historical dates need an explicit mapping to the engine's seasonal turns. The research calendar, scenario calendar and support horizon must remain distinguishable.

## Feature requirements retained from the older handoff

The design remains a **dynamic alternative-history sandbox**: history establishes the starting conditions; player and AI actions determine outcomes. Both use the same eligibility rules. Existing functional DLV mechanics should be understood and retained where suitable. New systems must not force historical conquests, defeat, religious conversion, annexation or state dissolution just because a date arrives.

| System | Current evidence and implementation boundary | Next deliverable |
| --- | --- | --- |
| Historical Event Director | No integrated DLVA director delivered in v8; native DLV monitors are source material, not proof of a new director | Eligibility, outcome, persistence and diagnostics contract; verified engine adapter |
| Chronology Manager | Research snapshots and support policy exist; event-based bookmark selection and daily-date conversion are pending | Turn/date mapping and event windows for agreed bookmarks |
| Region Registry | v8 definitions, markers and district CSV exist; a shared event-facing registry is pending | Stable tags, connectivity and versioned old-to-new ID mappings |
| Political Simulation | Installed identities, dated research and formation designs exist; runtime formation/revival/vassalage are unimplemented | Verified succession, consolidation, fragmentation and identity-transition primitives |
| Religious Simulation | Legacy and donor data require audit before extension | Conditional religious conflict, reform and conversion rules |
| Economic Simulation | DLV economic/logistical behavior needs source-to-runtime tracing on the new map | Trade, agricultural, population and recovery effects with regional variation |
| Military Development | Faction unit/building completeness and recruitment remain runtime gates | Regional prerequisites, modernization, logistics and invasion support |
| Maritime Simulation | Offline sea routes and port approaches pass; contact systems are pending | Exploration eligibility and conditional contact without automatic conquest |
| Diplomatic Development | Personality profiles and faction mappings exist; they do not implement political transformations | Registry-backed strategic interests, claims, alliances and reactive choices |
| Cultural Development | Cultural/geographic references exist; culture is not treated as a single territorial state | Regional identity, resistance and assimilation designs |
| Historical Objectives | No new adaptive mission system is established by the map release | Objectives based on actual faction and world state |
| Testing and Diagnostics | Offline validators exist; game start/save/reload evidence is missing | Runtime fixture, event trace, persistence and AI/player parity checks |

The archived handoff mentions civil-war activation, recruitment references and Aztec recruitment as investigation targets. They are **not confirmed defects in the current checkpoint**. Prior source analysis distinguishes Historical and imperial scripts; finding a missing write in one campaign variant does not prove another variant is broken.

M2EX release identification remains a gate. Earlier source evidence records the supplied executable SHA-256 `4a4e204658a80067be9af737e4357a67b9109dc284f0c8df78acc12163cd408d`; its release channel and match to available documentation remain unverified. Lua/Squirrel interfaces, dynamic faction creation, identity replacement and persistence must be checked against the actual installed build. Do not substitute EOP APIs or assume runtime province creation.

## Event model — proposed architecture

The following are logical contracts, not installed engine code:

1. **World-state adapter:** query existing factions, current owners, rulers/claims, religion, economy, technology and actual geographic access. Unsupported queries/effects must be reported explicitly.
2. **Chronology and registries:** resolve dated identities, canonical faction IDs, region tags and permitted event windows against the selected start and map version.
3. **Eligibility evaluation:** pure, inspectable checks. Record why an event qualifies, is deferred, is suppressed or becomes invalid. Historical dates define windows/pressures rather than guaranteed territorial outcomes.
4. **Outcome planning:** construct the intended effect set and recheck its prerequisites immediately before applying it. Apply the same rules to AI and players.
5. **Execution and persistence:** use verified native commands or an inspected extension adapter. Track an event-instance/cycle ID, participants, pending effects, completed effects and resolution. Save/reload must not cause duplicate activation. Engine support for reliable effect journaling must be proven before irreversible transitions are enabled.
6. **Diagnostics:** log rule version, campaign/map/registry version, event instance, relevant state, decision, attempted effects and outcome. A diagnostic explanation is preferable to a partially applied formation.

| Class | Purpose | Constraint |
| --- | --- | --- |
| A — external world event | External physical/historical cause, e.g. the Samalas eruption reference | Regional consequences depend on actual world state |
| B — historical pressure | Invasion, migration or epidemic pressure | No automatic conquest or guaranteed victory |
| C — conditional historical event | Political, dynastic or religious development | Requires relevant circumstances, not its year alone |
| D — emergent alternative history | New consolidation, union, successor or collapse | Must follow valid campaign conditions |
| E — reactive event | Response to an actual achievement or world change | React to the real actor and date, not a predetermined historical victor |

Every event specification should identify its canonical ID/version, class, timing window, geographic scope, participant eligibility, prerequisites, alternatives, suppression/revalidation rules, effect capabilities, repeat/cycle policy, persistence fields, sources and acceptance cases. Examples in the old handoff are design leads requiring historical and technical verification, not already approved executable events.

The eight event families retained are Mongol expansion; Black Death and recovery; crusading/religious conflict; dynastic succession; consolidation/fragmentation; technological and military change; Atlantic exploration/contact; and environmental/agricultural crises. Regional effects should vary. European contact must not imply inevitable European conquest, and represented civilizations should develop independently until actual connections create interaction.

## First systems prototype: Anatolia–Byzantine frontier

The older handoff selects **Dynamic Political Transformation** as the first systems prototype. Existing Spain/constituent-revival designs remain valid backlog material; this selection does not erase those requirements.

1. Pin the actual DLV Historical sources, chosen M2EX executable and a runtime-test campaign. Identify which legacy mechanics can be reused. The v8 placement dataset lacks the complete armies/characters/runtime setup needed for a game fixture.
2. Obtain region tags from the region workstream, dated identities and constituent relationships from the registry, and relevant preferences from the personality workstream. Do not invent permanent region lists while proposals are changing.
3. Prove read-only faction/ownership/date queries, deterministic eligibility diagnostics and save-linked event state before implementing political effects.
4. Build a small scenario fixture that can express Turkish consolidation, Byzantine recovery, continued fragmentation, dominance by another eligible actor, and collapse of a dominant power. Outcomes follow current conditions; no historical victor is forced.
5. Start with an engine-supported reversible effect. Gate real identity conversion, new faction emergence, territory transfer and player-control migration on separate capability tests.
6. Test player/AI parity; missing prerequisites; prerequisites disappearing while pending; eliminated or already-active factions; simultaneous eligible actors; duplicate turn callbacks; save/reload before and after execution; and an unavailable effect. No invalid case may produce a partial political transition.

## Integration order and acceptance

1. **Source/runtime audit:** identify the actual engine build and verify the DLV mechanics relevant to the prototype. Preserve source scenarios and compare intended changes rather than replacing whole scripts from a donor.
2. **Registry contracts:** agree versioned faction identities, region tags, chronology, aliases and crosswalks. A handoff includes its source/base hashes, changed IDs/files, evidence and limitations.
3. **Read-only director and persistence fixture:** prove state queries, event-window mapping, duplicate prevention and save/reload with diagnostics.
4. **One conditional political prototype:** enable only verified effects and run the positive, negative, failure and persistence cases above.
5. **Expand event families and systems:** add regional economy/religion/military/maritime interactions incrementally, then balance long campaigns.

Implementation claims must distinguish source evidence, proposed design, offline validation and successful engine testing. No gameplay module, new event chain or additional starting scenario is installed by this documentation handoff. The cleanup retains v8 active data exactly. The current standalone ZIP is repackaged from this clean tree; its checksum differs from the original package because legacy provenance copies were removed and current documentation was added.

## Superseded items in the received handoff

- **GH007/archive-upload triage:** resolved as a retrieval dependency. The 675,956,240-byte support archive was retrieved and matched SHA-256 `ad55cbcf142de19cafdbd3fa98af7ef9c55768a8c50ecd9a6b07e31e59f172d0`. The regional proposal ZIP was also verified and integrated. No new email change, amend, force-push or archive re-upload is needed from that old instruction list. An older checksum-deletion question does not establish a present repository defect.
- **Older geographic status and counts:** use the v8 manifest and actual current rasters, rather than v4/v7 counts or old map crops. World_a remains provenance; an untouched raw source map is not the current edited checkpoint.
- **1630 or 1780 campaign end:** superseded by the separate support-policy dates above and the distant technical end-date setting.
- **Four fixed January 1 starts:** superseded. Those dates are research snapshots; event-based bookmarks remain provisional. Current installed data starts in summer 1180 as an editor fixture.
- **All desired systems already functional:** not established. Registry records, personality variants and formation designs do not implement runtime switching, revival or a complete event simulation.

Source records: `docs/references/feature-handoff-receipt.json`, `config/project-workstreams.json`, `config/dlva-feature-backlog.json` and `reports/map-workstream-status.json`. Older development notes remain available as dated historical context.

The registry/editor baseline is in `historical-registry/editor-baseline/`; the received personality workbook and CSV tables are in `Ascendance_AI/matrix/`. The registry remains version 0.2.0 with 351 research IDs, and installed AI settings are unchanged. These handoffs preserve the difference between engine actors, historical identities, editing districts and implemented runtime systems.

## Broader systems integration started

The isolated `integration/reconciliation-v2` branch builds an offline-verified native candidate from V8 commit `13669ae` and donor review commit `958aa017`. It registers twelve religions, generates seven new/custom TGA symbols, adds three smithing guild chains and the Tengri Mongol temple, and installs nineteen guild declarations with 310 dependency-resolved triggers. Fourteen guild programs remain in quarantine. Forty-two inherited incomplete belief distributions were normalized with explicit user approval.

The military, character, script and sound records are catalogued for continued integration with their dependency/alternative reports. Conflicting V8 records remain authoritative. This does not establish the full event director, runtime political simulation, a playable campaign, or complete asset-path integration. See `integration/reconciliation-v2/README.md`.

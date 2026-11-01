> Selected for Source Edition 2026.10.31.6: c3 Windows file/source gates and Ian’s user-observed map/English-label check passed. The final bookkeeping successor preserves the exact native/editor payload; exact final-source Windows run and canonical sync remain separately scoped. The original owner-branch review below is preserved as provenance.

# Plain-English faction display names: isolated candidate

Baseline: confirmed Source Edition 2026.10.31.5 commit `e39441e0552e20cfdfa2eb29151af509b75e2e60`. Branch: `dlva/factions/display-names-20261101`. This owner-branch candidate does not assign a new combined main edition. The opened Windows testing source remains untouched. A later main publication requires its own edition and successor qualification.

Ian requested basic English for both the short name and formal polity name, with the realm represented rather than its rulers’ origin: **England - Kingdom of England**. The existing Factions & Personalities owner (`01a18eec-24f6-747c-9014-8368387860da`) supplied read-only source proposals against this exact baseline, relayed by Benni. The 28 reviewed conventional title mappings are adopted with inherited chronology and evidence limits. This is not new historical certification or an assertion of contemporary official self-names.

## Separate consumer values

| Stable key | Roster/registry display label | Native primary value | Native short (`ST_`) value | Expected key-prefixed editor projection |
| --- | --- | --- | --- | --- |
| england | England - Kingdom of England | Kingdom of England | England | england - Kingdom of England |
| france | France - Kingdom of France | Kingdom of France | France | france - Kingdom of France |
| spain | Castile - Kingdom of Castile | Kingdom of Castile | Castile | spain - Kingdom of Castile |
| timurids | Georgia - Kingdom of Georgia | Kingdom of Georgia | Georgia | timurids - Kingdom of Georgia |
| venice | Venice - Republic of Venice | Republic of Venice | Venice | venice - Republic of Venice |
| milan | Lombard League | Lombard League | Lombard League | milan - Lombard League |
| poland | Poland - Piast Principalities | Piast Principalities | Poland | poland - Piast Principalities |
| dlva_caddo | Caddo Communities | Caddo Communities | Caddo Communities | dlva_caddo - Caddo Communities |

The editor projection is an inference from Benni’s inspection of the supplied image and the Windows owner’s read-only localization values: the old image showed technical key + hyphen + stored value, while the values themselves lacked those prefixes. This writer did not inspect the image or editor implementation. No successor rendering is claimed. Native values therefore contain only the formal title or plain-English exception, never the composed roster display label. A regression rejects `England - Kingdom of England` as the stored native value.

The editor may expose `spain`, `timurids` or `dlva_*` technical keys. They remain immutable. Source display values cannot claim to hide or rename that prefix, so the editor can show `spain - Kingdom of Castile` and `timurids - Kingdom of Georgia`. This is a documented consumer limitation; no editor/configuration modification or invented CLI flag is introduced.

## Exact implementation scope

- Two native files change: `data/text/expanded.txt` and `expanded_geo.txt`, plus their two English runtime-overlay copies. Only values at exact actor and `ST_` actor keys change. All keys, unrelated duplicate-key sequences, UTF-16LE BOM, tabs and each original mixed/LF newline are preserved. No character-title/role templates are rewritten.
- Three roster presentation files change display values, preserving UTF-8 BOM/CRLF and every other column byte by exact inverse reconstruction. Source aliases, 93 native IDs/slots and AI labels are unchanged.
- `config/faction-display-names.json` keeps basic/formal/description/native/composed values separate, all 93 actor mappings, review provenance, supported context and a typed legacy-display/search alias layer. Former display text is not added to attested historical alternate_names.
- `historical-registry/faction-display-view.json` exposes all 366 stable research IDs. Only 28 reviewed dated-context display labels are composed; all other canonical English research names remain unchanged pending separate presentation review. Canonical JSON/CSV/workbook/crosswalk/source references/classifications/chronology are byte-identical. Many-to-many actor links do not make every historical record the current actor.
- Nine scenario records have no faction display fields to rewrite. Their IDs, nine null dates/seasons, 54 null starting-state fields, native blocking, and all scenario/ownership bytes remain unchanged.
- Native/overlay hashes and derived current AI display exports are refreshed honestly. Other 389 native files and every raster, height, region, marker and scenario are unchanged. The old all-391-unchanged statement does not apply to this naming candidate.
- Map proof verifiers recognize a bounded naming delta only after exact inverse reconstruction to the seven pinned source files and checks of IDs/aliases/references/chronology. Original map proofs and pixel hashes stay unchanged; this is not a blanket exclusion of text edits.

## Exceptions and unresolved titles

The [65-row review list](../validation/faction-naming/review-list.csv) distinguishes complete conventional English names, technical categories, community/descriptive exceptions, later emergence and unresolved formal titles. These are not 65 new formal state names. Formal fields remain null rather than manufacturing kingdoms.

- Milan remains the English translation **Lombard League** of its current display; league/commune/duchy scope is held. The conflicting commune roster note and separate DLVA-0365/0366/0084 identities remain.
- Poland uses **Poland - Piast Principalities**, explicitly an aggregate description with formal_name null. It is not a Kingdom of Poland at the 1180 fixture.
- Cilicia, Novgorod, Rum, Ayyubid scope, Aragon, Ireland/Wales, Lithuania and later-emergent actors retain plain-English basic/complete descriptive labels while unsupported formal-title choices stay held.
- Holy Roman Empire, Byzantine Empire, Almohad Caliphate, Papal States, military-order/community labels and Independent Sovereignties can be complete nonduplicating exceptions. Technical rebels are not one historical polity.
- Bohemia uses Duchy, Serbia Grand Principality, Bosnia Banate and Florence/Siena Commune in this reviewed context. Later kingdom/empire/duchy phases remain separate research records.
- No one label is assigned to all nine unknown historical starting dates. Every mapping explicitly denies universal bookmark applicability.

## Qualification boundary

The confirmed `e39441e` map/factions load result is user-reported and belongs to that frozen source. This successor needs its own source checks and later safe Windows update/editor confirmation. Windows synchronization/reload is controlled by the sole Windows owner after saved/closed state. Native gameplay remains unqualified; the Windows WinError1314 symlink-fixture gate and runtime-identity ChangeTime boundary remain. No new ZIP, geography change, Forge change or source-library import is included.

## Adversarial source checks

Nineteen naming regressions include coherent output/hash rebuilds with control/line-separator labels, wrong basic realm, duplicate-prefix native values, changed keys/slots/aliases, malformed alias dictionaries, unauthorized formal titles, all-bookmark claims, stale views, BOM/newline loss, unrelated localization key changes, native manifest changes and attempts to redirect the restoration contract into non-display keys or source-alias columns. Reviewed basic names and formal titles are bounded source-review inputs; machine checks do not establish general historical truth or infer language from arbitrary prose.

# DLVA English copyedit and coverage ledger

December 5, 2026 · Source-only draft based on the retained English overlay. This packet supplements the published DLVA writing pass. It contains original replacement values and a key ledger. No complete game text tables are included.

## Files

- **DELTA.tsv** contains proposed text keyed by English filename. The hash of the existing value includes its spacing or tabs immediately after the closing brace. The replacement retains that spacing, trailing whitespace and the ordered placeholders and escape sequences.
- **COVERAGE.tsv** records one disposition per case-exact source key across the six listed tables. Repeated keys report every source line. **REVISED** means a written copyedit suitable for offline source review. **UNCHANGED** includes earlier packs, deliberately protected effects and names, and text outside this pass’s targeted copyediting. **BLOCKED** means an unresolved destination, rule, raw identifier, empty value or ambiguous provider. Some blocked entries have draft text in DELTA.tsv.
- **RECEIPT.json** records source file pins, coverage counts and exact in-memory forward/inverse check results.

| Source table | Scope of this batch |
| --- | --- |
| menu_english.txt and tooltips.txt | First-use prompts, loading and saving, battle options, campaign controls and specific tooltips. |
| export_advice.txt | Campaign movement, agents, diplomacy, recruitment and settlements. Advice driven by the selected rules and legacy faction aliases is held where the consumer or rule has not been established. |
| export_VnVs.txt | Trait descriptions and gain or loss notices. Effect figures, epithet values and internal markers retain their source text unless an earlier pack already addresses the key. |
| imperial_campaign_regions_and_settlement_names.txt | Display-only drafts for selected confirmed identifier pairs and weather variants. Changes in the geographical meaning or authority implied by names are outside scope. |
| expanded_geo.txt | Source inventory for the alternate geographic labels, with unbound and duplicate values held. |

## Required live checks

Match the English destination and current value independently before accepting copy. For the map proposals, verify both the active Imperial settlement or region consumer and any root or auxiliary fallback. Archived English and generic map values match for the drafted keys. The active records in the retained crosswalk support which strings are region or settlement keys. None of these checks proves that a live build selects an archived value.

Faction opening advice requires the scenario’s exact advice callback and original engine IDs, particularly for the legacy Milan, Egypt, Moors, Russia and Turks keys. Facility, religion, economy, fort construction and recruitment advice requires the relevant current campaign configuration and rules, including EDB/EDU and local script overrides. The tooltip with movement colours retains the original ordered escaped line breaks. Only its wording changes.

Script-owned faith, technology, victory, realm, orders and missions text remains in the earlier unbound panel review. Exact installed callbacks, labels and provider files are still needed to turn those drafts into a localization change. Supplemental locale files outside the six named tables are outside the scope of this coverage ledger.

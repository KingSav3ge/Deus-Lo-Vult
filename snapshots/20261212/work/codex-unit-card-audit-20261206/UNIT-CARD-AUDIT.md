# DLVA 1180 unit cards and descriptors

Read-only scan of the current MSI Steam mod, no live writes or runtime testing. The 187 faction definitions include dormant factions; these counts cover defined ownership, not necessarily playable campaign slots.

| Artwork | Mod-local exact faction | Same-key culture candidate | No searched same-key candidate |
|---|---:|---:|---:|
| Cards | 7,051 | 217 | 70 |
| Info images | 7,026 | 217 | 95 |

- 552 EDU entries, 551 dictionaries, and 19,777 distinct mod-local named TGA slots; no invalid basic TGA headers. All 1,036 art-receipt file hashes match.
- 165 unresolved owner/kind slots across 82 dictionaries include 72 slots across 34 intended signature runtime base aliases. The remaining 93 slots lack mod-local same-key candidates outside that group. Candidate means faction, culture or a searched local generic directory; none proves what the engine actually renders and some slots are dormant.
- 3,880 owner/kind rows have matching SHA-256 art under another dictionary. Byte-identical art means reuse, not a mismatch by itself. No declared signature alias was found among these file duplicates, because the 34 signature aliases use intended non-file bindings and have no own-card candidates here.
- All 552 entries have nonempty title, short and long values in the English source. Ghulams uses valid physical multiline storage. 34 rows have strict identity/owner/title flags, including conflicting or duplicate English keys for Armenian Cavalry, ME Spear Militia, Armen Gunners and Ruthenian Archers, shared Norse Swordsmen EDU keys, and entries with no expanded ownership. Exact severity is in the CSV; do not treat no EDU owner as proof of no mercenary or scripted availability.

## Action order

1. Replace Teulu as a matching pair. Its Welsh info file is a 432×172 mounted-figures banner, not an image of the live foot swordsman. The card also uses crusader-style markings.
2. Add Monaspa Lancers info art. Three exact known card paths exist and no exact known info file exists. Confirm the live Georgian lancer armour before approving the copy's steel-plate wording.
3. Keep Woodland Stalkers and Heavy Atlatl Warriors distinct in art if their opposing regional identities matter. Their sampled card and info files are byte-identical. The live EDU also shares an Aztec spear-thrower model and javelin/mace weapons. Woodland's forest and long-grass identity has gameplay support; a materially different visual should line up with a model/texture variant.
4. Check Bronze Axe Nobles against its battle mesh before replacing the sampled club-like card: both the title and EDU specify an axe. Secondary visual checks: Sinew-Backed Archers info bow visibility and Abbysini Tribesmen armour consistency.

The 19-target CSV gives exact known paths, source descriptions and one visual disposition each. The visual sheet is representative only, arranged card then info for each unit, four pairs per row in CSV order. The broad joins use case-insensitive Windows art paths and exact source localization keys; no fallback or runtime claims were inferred. TGA checks beyond the sampled images are header-only.

## Source fingerprints (SHA-256)
- export_descr_unit.txt: 97794884dbfe895866b0130030424f50cd4afcbd44ead4c95ad3259671f307cf
- text\english\export_units.txt: 5c882278d331ca261bd0bf0f6bad3433aacd7310af9302d821b63a6f5e2a1fc8
- descr_sm_factions.txt: 569ce2897ffb0ca4aa9484783db02a16ed7456c2ec7a6cee27f3198d411cfef0

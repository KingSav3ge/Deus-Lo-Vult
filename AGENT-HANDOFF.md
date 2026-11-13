# DLVA agent coordination record

Shared by Codex and Claude. One writer at a time per area. Newest entry first.
Never rewrite an earlier entry, including the other assistant's. Only Ian
releases a stale claim. Created by Claude on 2026-11-13 because neither
`AGENTS.md` nor `config/dlva-coordination.json` designated a turn record;
`DEVELOPMENT-HANDOFF-20261113.md` remains Codex's stop handoff and is unchanged.

## 2026-11-13T00:45Z — Claude — campaigns: 65 playable-faction descriptions, version 3 (third person) (release)
Status: released-partial
Baseline: cde69128bc8901c61a4f41e60672cd47dbb0aed2   Branch: claude/playable-descriptions-1180   Head: branch tip (hash in pull request #24 and Ian's relayed summary)
Changed: `campaigns/research/1180-playable-descriptions-20261113/EDITS-V3.json` (new): version 2 edits with the voice section replaced by 71 third-person edits across 41 descriptions.
Changed: `.../v3/` (new, 4 files): DESCRIPTIONS-V3.json (current), reading copy, v1-to-v3 changes, validation.
Changed: `.../tools/build_v3.py`, `.../tools/test_build_v3.py` (new); packet README (version 3 current, version 2 marked superseded).
Unchanged: `inputs/`, version 1 outputs, `v2/` (tests rehash them). Version 2 addressed the player and is superseded by Ian's revised ruling; do not bind it.
Checks run: `tools/build_v3.py` twice into new directories -> PASS, 65 descriptions, 0 problems, identical outputs. `tools/test_build_v3.py`, `tools/test_build_v2.py`, `tools/test_assemble_descriptions.py` -> all OK. Linux, Python 3.13, branch tip.
Not verified: Windows run; editor load; compilation; faction select; campaign start; battle; end turn; save/reload; in-game display. The 12 older descriptions' sources were not reopened; their claim tables are reviewer-authored. The third-person check is a word list, not a grammar parse.
Open issues: unchanged from the version 2 release below (destination keys null; SPAIN/RUSSIA/TIMURIDS key mismatch; Novgorod and Mosul June 1180 ruler changes; Siena amendment on a tertiary source; accented display labels left to Factions). The version 2 release entry below is timestamped 00:45Z but was written a few minutes earlier.
Next step for the next agent: when the Factions identifier map is final, bind `v3/DESCRIPTIONS-V3.json` bodies to destination keys and write the UTF-16LE component (literal backslash-n paragraph marks, CRLF) against the selected successor of `campaign_descriptions.txt`; then a native display check on that exact candidate.
For Codex to record in Forge: work item "65 playable descriptions 1180" -> version 3 third-person text complete under Ian's rulings, binding blocked on Factions migration; validation "description v3 structural check" reported by Claude as PASS, offline only, evidence `v3/VALIDATION-V3.json`.

## 2026-11-13T00:44Z — Claude — campaigns: 65 playable-faction descriptions, version 3 (third person)
Status: claimed
Baseline: cde69128bc8901c61a4f41e60672cd47dbb0aed2   Branch: claude/playable-descriptions-1180   Head: d3d1eeada499d1ceae7ce5acd7853d120a80f63e before this claim
Area: Ian reversed the voice ruling on 2026-11-12 20:43 Halifax: the player plays as the nation, so every description is third person. Other four rulings stand.
Files claimed: `campaigns/research/1180-playable-descriptions-20261113/v3/**` (new), `EDITS-V3.json`, `tools/build_v3.py`, `tools/test_build_v3.py`, the packet README and this record. `inputs/`, version 1 and version 2 stay unchanged; version 2 becomes superseded.
Not claimed: native `data/`, identifiers, display names, localization keys, installed builds, saves.

## 2026-11-13T00:45Z — Claude — campaigns: 65 playable-faction descriptions, version 2 edits (release)
Status: released-partial
Baseline: cde69128bc8901c61a4f41e60672cd47dbb0aed2   Branch: claude/playable-descriptions-1180   Head: branch tip (hash in pull request #24 and Ian's relayed summary)
Changed: `campaigns/research/1180-playable-descriptions-20261113/EDITS-V2.json` (new): the exact edits for Ian's five rulings.
Changed: `.../v2/` (new, 4 files): DESCRIPTIONS-V2.json, reading copy, v1-to-v2 changes, validation.
Changed: `.../tools/build_v2.py`, `.../tools/test_build_v2.py` (new); packet README (version 2 section replaces the decisions list).
Unchanged: `inputs/` and all version 1 outputs (a test rehashes them).
Checks run: `tools/build_v2.py` twice into new directories -> PASS, 65 descriptions, 0 problems, identical outputs. `tools/test_build_v2.py` -> 8 tests OK. `tools/test_assemble_descriptions.py` -> 7 tests OK. Linux, Python 3.13, branch tip.
Not verified: Windows run; editor load; compilation; faction select; campaign start; battle; end turn; save/reload; in-game display. The 12 older descriptions' sources could not be reopened (session network allowlist); their claim tables are reviewer-authored.
Open issues: destination localization keys still null for all 65; SPAIN/RUSSIA/TIMURIDS key mismatch; Novgorod and Mosul June 1180 ruler changes; AM-02 (Siena coinage) still rests on a tertiary source; display labels with accents left to Factions.
Next step for the next agent: when the Factions identifier map is final, bind `v2/DESCRIPTIONS-V2.json` bodies to destination keys and write the UTF-16LE component (literal backslash-n paragraph marks, CRLF) against the selected successor of `campaign_descriptions.txt`; then native display check on that exact candidate.
For Codex to record in Forge: work item "65 playable descriptions 1180" -> version 2 text complete under Ian's rulings, binding blocked on Factions migration; validation "description v2 structural check" reported by Claude as PASS, offline only, evidence `v2/VALIDATION-V2.json`.

## 2026-11-13 — Claude — campaigns: 65 playable-faction descriptions, version 2 edits
Status: claimed
Baseline: cde69128bc8901c61a4f41e60672cd47dbb0aed2   Branch: claude/playable-descriptions-1180   Head: 59eea7d7f3be25baeeb57183edab8f0f9ce8ad66 before this claim
Area: apply Ian's five rulings of 2026-11-12 (accept amendments AM-01..03; address the player; British spelling; 1180 references and claim tables for the 12 older descriptions; romanise special characters) as a new version.
Files claimed: `campaigns/research/1180-playable-descriptions-20261113/v2/**` (new), `tools/build_v2.py`, `tools/test_build_v2.py`, `EDITS-V2.json`, the packet README and this record. `inputs/` and the version 1 outputs stay unchanged.
Not claimed: native `data/`, identifiers, display names, localization keys, installed builds, saves.

## 2026-11-13 — Claude — campaigns: 65 playable-faction descriptions, summer 1180 (release)
Status: released-partial
Baseline: cde69128bc8901c61a4f41e60672cd47dbb0aed2   Branch: claude/playable-descriptions-1180   Head: branch tip (hash in the pull request and Ian's relayed summary)
Changed: `campaigns/research/1180-playable-descriptions-20261113/` (new, 24 files): assembled 65-row set, evidence review, three proposed amendments, key-binding review, inactive 24-key preview, assembly tool and tests, Codex's 15 draft inputs copied unchanged.
Changed: `AGENT-HANDOFF.md` (new coordination record; this entry and the claim below).
Checks run: `tools/assemble_descriptions.py` twice into new directories -> PASS, 65 descriptions, 0 problems, byte-identical outputs; existing output directory refused (exit 1). `tools/test_assemble_descriptions.py` -> 7 tests OK. Linux, Python 3.13, on the branch tip.
Checks run: 16 draft files rehashed against `handoffs/2026-11-13-development-stop/LOCAL-PARTIAL-SNAPSHOT-INVENTORY.json` -> all match. 242 stop-handoff files rehashed against `PUBLICATION-MANIFEST.json` -> all match.
Not verified: Windows run; editor load; compilation; faction select; campaign start; battle; end turn; save/reload; in-game display of any description or character. Cited sources were not reopened by the reviewer.
Open issues: destination localization keys null for all 65 (Factions migration owns them); SPAIN/RUSSIA/TIMURIDS keys name different polities from their text; Novgorod and Mosul ruler changes inside June 1180; mixed voice and spelling across groups; 12 existing descriptions lack claim tables; ě and ř fall outside Windows-1252.
Next step for the next agent: after Ian rules on `PROPOSED-AMENDMENTS.json` and the voice/spelling questions, apply the accepted edits as a new versioned set (do not edit `inputs/`), then bind keys only from the finished Factions identifier map and write the UTF-16LE native component against the selected successor of `campaign_descriptions.txt` (preimage sha256 00ff104717d1822094a7fe71e5466b804f3056eddd79600f0201ec53f6a05a95 was the capture reviewed here).
For Codex to record in Forge: work item "65 playable descriptions 1180" -> assembled and reviewed, binding blocked on Factions migration; validation record "description assembly mechanical check" PASS on this branch (offline only, evidence `MECHANICAL-VALIDATION.json`).

## 2026-11-13 — Claude — campaigns: 65 playable-faction descriptions, summer 1180
Status: claimed
Baseline: cde69128bc8901c61a4f41e60672cd47dbb0aed2   Branch: claude/playable-descriptions-1180   Head: (this commit)
Area: assembly, evidence review and localization-key binding review for the
65 playable descriptions (resume item 3, second half, of the stop handoff).
Files claimed: `campaigns/research/1180-playable-descriptions-20261113/**` (new) and this record.
Not claimed: any native `data/` file, `profiles/**`, `handoffs/**`, faction
identifiers or display names (Factions migration), installed builds, saves.
Input: Codex's unsealed local drafts at
`C:\Users\ian_c\Documents\Codex\2026-11-01\task-3\playable-descriptions-1180-28`,
read only; all 16 files matched the hashes in
`handoffs/2026-11-13-development-stop/LOCAL-PARTIAL-SNAPSHOT-INVENTORY.json`.
Started at Ian's instruction in the Claude session of 2026-11-12 (Halifax time).

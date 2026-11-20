# Mstislav Rostislavich name preview

Alpha 1.2 parent `3db56112a1b73793b1227be3d54a77dff6c9a70d`, tree `2c992f72a8ad748f32cfd91737cb082cb290bd42`. Factions owns these three new review files. Campaigns owns the existing `mstislav_death` chronology and Integration owns source assembly. April 14, 1180 Julian is a design preview. The accepted scene remains Summer 1180 at 0.50.

The accepted Cycle 2 actor evidence selects the historical spelling **Mstislav Rostislavich** for `novgorod.mstislav_rostislavich`. The 1180 annal gives this same prince with the older English transliteration Rostislavits. The spelling follows the project's accepted historical record and refers to the April incumbent. The event ID is referenced only by the receipt. The selected Novgorod scene's 131-byte Aleksandr record is identified by its existing SHA-256 and remains byte-exact. No person-to-actor assignment is made. [Cycle 2 actor evidence](https://github.com/KingSav3ge/Deus-Lo-Vult/blob/3db56112a1b73793b1227be3d54a77dff6c9a70d/reports/dlva-cycle2/factions-novgorod-actor-binding-v1/PREVIEW.json) · [Novgorod First Chronicle, 1180](https://tianmu.org/good-work-library/history/medieval-chronicles/the-chronicle-of-novgorod-michell-and-forbes)

The selected `descr_names.txt` is BOM-free with LF and round-trips under strict CP1252. Mstislav appears once in Novgorod's male name group. Rostislavich is absent from the full selected pool and the complete two-token name is absent from all 1,616 selected character headers. The retained `data/text/names.txt` and `data/text/english/names.txt` are identical 618,554-byte reference bodies. Their UTF-16LE BOM, U+00AC header and CRLF boundaries are preserved. The existing Mstislav, Rostislav and Ivanovich captions cover the letters used by the proposed spelling. That comparison tests source character coverage. Actual font rendering and the effective root/English/compiled provider remain unverified.

`PREVIEW.json` records exactly two reversible insertions on known bytes. An ASCII surname entry in Novgorod's surname group adds 15 bytes at offset 54204. A UTF-16LE patronymic caption in the retained English reference adds 56 bytes at offset 384730. The matching retained root body supplies a reference witness only. The candidate has one surname token and one caption key. All other parsed caption values and pool records are preserved. These two postimages are evaluated only in memory and have no active or release route. Native admission needs effective name-provider proof and a way to reserve the historical patronymic for one actor before it can enter a random name pool. Age, host, native actor creation, name display and triggers remain held. No surname is proposed for Vladimir in this slice.

The three patch paths are `HANDOFF.md`, `PREVIEW.json` and `verify_name_preview.py`, under `reports/dlva-cycle3/factions-novgorod-name-v1/`. `PREVIEW.json` contains exact preimage and postimage SHA-256s, offsets and authored literal bytes. The original bodies stay with their current providers.

Replay from the exact hydrated repository root with both separate retained references:

```sh
python -B reports/dlva-cycle3/factions-novgorod-name-v1/verify_name_preview.py \
  --root . --retained-english EXACT_OLDER_ENGLISH_NAMES --retained-root EXACT_OLDER_ROOT_NAMES \
  --compare reports/dlva-cycle3/factions-novgorod-name-v1/PREVIEW.json
```

The optional `--scene`, `--pool` and `--actor-preview` arguments can point to separately available exact selected inputs. The tool emits only the evidence JSON. The source witnesses and both retained references are pinned and read only. Offline reproducibility, strict encoding, uniqueness, exact insertion/inverse and drift refusals were checked. The outer add-only patch applies and reverses in a disposable receiver. No native test or shared source mutation belongs to this proposal.

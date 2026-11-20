# Novgorod spring actor preview

The private Alpha 1.1 base is `4522aa5dcb246e6738b55109c4238a490b39de03`, tree `aadef2775273d36ee90d0e54d8688d2301b09685`, branch `codex/alpha11-source-sync-20261120`. Ownership is Factions for these three new report paths, Campaigns for its unchanged chronology, and Integration for assembly. The April 14 Julian opening is a design preview. The engine source continues to use Summer 1180 and 0.50.

| Historical person | Design ID minted for this preview | Existing Campaigns event ID | April role |
| --- | --- | --- | --- |
| Mstislav Rostislavich | `novgorod.mstislav_rostislavich` | `mstislav_death` | Living incumbent. Campaigns uses 14 June for the later death, with the 13/14 June witness disagreement retained. |
| Vladimir Sviatoslavich | `novgorod.vladimir_sviatoslavich` | `vladimir_seating` | Later invitee, installed 17 August in Campaigns’ design. His father Sviatoslav is approached after Mstislav’s death. |

The person keys above are local design keys. The Campaigns IDs and dates come from the pinned existing `WITNESS.json` inside its accepted evidence envelope. The historical people come from the annal’s 1179 return and 1180 death, invitation, and seating sequence. Vladimir is a distinct appointee, outside Mstislav’s hereditary succession. No source-grounded exact invitation day was selected. [Campaigns evidence envelope](https://github.com/KingSav3ge/Deus-Lo-Vult/blob/4522aa5dcb246e6738b55109c4238a490b39de03/reports/dlva-cycle1/DLVA-Novgorod-1180-Offline-Evidence-and-Checker-v1.txt) · [Novgorod First Chronicle, 1179–1180](https://tianmu.org/good-work-library/history/medieval-chronicles/the-chronicle-of-novgorod-michell-and-forbes)

Aleksandr is still the only selected Novgorod leader. The receipt pins his 131-byte actor span at scene line 7136, byte 106378. Settlement 232 and the city coordinates support the office's location. They do not identify Aleksandr as Mstislav. Neither given name appears on a character header in the 1,616-header selected scene. Each has one given-name entry in the Novgorod pool. The exact proposed patronymics are absent from that pool. The optional pinned caption reference gives three identical Mstislav entries and four identical Vladimir entries, with neither proposed patronymic in the checked spelling forms. Effective runtime localization is still unknown. The separate native faction token `vladimir` cannot identify Vladimir Sviatoslavich, and the faction declarations supply no `chernigov` or `chernihiv` origin slot.

The narrow source preview is representable as the detached `PREVIEW.json` sidecar. Both people have null native actor, spawn, age and heir bindings. The original authored verifier derives the preview from the exact selected declaration, scene and pool bodies plus the existing Campaigns envelope, without executing any code inside that envelope. It has no scene writer. The combined contribution may add these three report files as inactive evidence. A native projection still needs an admitted incumbent identity, exact full-name and caption providers, and a separate invitee identity with reviewed host/age and runtime handle. No dates, factions, regions, AI rules, saves, game files or Campaigns sources change.

Replay from the exact Alpha 1.1 source root, with its hydrated selected files:

```sh
python -B reports/dlva-cycle2/factions-novgorod-actor-binding-v1/verify_preview.py --root . --compare reports/dlva-cycle2/factions-novgorod-actor-binding-v1/PREVIEW.json
```

Use the explicit `--scene`, `--pool`, `--factions` and `--campaigns` arguments if the exact existing witnesses live outside the repository. Adding `--names-reference` checks the separate retained provider and emits those caption observations. The canonical preview is provider-neutral and is compared before those optional fields are populated.

The read-only replay checks all four input pins, all five internal Campaigns member pins, the typed scene and names, and the two event links. The prepared patch was applied in a disposable receiver and reversed to byte-exact original inputs and absent report paths. Native checks remain pending a later admitted candidate.

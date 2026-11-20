# Novgorod event notices for the April 1180 campaign

## 2026-11-20 UTC · Codex · Campaigns

**Status:** Released for offline review. Native delivery is held.

**Baseline:** `4522aa5dcb246e6738b55109c4238a490b39de03` · tree `aadef2775273d36ee90d0e54d8688d2301b09685` · `codex/alpha11-source-sync-20261120`.

**Claim and scope:** Campaigns alone wrote the three additions under `reports/dlva-cycle2/campaigns-novgorod/` in a disposable proposal. They are `events.json`, `notices.en.json`, and this handoff. Integration owns receiving and publication.

| Stable logical ID | Historical precision | Future scheduling assumption |
|---|---|---|
| `mstislav_death` | 14 June 1180 Julian | First played interval. Review at the 1 July boundary after the event is confirmed. |
| `novgorod_invitation_to_svyatoslav_for_son` | Undated between death and seating | Confirm the invitation after the death and before seating. No assigned turn or fallback date. |
| `vladimir_seating` | 17 August 1180 Julian | Second played interval. Review at the 1 October boundary after the invitation and seating are confirmed. |
| `novgorod_posadnik_zavid_to_mikhalko` | Annal year only | Confirm the transfer of the posadnik office independently. No dated trigger or forced overlap with the prince's installation. |

The first three identifiers carry forward the exact spellings from the Alpha 0.9 chronology. The posadnik identifier is new. Text keys join these identifiers one-to-one for English review. Keep the identifiers stable if English copy or clock binding changes.

The dated entries are inside their historical quarters. The proposed boundary is an observation point and does not replace the event's date. The princely chain has a confirmed-event relationship independent of whether a predecessor notice was shown. All four notices require the compatible April bookmark, a local Novgorod player, Novgorod control of its named seat, verified event-specific facts and a verified undelivered notice. Incompatible state suppresses a notice. Missing evidence holds it. Neither case changes campaign state or schedules a replay. Deduplication is proposed per campaign run and event ID. These rules express what may be shown to a player, with no political, diplomatic, actor or succession effect.

Historical evidence is the older recension of the *Novgorod First Chronicle*, annal 6688, folio 43, in the Synodal transcription. It records Mstislav's 14 June death and burial at Saint Sophia, the request to Sviatoslav for his son, Vladimir's 17 August seating, and the transfer from Zavid to Mikhalko without a day. The register also notes an editorial reconciliation of the death as overnight on 13–14 June. The notices use the chronicle's day and leave the invitation and civic transfer undated. [Chronicle transcription](https://saintsofiavnovg.ru/Первая-летопись-ст-извода-2/) · [Events register](https://chatgpt.com/space/page_bb20d9cad664819188c9063ef7b393e9) · [April design brief](https://chatgpt.com/space/page_46624f409268819198cd1183dec59c1e)

**Checks and rollback.** The transport receipt and independent offline verifier record the exact source readset, notice and manifest checks, refusal cases, patch scope, resulting tree and tested inverse. The inverse removes precisely the three additions and restores the baseline tree. All 414 native inputs and 40 provider routes remain exact. The source scene remains `1180 summer`, `timescale 0.50`, with Aleksandr as the existing Novgorod leader placeholder. No native tests ran.

**Next receiving action.** Integration can replay the patch in an isolated index on the pinned baseline. Systems can use the logical IDs and assumptions above for a future contract. Actor and office identity, selected-engine global-round origin and callback, effective localization, save/reload deduplication and alternate-history suppression all require later review. No Forge mutation is requested.

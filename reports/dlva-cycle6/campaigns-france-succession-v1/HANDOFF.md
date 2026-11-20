# Cycle 6 · France's 1180 succession

**Status.** Released for offline review. Native delivery is held.

**Base.** Alpha 1.5, private ref `codex/alpha15-source-sync-20261120`, commit `2cf38d1af78cb5a83d06d66503b9d136df51a71a`, tree `dcbb23f308f1da0cdbd2286f4d548a2b0673a68c`.

**Scope.** Four Campaigns additions in `reports/dlva-cycle6/campaigns-france-succession-v1/`. `FIXTURE.json` records the chain, input pins, draft notice, alternate outcome and eight synthetic cases. `review.py` reuses the exact fixed-quarter calendar and Cycle 4 classifier to produce `PREVIEW.md`. This handoff records the boundary. Integration owns receiving. France faction description prose and other event chains stay outside the patch.

| Stage | Evidence and treatment |
|---|---|
| 14 April 1180 Julian · Spring design opening | Louis VII is alive. Philip II already holds the royal title and was crowned during his father's lifetime on 1 November 1179. No new coronation is scheduled, and the division of royal authority is left open. |
| `france.louis_vii_death` | Rigord and Longnon support 18 September 1180. Viard's note 60 records Cartellieri's 19 September alternative based on monastic obituaries. The fixture retains both dates and marks 18 September as preferred evidence without selecting a day. Both are inside the second played interval, 1 July through 30 September. |
| `france.philip_ii_sole_kingship` | On the historical branch, the already-crowned Philip continues as sole king after Louis. Confirm the death and then sole kingship. The scenario notice reports the resulting state without dating it independently. |

The French chronology member of the previous sealed research archive was reverified. The old 13 April label in that archive is superseded by 14 April in the pinned calendar. The transcription of Viard's critical edition supports the opening and disputed dating. The BnF catalogue independently identifies a 1179 coronation while Louis was alive. [Viard edition, notes 19 and 60](https://fr.wikisource.org/wiki/Les_Grandes_Chroniques_de_France/VI/Philippe_II_Auguste) · [BnF catalogue](https://catalogue.bnf.fr/ark:/12148/cb44926190h)

**Review boundary.** The 1 October preview boundary follows two completed played rounds and is the earliest review point for the death. The boundary supplies no confirmation. Pending confirmation holds the notice. If Philip predeceases Louis, the compatible death can still be reviewed, but the sole-kingship notice is suppressed and no replacement is assigned. A later compatible confirmation may be reviewed without changing either historical date candidate.

**Engine distinction.** The frozen Summer 1180 scene at 0.50 records a single France faction leader, Alain, at line 3401. The verified header is a source locator; neither Louis nor Philip has a native binding in this fixture. Live dates, actors, actor pickup, ownership, localization and effects stay outside its scope. A future native notice requires verified identities, a completed-round origin and signal, compatible succession evidence, an effective message route and save-aware delivery. No native test ran.

**Reproduce.** From an exact receiving Git store:

```sh
p=reports/dlva-cycle6/campaigns-france-succession-v1
python3 -I -S -B "$p/review.py" --repo . | cmp - "$p/PREVIEW.md"
```

All eight synthetic scenarios and seven refusal checks passed. The exact four additions were replayed in a disposable index, the cold render matched byte-for-byte and the inverse restored the complete Alpha 1.5 tree. All 414 selected native inputs and 40 provider routes remain exact. No Forge change is requested.

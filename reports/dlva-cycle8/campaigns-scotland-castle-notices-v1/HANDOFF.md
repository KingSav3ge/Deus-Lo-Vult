# Cycle 8 · Scotland’s castle and settlement notices

**Status.** Released for offline Campaigns review. Native activation is held.

**Base.** Alpha 1.7, private ref `codex/alpha17-source-sync-20261120`, commit `4845aff358e05e7d456397c6a21cee333c931885`, tree `d49938667b24734c3162c7c99826a349f1d3ea23`.

**Scope.** Four Campaigns additions under `reports/dlva-cycle8/campaigns-scotland-castle-notices-v1/`. `FIXTURE.json` carries three notices, evidence pins and synthetic cases. `review.py` renders `PREVIEW.md`. This handoff records receiving limits. The opening fact matrix, campaign register and actor, asset, and region mappings stay outside the patch. Integration owns receiving.

| Notice | Evidence boundary |
|---|---|
| `scotland.edinburgh_castle_return` | Newburgh links Henry II’s restoration of Edinburgh Castle to William’s marriage. Bain no. 157 records payment for English custody for half a year in the 1180 roll. That entry establishes custody at the castle in its stated period. The 1186 handover day remains unresolved. |
| `scotland.ermengarde_edinburgh_dower` | In the Woodstock marriage sequence, the *Gesta* records Henry’s conditional return and William’s grant of the castle to Ermengarde as dower. Melrose dates the marriage to 5 September 1186 Julian. This is a documented context day for the grant. The fixture leaves a separate dower deed or execution day unresolved. The grant needs its own confirmation and can be reviewed even if the return notice was never displayed. |
| `scotland.canterbury_quitclaim` | Bain no. 196 dates the instrument at Canterbury to 5 December 1189. It restores the two named castles and releases the obligations extorted after William’s capture, while retaining older lawful services and fealty for the lands held on earlier terms. Bain notes that the date had become illegible on the worn original. The edition preserves the documentary date. It is not an observed day of physical garrison transfer. |

[Newburgh, book IV, ch. 5 §1](https://sourcebooks.web.fordham.edu/basis/williamofnewburgh-four.asp) · [Bain, vol. I, no. 157, p. 23](https://electricscotland.com/history/records/bain/CalendarOfDocsVolume01Page008Years1065To1212.pdf#page=23) · [Bain, vol. I, no. 196, pp. 28–29](https://electricscotland.com/history/records/bain/CalendarOfDocsVolume01Page008Years1065To1212.pdf#page=28) · [Gesta, Stubbs ed., vol. I, p. 351](https://archive.org/stream/anon77_zxcvbnm4_GRHS/GRHS_djvu.txt) · [Melrose, fol. 24r](https://www.melrosechronicle.gla.ac.uk/pages/viewer.html?folio=24r&lang=lat&source=faustina)

**Conditional review.** Missing evidence holds the affected notice. An incompatible branch, unavailable party, disproved fact, or already-shown notice suppresses it. The 1189 wording requires confirmation of the instrument, both named castle terms, release of coerced Falaise terms, and retained fealty. It is independent of the earlier Edinburgh outcome. The optional 1 January 1190 label is the first fixed-quarter **offline review point** after the documentary date. The 1186 rows have no proposed review quarter. A notice qualifies text alone. It cannot assign title, treasury, diplomatic policy, ownership, garrisons or any unknown settlement extent.

**Checks and inverse.** Fifteen synthetic cases and eight refusal checks passed. Four Git inputs were pinned. A cold apply reproduced the preview byte-for-byte, and the inverse restored the exact Alpha 1.7 tree. The 414 selected native inputs and 40 provider routes remain exact. No native tests ran.

```sh
p=reports/dlva-cycle8/campaigns-scotland-castle-notices-v1
python3 -I -S -B "$p/review.py" --repo . | cmp - "$p/PREVIEW.md"
```

A later runtime request would need an admitted bookmark, verified participant and occurrence bindings, an authorized localization sink, and save-aware delivery and suppression. This fixture adds no runtime gate or Forge change.

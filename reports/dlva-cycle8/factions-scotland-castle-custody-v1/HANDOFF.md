# Scotland — five Falaise castle custody findings

Cycle 8 source-only review on Alpha 1.7 `4845aff358e05e7d456397c6a21cee333c931885`, tree `d49938667b24734c3162c7c99826a349f1d3ea23`, ref `codex/alpha17-source-sync-20261120`. The historical opening reference is 14 April 1180 Julian. The selected scene remains Summer 1180 at timescale 0.50. Campaigns owns notices and Integration owns receiving. [Exact source](https://github.com/KingSav3ge/Deus-Lo-Vult/commit/4845aff358e05e7d456397c6a21cee333c931885)

The treaty names five castles to be held at Henry II’s pleasure as security for the agreement and puts provision for their keeping on Scottish royal revenues. That clause is documentary evidence about castles. Custody, an officer’s title, hereditary right, burgh jurisdiction and territorial sovereignty are distinct claims. The treaty wording alone does not certify implementation at every castle. [DEEDS 07550058](https://deeds.utsc.utoronto.ca/charters/07550058)

| Castle in the treaty | Evidence of actual custody | Held title and wider jurisdiction |
|---|---|---|
| **Roxburgh — Rokesburc** | English keeping is corroborated. Newburgh names it among the delivered and later recovered castles. Bain I no. 150 records £40 for provisioning by royal writ. | The later return in Bain no. 196 recognizes William’s hereditary right to the castle. The cited evidence supplies no opening-day roster, burgh owner or region transfer. |
| **Berwick — Berewic** | English keeping is corroborated. Newburgh names it in the delivery and later recovery. Bain no. 196 separately calendars the restoration. | The hereditary right in the later document is castle-specific. Any wider effect on the burgh or district requires separate evidence. |
| **Jedburgh — Jeddewurde** | **Disputed.** The treaty includes it and the Scottish account relayed by Gerald of Wales includes it. Newburgh positively names three different castles at delivery and names no Jedburgh in his recovery account. His omission leaves the custody question open. | Only the treaty pledge is secure here. The fixture leaves the 1180 custodian, property title and wider jurisdiction open. |
| **Edinburgh — Puellarum** | English castle custody is supported by the 26 Henry II Northumberland account. Newburgh separately describes the castle’s recovery under Henry II in connection with William’s marriage. | Alan’s constable designation and custody expenditure establish an office and function. They confer no land title, burgh or regional sovereignty. |
| **Stirling — Striveline** | Treaty-listed. The reviewed corroborating sources provide no affirmative proof of actual English occupation. | No holder or transfer adjudicated. The absence of affirmative evidence does not certify continuous Scottish custody. |

Newburgh Books II and IV are separate passages by the same author. Book II, ch. 38 describes delivery of Roxburgh, Berwick and Edinburgh. Book IV, ch. 5 separates Richard’s two castle returns from Edinburgh’s earlier recovery under Henry. The later restoration evidence is cited for classification only. [Newburgh II.38](https://sourcebooks.web.fordham.edu/basis/williamofnewburgh-two.asp#38) · [Newburgh IV.5](https://sourcebooks.web.fordham.edu/basis/williamofnewburgh-four.asp#5) · [Bain I nos. 150, 157 and 196](https://electricscotland.com/history/records/bain/CalendarOfDocsVolume01Page008Years1065To1212.pdf) · [McGuigan, pp. 46–47 nn. 25–26](https://www.researchgate.net/publication/369192168_Donation_and_Conquest_The_Formation_of_Lothian_and_the_Origins_of_the_Anglo-Scottish_Border)

## Edinburgh account and identity limits

Bain no. 157 on printed p. 23 and the published Latin Pipe Roll on p. 141 agree on **Alan the Constable, 50 marks for half a year, by Ranulf de Glanvill’s writ**. The Latin entry has Alan’s designation without the added Richmond gloss in Bain. The roll heads the Northumberland account with Roger de Stuteville. That is the account heading, and does not establish a personal payer for the separate custody entry. The `payer_given_name` stays null. The reported HES Robert variant has no verified passage in this review. The current HES Statement of Significance instead names Reginald in its separate 1174 overview. Neither this nor Bain’s different 1175 fortification entry is a reason to merge records into an 1180 actor ID.

The account states a duration, with no start/end days, troops or payroll breakdown. The April 14 presence, exact six-month interval, and garrison strength are all unqualified. The fixture refuses extrapolation from marks into troops, identification by the account heading, reclassification of burghs, region or faction changes, and notice scheduling. [Bain I no. 157](https://electricscotland.com/history/records/bain/CalendarOfDocsVolume01Page008Years1065To1212.pdf#page=23) · [Pipe Roll Society 29, p. 141](https://archive.org/details/piperollsociety29pipeuoft/page/141/mode/1up) · [HES Statement of Significance, p. 4](https://app-hes-pubs-prod-neu-01.azurewebsites.net/api/file/4edb3972-64ea-498a-957e-b00a00e819b7#page=4)

## Receiving

The three add-only review paths are `HANDOFF.md`, `MATRIX.json`, and `verify.py` in this directory. Replay from the exact hydrated source root.

```sh
p=reports/dlva-cycle8/factions-scotland-castle-custody-v1
python3 -I -S -B "$p/verify.py" --root .
```

The optional `--references` argument checks the five locally captured public reference bodies against their size and SHA-256. DEEDS and McGuigan were consulted through the readable web editions. The packet contains no historical page or game payload. Five Alpha 1.7 Git inputs, five captured sources, 24 cases, and 17 negative controls passed. The clean forward and inverse checks restored the unchanged input set. The height runtime contract stays pinned at its own `NOT_RUN` state. No actor, region, asset, notice, runtime or shared data changed.

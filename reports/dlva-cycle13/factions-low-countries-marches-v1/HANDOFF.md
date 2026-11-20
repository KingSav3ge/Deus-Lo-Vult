# Low Countries and neighboring marches

Alpha 1.12 `2680a7bd04a8f8e53c16a2bc352f2f71a015b2d3`, tree
`094bc3ef0eed888ea6a351678b02c3e861271148`. This twelve-seat batch
extends the source review east from Belgica into the Rhine, Meuse and
Moselle corridors. It is disjoint from the prior 41 active IDs and the
eight western France seats. The three partitions now cover 61 distinct
IDs of the 1,618 active records, with 1,557 outside these batches.
Partition coverage is a queue measure, with pending rows included.

The reference for historical comparison is the 14 April 1180 Julian
design preview. June 14 remains the separate historical reference and
the Imperial scene remains Summer 1180. A later confirmation can
corroborate prior rights only where its wording supports that inference.

| Stable ID and seat | Scene owner in Imperial and Editing | Disposition for the next evidence review |
| --- | --- | --- |
| 50 · Liège | Flanders | **Hold.** Rudolf of Zähringen's episcopal acts support a distinct authority in the imperial sphere. Correct the conflation with Flemish comital rule in the historical model. A whole-mask or faction decision still needs review. [1176 act, DiBe 2536](https://www.diplomata-belgica.be/charter_details_en.php?dibe_id=2536) · [1182 act, DiBe 2540](https://www.diplomata-belgica.be/charter_details_en.php?dibe_id=2540) |
| 51 · Bruges | Flanders | **Retain.** Philip of Alsace's pre-opening legal grant supports Flemish comital authority at the city alongside distinct urban jurisdiction. [Grote Keure critical edition](https://www.persee.fr/doc/bcrh_0001-415x_1977_num_143_1_1417) |
| 52 · Mons | Flanders | **Hold.** The documents distinguish Baldwin V as count of Hainaut from Philip as count of Flanders. The November 1180 confirmation postdates opening. DiBe 3022 gives alternate March 1180 and 1181 dates. Carry the distinct offices without assuming early dynastic union or city-wide control. [DiBe 12340](https://www.diplomata-belgica.be/charter_details_fr.php?dibe_id=12340) · [DiBe 3022](https://www.diplomata-belgica.be/charter_details_fr.php?dibe_id=3022) |
| 53 · Antwerp | Flanders | **Hold.** The pre-opening dower instrument makes Brabant and Flanders distinct principals, including Brussels in the grant. Antwerp needs its own local authority witness. [1179 instrument, DiBe 3661](https://www.diplomata-belgica.be/charter_details_en.php?dibe_id=3661) |
| 54 · Reims | Flanders | **Hold.** Distinguish the archbishop's tenure in the Capetian sphere from the County of Champagne and comital Flanders. Philip's 1182 confirmation attests Guillaume's particular grant at Boissy. A broader urban authority claim still needs evidence. [CARo act 47](https://caro.huma-num.fr/corpus/France/Philippe_2/47a) |
| 181 · Metz | Holy Roman Empire | **Retain the umbrella.** Bertram was bishop by January 1180 with imperial support. Keep episcopal and municipal administration separate. The underlying Telma act was inaccessible. [Bertram, Neue Deutsche Biographie](https://www.deutsche-biographie.de/ppn102468230.html) |
| 182 · Trier | Holy Roman Empire | **Retain the umbrella.** Arnold I's tenure spans the opening, with distinct archiepiscopal lordship and imperial affiliation. [Arnold I, Allgemeine Deutsche Biographie](https://www.deutsche-biographie.de/sfz1299.html#adbcontent) |
| 190 · Groningen | Flanders | **Hold.** Henry III's 1040 grant to Utrecht supplies an earlier basis for episcopal claims. Obtain nearer-opening evidence on their exercise and the local rights before choosing a different carrier. [Grant and Groninger Archieven copy locator](https://www.deverhalenvangroningen.nl/alle-verhalen/groninger-ijkpunt-5-de-villa-gruoninga-het-begin-van-stad) |
| 191 · Utrecht | Holy Roman Empire | **Retain the umbrella.** The surviving charters of 1122 give earlier evidence of civic and toll rights under imperial authority. Precise bishop–town rights at opening remain open. [Het Utrechts Archief](https://hetutrechtsarchief.nl/over-ons/nieuws/stadsdag-2-juni) |
| 192 · Nijmegen | Holy Roman Empire | **Retain at the seat.** The Valkhof archaeology identifies a Staufen castle completed in 1166. It supplies a positive control for the imperial seat and a separate chronology from the Roman and later phases. [Dutch national monuments register](https://monumentenregister.cultureelerfgoed.nl/monumenten/395952) |
| 768 · Tournai | Flanders | **Hold.** The 1188 commune grant is clear evidence of a later royal act; the bishop, civic rights, and secular claim at the opening need separate dating. [CARo act 224](https://caro.huma-num.fr/corpus/France/Philippe_2/224a) |
| 842 · Batavodurum_Alt | Flanders | **Hold the carrier.** The Roman Batavodurum identification is archaeological evidence at Nijmegen. Require an independent medieval place join for this separate source marker. No merge or transfer follows. [Dutch national monuments register](https://monumentenregister.cultureelerfgoed.nl/monumenten/395952) |

Both scenes agree with the crosswalk on all twelve starting owners.
`REVIEW.json` stores exact block pins, creator fields, source selector
and holdings counts, source line/ordinal joins, and evidence confidence.
A creator field, such as base `france` at Bruges or base
`holy_roman_empire` at Liège, is technical data. The checked-in labels
and exact coordinates do not certify historical perimeters. The named
local literal faction keys are absent from the 93 declared slots. An
absent key does not establish spare engine capacity or authorization
to substitute an umbrella. All proposed native owners are null.

## Replay and inverse

```bash
scope=reports/dlva-cycle13/factions-low-countries-marches-v1
python3 -I -B "$scope/verify.py" --root .
```

The verifier reads nine pinned Alpha 1.12 source inputs and reconstructs
both scene joins. It does not re-interpret historical documents. The
machine record lists editions, locator links, and what was accessible.
The add-only packet applies with `git apply --check`, then
`git apply`. The exact inverse is `git apply --reverse --check`, then
`git apply --reverse` on the same patch. Stuttgart height remains
first. Source review supplies neither a native run nor an ownership,
actor, territory, calendar, or geometry edit.

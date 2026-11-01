# Burgundy identities across the nine accepted starts

Baseline: Main **`4cac49448cf89e734ff06c945ae0b9a94c608cd2`**, Source Edition
2026.10.31.7. This is a **gap review**, with 27 identity/year cells and a separate
14-row comparison of the original workbook's 1428/1444 proposals. It adds no
canonical correction: no reproducible identity or reference fault was found in
these three records. The missing evidence is retained explicitly rather than
replaced with new foundation dates, rulers, titles or blanket overlords.

Stable identities remain separate:

- `DLVA-0044`: Duchy of Burgundy, political entity.
- `DLVA-0057`: Free County of Burgundy (Franche-Comté), political entity.
- `DLVA-0045`: Burgundian State, composite framework.

All three actor-to-ID joins resolve to the expected distinct record. The existing
`UN-BURGUNDY` formation reference resolves to `DLVA-0045`; its empty constituent
ID list is an evidence gap, not a dangling reference. These records have **zero
canonical relationship rows, zero behavior phases and zero editor-slot links**.
No broken registered editor link was identified for these three IDs; this does
not certify all engine mappings.
Their inherited dates, empty source lists, aliases, full-entry review status and
display-review holds remain unchanged. Important subordinate polities continue
to qualify as distinct design factions.

## Dated gap table

The detailed [CSV](nine-start-gaps.csv) and [JSON](nine-start-gaps.json) retain
field-level source anchors, original sheet/row locators, uncertainty and null
native assignments. Broad institutional context is not a certified start state.

| Start | Duchy | County | Composite and remaining decision |
| --- | --- | --- | --- |
| 1066 | Capetian-duchy context; exact ruler/obligations unreviewed | Imperial-attachment context; immediate feudal chain unreviewed | Not in supplied roster; no historical absence or emergence gate inferred |
| 1096 | Same broad context, with interruptions acknowledged | Exact comital actor and obligations unreviewed | Not listed; do not collapse duchy and county |
| 1185 | Exact dated ducal authority still needed | Imperial context does not prove direct imperial administration | Not listed; no automatic absence inferred |
| 1220 | Exact ducal obligations unreviewed | Thirteenth-century progressive ducal influence does not establish union in 1220 | Framework at this start not established |
| 1280 | Exact ducal obligations unreviewed | The same broad century claim cannot fix a 1280 union or ruler | Framework at this start not established |
| 1337 | Capetian branches are broadly described, not a complete ruler sequence | Source refers to a union interrupted in 1361 without dating its beginning; do not backfill 1337 | Exact scope before the inherited 1384 anchor remains open |
| 1378 | Valois appanage context; Philip the Bold appears in the source's 1363–1404 sequence | Source places county/duchy union in interruption from 1361 to 1384, with the county in the house of Flanders | Expansion after the 1369 marriage is not proof of a unified duchy/county framework in 1378 |
| 1428 | Workbook constituent; French legal context retained separately | Workbook constituent; distinct imperial legal context retained | Core proposal, but Holland/Hainaut are conditional and Brabant is explicitly not Burgundian; exact day matters |
| 1444 | Workbook constituent; 1435 personal-exemption text does not certify unchanged enforcement in 1444 | Shared rule is not absorption into the French duchy | Workbook adds Holland/Hainaut/Brabant to the group; precise institutional transitions require their own evidence |

The 1032 duchy start and 982 county start remain inherited and unverified.
The source describes an early French duchy around 900, a first reported
`ducatus` designation in 1075, a tenth-century county and imperial attachment
after 1032. These are different milestones, not interchangeable founding dates.
Likewise, 1369 marriage-led expansion and renewed shared rule in 1384 are not one
constitutional founding act. Early emergence and restoration remain possible
design paths; historical dates are not automatic activation gates.

## Two relationship axes and changing membership

The original workbook's **Constituent** role does not identify one particular
parent: Brabant's 1428 row belongs to the imperial group and expressly says it
is not Burgundian. Holland and Hainaut are **Conditional**, also in the imperial
group. In 1444 all three appear in the Burgundian group. The comparison preserves
those source values and distinguishes design proposals from verified membership.
It does not equate shared dynasty, composite membership and legal overlordship.

The earlier Holland research retains a disagreement between institutional
summaries about Philip's 1428 title versus government and succession rights.
The selected campaign day is unknown. The modern rendition of the 12 April 1433
charter lists ducal, comital-palatine and regent/heir titles separately; it does
not certify an earlier start state. The workbook's Brabant-after-1430 statement
remains a workbook assertion pending its own historical source review.

The printed Arras terms distinguish a **personal French-land exemption** from
hereditary independence, and retain obligations after either ruler's death.
That does not turn the imperial county into a French fief. The final royal
ratification instrument remains uninspected. Such dated legal contexts inform
later personality design; they measure neither loyalty nor temperament and add
no numerical AI values or new native profiles.

## Source and publication boundaries

No source was refetched. This review reuses exact attributed evidence from
immutable identity pin `ea51362ceab224f0817c75e0dd50f7f9aec75adf` and Arras pin
`e29fe0e0d796201679362569722ff285cd8b070c`. Their code is not imported or amended.
`evidence-anchors.json` retains exact claim/source snapshots and four Git-file
receipts. The principal institutional accounts are the DHS articles on the
[duchy](https://hls-dhs-dss.ch/fr/articles/007281/2005-02-16/) and
[county](https://hls-dhs-dss.ch/fr/articles/006624/2007-05-08/), alongside the
earlier Dutch archive/charter material and Cosneau's printed treaty edition.
The two DHS articles share a publisher; they are not independent primary
corroborations. Prior 403/access limits, modern-rendering limits, editorial layers
and uninspected manuscript/ratification status are preserved. These are packet
sources, not additions to the canonical S-number catalogue.

Accepted years are **1066, 1096, 1185, 1220, 1280, 1337, 1378, 1428, 1444**.
Main's existing configuration still contains 1415 in place of 1428. That known
reconciliation remains with the campaign owner; no held local campaign candidate
was read, imported or republished. Only the already-published original user
workbook and its pinned research extraction were consulted. Nine-year acceptance
does not select exact dates or seasons, and summer 1180 remains an editing fixture.

## Checks

Requires Python, Git (the four pinned local objects) and the existing `openpyxl`
dependency. From this directory:

```sh
python -B verify.py
python -B -m unittest discover -s . -p test_review.py -v
```

The verifier reconciles 27 cells, 20 opening-row references, 14 constituent rows,
both CSV/JSON pairs, original workbook cells, stable joins, source snapshots and
ten independently enumerated protected input files. Negative controls reject
backfilled 1378 union, premature 1428 membership, certified inherited dates,
rewritten source claims, blanket allegiance and incomplete source inventories.
This is new cloud source/data checking; prior host QA is not repeated or relabeled.
Executed: **18/18 checks and 8/8 regression tests pass**.

Only this research directory changes. Canonical registry/workbooks/exports,
aliases, English labels, AI authoring, native slots, ownership, map/location files
and runtime overlay remain unchanged. No final territory, forced outcome, ZIP,
native activation, merge or Main push. Geography → locations → faction holdings
remains mandatory. The sole DLVA Development coordinator owns integration and
qualification of any combined successor.

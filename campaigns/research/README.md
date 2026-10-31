# Campaign research packets

Batch 002 adds `CR-1066-SUCCESSION`, seven field-scoped assertions for Edward,
Harold, William and Edgar. Sources are the translated Anglo-Saxon Chronicle at
Yale Avalon, British Library manuscript commentary, Royal Household biographies
and English Heritage. Source URLs, locators, access and limits join through
`campaigns/events/sources.json`. No source text is reproduced wholesale.

This packet distinguishes events, supported role intervals and possible-occurrence
windows. Harold's interval runs from coronation to death, with both transition
days explicitly requiring review; it is not a definition of accession, undisputed
legitimacy or effective territorial control. Edgar's window records only relative
bounds; neither endpoint is an asserted election or submission day. William's
Norman title and English claim use broad evidence windows, not certified tenure
endpoints. A coronation date never determines the first recognition of kingship.
The English annals' account of Harold's designation and selection and Norman
accounts of William's entitlement are retained as distinct perspectives.

Query a proposed historical Julian date without selecting a bookmark:

```sh
python -B tools/build_campaign_candidates.py --review-date 1066-11-01
```

At that date the tool reports Harold outside the recorded interval, Edgar's
occurrence window uncertain, and William's coronation still future context.
It assigns no ruler. A July review falls within Harold's supported role interval;
6 January and 14 October require transition-day review. Every actual scenario
still has null exact date and null starting rulers/holdings/diplomacy/armies.
Research packet references are independent of event IDs, so historical assertions
do not become once-per-campaign execution instructions.

Validation checks people/source/entity/actor correspondence, reciprocal scenario
joins, duplicate assertions, calendar/date precision, explicit uncertainty and
non-promotion. Conflicting crowned-king intervals for different people need an
explicit conflict-schema review; overlapping contested claims are not exclusive
roles. Builder outputs carry the packets and their unresolved date reviews, plus
input hashes. Native adapter and calendar/persistence gates remain blocked.

Evidence limits: older composite translation, no manuscript collation, no full
critical-edition reconciliation, and retrospective/partisan accounts. The British
Library notes contradictory battle narratives and a possibly later D-text. Army
numbers, coronation officiant, uniform possession, oath content and exact Edgar
dates are not certified. Normandy still has no dedicated native actor mapping.
Ducal tenure endpoints and Norwegian claim chronology remain next research work.

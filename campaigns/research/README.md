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

## Batch 003: Norman bounds and Norwegian claim chronology

`CR-1066-NORMAN-NORWEGIAN` adds six assertions and three accessed sources. The
schema2 research-coverage envelope allows evidence outside the1066 bookmark year
without making1031,1035 or1087 additional campaign starts. The accepted nine years
and all starting-state fields are unchanged.

William's accession has no sourced day here. The Royal Household gives1035;
Avalon's consulted composite puts Robert's death and William's succession under
1031. Both source readings remain explicit alternatives. Their outer date window
is an uncertainty envelope, not a reign beginning on1January1031. No preferred
year is selected in the data. The endpoint uses9September1087, supported by the
institutional biography and the Chronicle's death after Nativity passage, followed
by Robert in Normandy. Title bounds do not certify continuous effective control,
regency, ducal land boundaries or an annexation of Normandy into England.

The later saga's chapter82 dialogue invokes a Magnus/Harthacnut inheritance
argument. It is recorded as a retrospective report with unverified authority,
without a dated public claim or proven treaty. The Royal Danish Library PDF text
was accessed at printed pp777–778; page images and original-language manuscripts
were not inspected. English Heritage supplies critical context and day chronology.
Tostig's collaboration, Harald's Norwegian title, Fulford and Stamford Bridge are
separate assertions, with primary Chronicle locators. No battle outcome, death,
alliance or York transfer becomes a native instruction. The source's inconsistent
Harald/Harold epithets remain a textual caution.

The new review mode reports `uncertain_start_boundary` throughout the outer
accession window and `supported_title_interval_chronology_open` in its supported
interior. The endpoint day remains `transition_day_review`. These are historical
evidence classifications and never starting-ruler eligibility decisions. Validator
checks prohibit dropping the conflicting source, choosing an accession year,
inconsistent endpoint envelopes, missing locators, invented actor correspondences
and promotion of the saga report to contemporary verified entitlement.

A related Oxford Historical Research article was discovered, but full-text access
redirected to an inaccessible endpoint; it is not used as a full-text authority.
Critical-edition resolution, ducal accession day, Norwegian accession/co-rule and
exact claim commencement remain open. This packet narrows the research queue;
it does not certify all1066 chronology or native playability.

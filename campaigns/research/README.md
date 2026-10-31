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

## Batch 004: 1096 office and Bologna letter institutions

`CR-1096-PAPAL-INSTITUTIONS` adds three assertions and a separate Bologna dated
notice. The Holy See's official chronology supports Urban's pontificate interval;
this is an ecclesiastical office, not automatic leadership of the Papal States,
control of Rome, or a settlement ownership assignment. The review keeps its
transition days explicit and selects no starting ruler.

The transmitted Bologna letter endorses Bernard and prescribes participation
permissions. The Latin transcription at Monumenta, CCX sections5,8–10,12, was
read directly; the year1096 is supplied by its editorial heading. Its subscription
has Pavia and XIII KalOct. The19September1096 dating is also in Thomas W. Smith's
2024 publisher preview. Bernard's endorsement is not his appointment date, and
the letter's date is not an assertion that its provisions first became universal
law then. The notice refers to active Bologna_Province as a location only.

Permission for clergy/monks, consultation for parishioners and wives' concurrence
for young married men remain audience-specific historical prescriptions with
unobserved compliance. The validator rejects universal scope, observed-compliance
claims and game enforcement. It also rejects equating pontificate with native
faction leadership. No recruitment restriction, departure, crusade declaration,
army spawn or victory is implemented. The existing Adhemar intention notice stays
separate and does not acquire actual-departure evidence from this letter.

Only Smith's publisher summary/opening was accessible, not the entire critical
chapter. Its caution about reconstructing a comprehensive papal plan is retained
without certifying every letter's transmission or chronology. UZH Corpus Corporum
redirected to an inaccessible endpoint; no access there is claimed. The letter's
Latin edition and official chronology do not certify rival obediences, holdings,
actual participant conduct, diplomacy or military starting states. All remain null
in the scenario. The packet and notice remain isolated review inputs.

## Batch 006: 1185 Jerusalem succession, separate source layers

`CR-1185-JERUSALEM-SUCCESSION` adds four review assertions: Baldwin IV's death
in1185, Baldwin V's succession account, Raymond's described regency, and earlier
administrative delegation as context. No exact death/accession/appointment day,
continuous regency interval, coronation equivalence or native leader is selected.
All three1185 occurrences retain full-year uncertainty. The earlier delegation
has an1183–1184 context window and is not silently moved into1185.

Fordham's William of Tyre selection12 contains both translated XXIII.1 and an
explicitly labelled modern addition by James Brundage. These are separate source
IDs despite sharing a page URL: CES-017 is the translated passage, while CES-016
is modern commentary. The latter's March death statement is not a contemporary
chronicle quotation. Bernard Hamilton's publisher prologue excerpt supports the
year but supplies no exact day here. Kane's death-date note was visible only in
search retrieval; publisher access returned403 and the Flinders abstract does
not expose that note. CES-019 remains an access lead, not a source for an adopted
terminus. No first-of-month date or speculative exact succession date is emitted.

The source heading's Raymond II versus adjacent Raymond III is retained as an
unresolved numbering issue; a neutral packet-local person ID avoids certifying
an ordinal. William's favourable portrayal and modern succession narrative are
not an impartial survey of political institutions. Co-kingship, sole kingship,
regency, guardianship, actual holdings and diplomatic truce clauses remain
separate open research questions. No Tripoli/Jerusalem merger is inferred.

Six data regressions protect attribution, year-level uncertainty, the exclusion
of inaccessible critical notes, regent/native-king separation and bundle content.
The full suite has102 tests, including all thirteen coordinator rejection cases.
The acceptance correction is still independently pinned to195c85f / receipt25f4347;
this research successor changes no validator/builder bytes and makes no claim
about the coordinator's independent QA outcome. Native gates remain blocked.

## Batch 008: Acre documentary attestations

Charter body and editorial heading remain separate. Day precision awaits edition
checking; no property, revenue or custody change is inferred. See CES-020/021.

## Batch 009: Latin subscription date for the Acre grant

Strehlke1869 p17 no18 (cartulary I,9 no11), accessed as Internet Archive OCR,
has a closing `kal. iunii` following its1185 year/indiction dateline. The online
translation omits that closing day phrase. CES-022 records the Latin edition
separately; CES-020/021 retain the previously consulted translation/header. The
three stable documentary-role assertion IDs now use1June1185 as the document
date. This is a point attestation, not a continuous tenure, accession, regency
appointment, custody or scenario start. The surrounding succession assertions
stay year-level uncertain, and every actual start/state field remains null.

The day before/on/after reviews report future context, dated-fact review and past
context. No new executable event or actor assignment follows. Four new regression
methods protect the source locator/access limit, review boundaries and separation
from succession/start chronology; the earlier date-precision test follows the
new evidence. The policy-corrected validator/builder bytes remain unchanged.

Only edition OCR was inspected: the PDF timed out, page-number endpoint redirected
to an inaccessible host, and the bookreader page was unavailable. Page-image and
manuscript checks, and Mayer2010 re-edition comparison, remain open. Do not
describe this as completed critical/manuscript collation. Next obtain the May1185
charter or critical regency/guardianship discussion before adopting a death or
accession terminus; otherwise advance the scoped1096 actor queue.

## Batch010: reported May attestations and chronology limits

CES-023 is Mayer's1959/60 study, with pp183–185 text and pp184–185 images inspected.
Two reported16May attestations remain separate from primary charter collation.
His argument distinguishes title use from appointment and replacement from death;
the earlier narrative date conflict remains unresolved. No death/start bound is
changed. Delaborde43, newer criticism and guardianship evidence remain open.

## Batch011: first1220 Transoxiana increment

Three field-scoped assertions and two non-executable city contexts use translated
Ibn al-Athir/Juvaini and institutional scholarship. Bukhara's reportedFebruary
fall andMarch encampment remain distinct, unreconciled stages; both cities keep
year-only occurrence windows. Earlier khutba/sadr intervention is1217–1218
context, not a certified1220 ruler or religious starting state. Numbers, sweeping
logistical claims, hostile ethnography and later ruins are not simulation inputs.

The current crosswalk represents Bukhara and a Samarkand extension, with empty
fixture owners and uncertified frontiers. Joins are location references only.
Native mongols/kwarezm slots certify no1220 leadership or lifecycle. Existing
policy checks now exercise six records; no validator or engine API is added.
Oxford's chapter redirected to an inaccessible endpoint; Juvaini is an edited
excerpt, with full Boyle/Persian collation pending. Next inspect detailed
siege/citadel chronology or broaden1280 institutional/primary research.

## Batch012: Moclín1280 narrative and limits

The chronicle quotation accessed through Martínez Martín is a separate source
layer from his22June commentary and Cervantes' qualified23June identification.
A June-wide window preserves the disagreement;21June remains an uninspected
403-source lead. The escort/ambush account distinguishes wounds from later death.
Ayala's loss-population caution prevents turning reported totals into units.
No forced outcome, institutional merger or exact Moclín region join is emitted.
Full chronicle/manuscript and Arabic comparison remain open. Next1337 anchors.

## Batch014:1337 Aquitaine documentary preparation

Gascon RollC61/49 m40 entries1–2 supply two document dates; the calendar is
separate from its editorial introduction. Shipping authority and victuals office
appointment establish neither sailing nor deliveries or continuous office.
A secondary confiscation account remains year-level context pending the actual
instrument. Legal declaration, notification, possession and conquest are distinct.
No force is spawned and no war/ownership/title state changes. Southampton host
timed out; the project's gasconrolls.org edition text was accessible. Manuscript
images/Latin and confiscation instruments remain uninspected. Next1378 schism.
Raw-overlay provenance correction013 stays separately pinned and its coordinator
exact-repro follow-up remains open. New builds verify actual raw overlay bytes.

## Batch017:1378 rival elections and challenges

Three assertions/two historical contexts separate election evidence, coercion
allegations and rival claims. Latin declaration, translated excerpt and critical
chronology retain2/5/9August readings without treating them as one document.
Urban's paired official dates do not equate election and coronation. Clement's
September context keeps local obedience/recognition open, with no claimant
faction, territorial transfer or deposition. Only relevant Kaminsky introduction
and notes were inspected; manuscript and full documentary collation remain open.
The ecclesiastical entity reference assigns no Papal States land or native actor.

Batch025 resolves the publisherPDF access gap through the ADS mirror of Small.
Relevant Latin clauses and subscription support two additional attributed assertions;
printed-version comparison remains separate. No new event execution is added.
Manuscript/signatory collation, damaged OCR and original muster remain open.
Checks use the024process-gated receipt workflow; all starting states remain null.

Batch026 adds1378curial-justice review inputs from Zutshi Appendix4–5.
Three assertions separate petition,conditional relief and hearing from outcomes.
Written9/17June labels are not certified issue/receipt dates; the editor’s
production warning and internal date discrepancy remain explicit. No event or
native ownership/tax/office instruction is added. Guard024awaits independentQA.

Batch027 adds1280institutional context:an earlier copied fiscal directive and
a later reported master-title attestation. Temporary demand restrictions retain
exceptions; neither establishes actual compliance or continuous1280office.
Original copies/charters and merger chronology remain open; exact starts null.

> Current schedule (Ian, 2026-11-02 17:47 UTC): **1060,1100,1180 / 1225,1280,1330 / 1380,1428,1444**. Summer 1180 is the campaign under development. Prior bookmark discussions below are historical; their dated evidence is not retimed. See [the migration contract](../docs/CAMPAIGN_SELECTION_1747.md).

# 1066 English pilot follow-on

This separate working-file increment supersedes the earlier July hypothesis for
the pilot. The original four-file patch and both earlier archives are preserved;
no additional archive is created. No shared/native/calendar files were edited.

The proposed start is **7 January 1066**, using the historical Julian date label.
Harold was crowned on 6 January according to the existing Chronicle research and
the [Royal Household chronology](https://www.royal.uk/harold-ii-r-jan-oct-1066?page=1).
The next day is selected as a scenario proposal inside his supported role interval,
avoiding the transition boundary and retaining the year's later invasion choices.
It is not an asserted event date or a qualified engine epoch. Exact hour is unset.

The new Essex evidence is a directly readable scholarly primary-source database
entry: [PASE Domesday, Gilbert](https://pase.ac.uk/domesday/name/2746/), property
table **Essex B3k, Colchester, Holder 1066: Harold, earl**. This retrospective
property record supports the pre-Conquest association; it does not itself date a
whole county transfer. England's crown jurisdiction at the proposed date is an
explicit continuity inference. Neither the 1086 tenant-in-chief nor the later
abbot is assigned to 1066. Local property holders are not made independent factions.

The London–Essex decision is now concrete: **propose `DLVA-0021`, Kingdom of
England, for target `London_Province`**, using both `London_Province` and
`Essex_Province` source constituents. The missing-Essex evidence hold is closed at
the proposed date. The existing editor link `england` is recorded as a reference;
native actor allocation and whole-polygon boundary certification remain separate.
Population, garrison and troop numbers stay unset.

Use these working files:

- `campaigns/start-plans/1066-english-pilot-02.json`: complete five-place pilot plan
  with exact source/member identities, citations, limits and the date proposal.
- `1066-STARTING-DECISIONS.json`: compact integrator-facing decisions for the date,
  ruler, merged owner, retained 1415 year and selected 4tpy design.
- `PILOT-REVIEW.json`: fresh, compact validation of the substantive pilot, replacing
  large empty worldwide tables as the primary result of this increment.
- `CALENDAR-4TPY-REVIEW.json` and `tools/review_campaign_quarters.py`: calendar
  compatibility evidence and reusable three-calendar-month planning windows.
- `RESEARCH-DESK-QUESTIONS.json`: dated person/place questions for the parent to
  route once to the shared research desk. Essex/London is marked completed here.
- `VALIDATION.json`: direct checks, before/after coverage and exact input hashes.

## Four turns per year

The user selected **4 turns per year, each 3 months**. The start-relative planning
windows for this proposal are:

| Turn index | Inclusive start | Exclusive end |
| --- | --- | --- |
| 0 | 1066-01-07 | 1066-04-07 |
| 1 | 1066-04-07 | 1066-07-07 |
| 2 | 1066-07-07 | 1066-10-07 |
| 3 | 1066-10-07 | 1067-01-07 |

These are three **calendar months**, not an assumption of 90 fixed days. They are
planning windows, not four invented native season names. Historical context at
Hastings on 14 October falls in the last window; no battle or outcome is forced.
Pre-start succession facts remain context rather than queued executions.

The source editor fixture, source runtime overlay and supplied corrected map85
overlay all still say `timescale 0.50`. Arithmetic gives two year-fraction steps
per year; native behavior has not been observed here. The four-turn design needs
`0.25` or an equivalent qualified M2EX implementation. A temporary-copy probe
confirms the existing builder rejects a change to 0.25 because its calendar audit
hardcodes 0.50. This is a real integration conflict; no shared calendar was changed
and no 2tpy design was silently retained. Upgrade that contract and verify engine
dates/season labels, event timing and save persistence before native use.

## Integration boundaries

The plan remains bound to map **85pct-r2-geo1**, crosswalk SHA-256
`554a6b663a6af4c59d419bd9e8a1985cae6fc35a9ccfc89c5206cf9b4b37c795`, and the
explicit 1844→1841membership partition. New geography requires a new binding.

The accepted late years remain **1378,1415,1444**. The 1428 research is superseded
provenance, not a bookmark-selection blocker. No 1428 ownership is copied into 1415.
This correction supersedes the pending-selection wording in the older handoff.

The date, Harold role and merged-region owner are sourced implementation proposals.
Character age/location, armies, diplomacy, institutions/religion, native calendar
mapping and event adapters remain unimplemented. Official schema fields are kept
null in the source; proposals are not misreported as deployed starting states.
No editor/game, battle, movement or save/reload test ran. No global inventory or
consumer-closure claim is made. Movement research is not duplicated.

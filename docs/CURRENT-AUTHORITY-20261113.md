# Current development authority — 13 November 2026

This additive authority note records Ian's later directions, as supplied by the
root coordinator, for the selected source36 authoring profile. It supersedes the
earlier instructions listed below as policy; it does not rewrite their dated
evidence or assert that native files implement every current policy.

## Development and historical stop

At 12:34 UTC on 13 November 2026, Ian expressly resumed:

> Full force development on DLVA

This supersedes the general stop and deferred-work directions in the
[development stop handoff](../DEVELOPMENT-HANDOFF-20261113.md), including its
statement that the stop supersedes earlier ongoing-development directions.
That handoff and its inactive packets remain exact historical records, not the
current authority to stop all development or an instruction to restart old chats.
The present bounded assignment leaves the other five lanes paused. One writer
per area, source pins and all specific review/approval gates still apply.

This note authorizes no push, PR, merge, installation, cleanup or native test.
Publication of this revised candidate needs specific new approval after review;
the earlier source39 review does not certify its successor automatically.

## Adopted historical opening reference

Ian supplied:

> June 14, 1180

and then directed:

> We'll use that date

June 14, 1180 is the adopted historical opening reference. This supersedes the
earlier unspecified day within summer 1180, including the stop handoff's
unadopted 1 July proposal. July 1 is not selected.

The existing [opening-reference metadata](../config/dlva-1180-opening-reference.json)
already records `1180-06-14` and is unchanged by this note. The user's adoption
does not itself verify a calendar conversion, astronomical calculation or engine
implementation. Native season/turn origin, timescale, aging, timers and dated
events remain separate contracts and qualification gates.

## Lower-tier commander default and scoped exceptions

Ian first directed:

> Village, Town, Motte & Bailey, and Wooden Castle don't get named Commanders, just garrison units.

He later qualified that default:

> The tier-commander rule can be flexible depending on Faction size and strength. smaller, weaker factions with only lower tier settlements shouldn't be excluded from having starting commanders.

Use a garrison-only default at those lower tiers, with scoped, evidence-backed
exceptions for smaller/weaker factions. A proposed exception must identify the
faction-size/strength rationale and the exact actor/bodyguard, host, costs,
upkeep and separate character-wage implications for review. This supersedes the
stop handoff's civil-village-only exemption and blanket commander requirement
for non-village sites including the lowest castle branch. Later strict or
unresolved-policy summaries are historical where they conflict with these
directions; a city/castle split must not be inferred to defeat the named tiers.

There is no automatic removal or movement of existing commanders and no
automatic appointment. No particular faction or settlement receives an exception
from this note. A suggestion to give every otherwise commanderless playable
faction one commander is not Ian's blanket mandate. Specific placement and native
leadership behavior still require their own reviewed evidence.

## Selected source and unchanged implementation boundary

[`CURRENT-SOURCE-BASELINE.json`](../CURRENT-SOURCE-BASELINE.json) remains the source
of truth: source36 is selected at `authoring/current-source36/data/`. Source38
Manuel and all held feature proposals remain excluded. The current source gate
remains `SOURCE_AND_PLACEMENT_CONTEXT_VALID_BETA_HELD`; the shared 4116 map retains
the known duplicate-port startup risk. This note qualifies no runtime or save.

No date, actor, army, settlement, tier or native data file is changed here.
Existing metadata and native files must be checked against each future proposal;
current policy is not evidence of an already implemented placement or timer.
Protected installed Beta, saves, failed runtime/cache and recovery dependencies
remain separate and untouched. Historical handoffs, sealed candidates and prior
validation results retain their original scope and bytes.

Use the [current README](../README.md) for the authoritative source verification
and fresh source-only export commands. Private conversation and transfer access
references are deliberately absent from this public note; exact supplied
authority is preserved in the private review handoff.

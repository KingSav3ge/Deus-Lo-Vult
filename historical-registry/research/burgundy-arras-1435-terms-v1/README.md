# Burgundy: Arras terms and citation scope, 1435

This supplements the separately pinned Burgundy identity review at
`ea51362ceab224f0817c75e0dd50f7f9aec75adf`. It adds six field-scoped claims,
four typed term records and an English-counterparty identification review.
No canonical registry, alias, profile, native slot or territorial assignment
changes. These are later reference instruments, not new evidence for a 1428
starting state or mandatory future events.

## Sources and the actor-identification correction

The [1 October 1435 instrument](https://actesprinciers.huma-num.fr/corpus/Bourbon/Charles_i/1435_10_01a)
recites ducal undertakings, including conditions on Somme grants. The
[7 September 1435 edition](https://actesprinciers.huma-num.fr/corpus/Bourbon/Charles_i/1435_09_07a)
uses copy C inside that same surviving instrument, ADN B 304, no.15660.
They are two diplomatic texts presented on two pages, with one shared surviving
primary-witness group for the consulted editions. The listed September original
was not seen by its editor; an intermediate vidimus is reported not found.
No manuscript pixels were inspected here.

Both **modern editorial summaries** identify the contemporary English king as
Henri V. The transcriptions use the English royal office without that personal
ordinal. The Royal Household's [Henry VI chronology](https://www.royal.uk/henry-vi)
places his first English reign in 1422–1461, while its
[Henry V chronology](https://www.royal.uk/henry-v?page=1) ends that reign in 1422.
Accordingly, `actor-citation-review.json` rejects the editorial ordinal for an
automatic 1435 actor join and records Henry VI as a chronology-supported candidate.
It does not claim that the charter itself supplies that personal name, identify
an engine character, or erase Henry V from other dated contexts. The two Royal
Household pages share one publisher; only their English regnal chronology is used.

`transcription-scope.json` records a bounded name/office check of the parsed
transcription sections. It is not an authentication or independent manuscript
transcription. Short original excerpts, access receipts and response hashes are
retained; full article bodies remain in scratch rather than being redistributed.
The October page timed out in the web tool before direct HTTPS access succeeded.

## What the terms support

- The September English territorial terms are an offer with conditions, including
  reserved French rights. They do not establish English acceptance or ownership.
- The recited Somme undertakings distinguish possession, revenues, redemption and
  conditional return. The historical 400,000 old gold écus is not a game-currency
  setting. Relative deadlines remain reference text, without an activation date.
- Péronne and grants under other articles are exceptions to the specified letters.
  That scope cannot establish Péronne's overall owner or remove it from every
  Burgundian possession.
- The printed Somme exception word `sors` is preserved for legal/reading review.
  The explicit reservation in the English offer cannot silently settle that
  separate clause or become one legal status for the entire Burgundian framework.

The earlier **final personal-homage ratification hold remains open**. These texts
do not close it. Duchy, county and composite possessions retain their earlier
distinct IDs and relationships. A dated bargaining rationale is explicitly
historical inference, with no native profile key or numerical controls.

## Verification and handoff

From this directory:

```sh
python -B verify.py
python -B -m unittest discover -s . -p test_review.py -v
```

Executed: **20/20 checks and 7/7 tests pass**. Negative cases reject Henry V as
the 1435 candidate, double-counted witnesses, an offer promoted to acceptance,
écus promoted to engine currency, an expanded Péronne exclusion and a 1435
instrument silently used to fill the 1428 start. Source joins, protected input
hashes and explicit UTF-8 excerpt reads are checked. Historical truth and native
behavior are not certified by these checks.

The independent Windows-owner relay has closed the separate decoder/cold-build
hold at `4fe59667004194c03f04617363f3df5001ed26f0`: actual default-cp1252 cold
generation, 33 verifier checks and all 17 tests pass. Its reported receipt SHA-256
is `4dd6dc719c0c52bb4c83d410a3919f96c78ca58ae77f7b1efafc0f7ac47dd55c`.
This cloud session has not independently read the Windows receipt.
**That correction is not inherited by this research-only branch.** The coordinator
must combine exact reviewed components and qualify the combined source.

Main was inspected at `c8881a316448547b57436c8ca2e889a7af652ec4`. PR20, the
decoder successors, PR22's authoring/identity pins and the held unpublished
campaign candidate are untouched. Geography → locations → faction holdings
remains the required order. No mod ZIP, runtime adapter, merge, Main push or
new source-library record is included.

# Burgundy: distinct identities and relationships, v1

This is an attributed research successor, not an import into the 366-record
canonical registry. All three existing records, IDs, aliases, classifications
and inherited dates are preserved in `review.json`.

| Stable record | Identity | Bounded relationship review |
| --- | --- | --- |
| DLVA-0044 | Duchy of Burgundy | French royal fief/appanage context; later personal homage exemptions need their own dated scope |
| DLVA-0057 | Free County of Burgundy / Franche-Comté | Separate imperial county; shared rulers do not put it under the duchy's French dependency |
| DLVA-0045 | Burgundian State | Composite possessions with constituent-specific obligations; no invented single overlord or official kingdom title |

Historically important subordinate polities remain distinct design factions.
Their inclusion does not require full sovereignty, simultaneous independence,
native-slot allocation or duplicate settlement ownership. Research-only aliases
remain separate from the preserved canonical aliases and localization keys.

## What the evidence changes

Eight field-scoped claims replace a generic shared-name assumption with dated
questions. The inherited duchy start 1032 and county start 982 remain unverified;
the reviewed accounts use different documentary, dynastic and institutional
milestones. County/duchy reunion in 1384 is not proof of legal absorption.
The inherited composite start 1384 remains an aggregation anchor, with no newly
invented constitutional founding day. The outcomes after 1477 must be reviewed
separately for the duchy, county and other possessions.

The [DHS duchy account](https://hls-dhs-dss.ch/fr/articles/007281/2005-02-16/)
and [county account](https://hls-dhs-dss.ch/fr/articles/006624/2007-05-08/)
are institutional secondary sources from the same publisher. They are not two
independent primary corroborations.

For the accepted **1428** campaign year, the original uploaded workbook's seven
relevant rows are preserved exactly, including conditional Hainaut/Holland,
Brabant's warning and separate ducal/county constituent records. This packet
does not read or import the held unpublished campaign-owner candidate.
No exact starting day is chosen. A reference to the 3 July settlement cannot
silently decide whether the campaign starts before or after it.

[Nationaal Archief's account](https://www.nationaalarchief.nl/beleven/onderwijs/bronnenbox/jacoba-van-beieren-1433)
separates Jacqueline's title from Philip's government and inheritance rights in
1428, with a further transfer in 1433. A previously accessible
[Delft city-archives summary](https://www.stadsarchiefdelft.nl/delft365/de-zoen-van-delft/)
instead says Philip became count in 1428. Both statements remain attributed;
the original 1428 treaty and its implementation require further review.
Their differing marriage chronologies are also retained without selecting a new
exact date. Holland/Zeeland narrative evidence does not automatically certify
Hainaut's detailed administrative state.

The [modern Dutch rendition of the 12 April 1433 charter](https://paleo.digitalscholarship.nl/dossiers/8/hertaling)
lists ducal, palatine-count and regent/heir titles separately. This is a useful
title/relationship witness, not an independently inspected parchment or a map of
actual control. The interactive transcription page did not expose a complete
text edition in the inspected view and is not used as one.

The [scholarly edition of the 21 September 1435 undertaking](https://actesprinciers.huma-num.fr/corpus/Bourbon/Charles_i/1435_09_21a)
is primary textual evidence established from archival **copy B**, ADN B 304,
no.15658. Its inserted royal commission permits an exemption for Philip
personally from homage. This packet does not promote that limited mandate into
a separately checked final ratification or permanent independence for every
territory and successor. No manuscript pixels were inspected here.

## Access, personality and implementation limits

Seven of eight source/access records contribute content. Direct HTTP access to
the two DHS pages returned 403; the web tool supplied their text. Delft was read
successfully once; subsequent direct and web attempts returned 403. Its short
excerpt is explicitly attributed to the earlier successful read, not presented
as a fresh full-response capture. The 1435 edition initially timed out in the
web tool and was then read successfully through direct HTTP. Source receipts
distinguish raw HTTP hashes, parsed text and captured web excerpts.

Three dated personality rationales in `personality-rationale.json` are labeled
historical inference. They concern negotiated rights and changing dependencies;
they are not measured temperament, uniformly loyal member profiles or new native
controls. No personality number, profile assignment, script or native adapter
changes. Holdings remain provisional behind geography, locations, then factions.

From this directory:

```sh
python -B verify.py
python -B -m unittest discover -s . -p test_review.py -v
```

Executed: **19/19 structural/provenance checks and 7/7 tests pass**. Controls reject
county/duchy conflation, a copied French overlord for the county, an invented
campaign start, suppressed conflicting evidence, blanket independence and native
personality numbers. These checks do not certify historical truth or gameplay.

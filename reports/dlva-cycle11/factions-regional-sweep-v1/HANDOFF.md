# First regional sweep for the 1180 campaign

Alpha 1.10 source `ac3dd9cbb512312cb07767a38311c5d502a7c149`, tree
`e9968de6e1efd9b7672aab94ce662fcd1dd0112e`. Held evidence for the phase after
the Stuttgart height gate and a separate region-work release.

## First partition

Use the native definition sections Britannia, Hibernia and Scandinavia,
ending immediately before Belgica. Join their exact region tokens to the
current crosswalk stable IDs. The sections contain 49 IDs, of which 41 are
active and eight are inactive context. This leaves 1,577 active IDs for
subsequent partitions, including later appended identities and five active
wastelands. The review assigns no candidate to these deferred IDs. This is a
work partition. The older terrain partition report explicitly leaves
political frontiers uncertified.

The current scene says Summer 1180. June 14 is the historical reference and
April 14 Julian belongs to the separate offline design. Neither is an exact
engine day. The historical owner proposals below are for the named seats at
the opening and remain held for the exact footprint and actor checks.

| Priority | Stable ID and seat | Current owner in both scenes | Proposed historical representation | Blocking dependency |
| --- | --- | --- | --- | --- |
| 1 | 42, Odense | Sweden | Denmark. Valdemar I's February 1180 charter addresses St Knud's monastery and his Odense court. | Review the Funen mask and preserve or qualify the host for Swedish general Asbjorn. [Diplomatarium Danicum no. 89](https://tekstnet.dk/books/dipdan/1180/dd_11800206001/) |
| 2 | 10, Carlisle | Scotland | England at the town and royal castle. Howden records an English keeper and a conditional surrender in 1174. William was subsequently captured. Henry II's recorded visit and works in 1186 bound the other side of the opening. | Review the current Cumberland mask and the host for Scottish general Aengus. Scottish raids and earlier custody supply no blanket district boundary. [Howden, 1174](https://sourcebooks.web.fordham.edu/source/1173hoveden.asp) · [English Heritage](https://www.english-heritage.org.uk/visit/places/carlisle-castle/history/) |
| 3 | 40, Roskilde | Sweden | Denmark. Valdemar's earlier grant and the June 1180 papal confirmation show Danish royal authority alongside distinct church rights. | Confirm the Zealand seat-to-mask join and preserve or qualify the host for Swedish general Alf. The June letter confirms older grants. [Earlier grant](https://tekstnet.dk/books/dipdan/1158/dd_11581201101/) · [Papal confirmation](https://tekstnet.dk/books/dipdan/1180/dd_11800629001/) |
| Held separately | 1, Shetland | Scotland | Norway as realm representation under the existing restriction. Local rule by the Orkney earl precedes direct Norwegian Crown rule in 1195. | The Scotland section's opening leader, Amlaib, is on the Shetland marker. Resolve the actor's host, attachments and first holdings before considering an ownership change. [Historia Norwegie and commentary](https://medieval.wiki.uib.no/Historia_Norwegie) |

The proposed receiving factions are already declared, listed as playable,
and have settlement blocks in both scenes. These are source observations.
The current base creators for Odense, Carlisle and Roskilde already match
the proposed historical representation, even though their two scene
creators match the existing scene owners. Creator fields do not establish
ownership. The source crosswalk owner matches the scene owner for every
reviewed row. No blanket creator or faction-token change is proposed.

Lund (41) is the Danish control. Skane (39) remains unresolved because its
region token points to Skåne while its source settlement is explicitly
`Western_Sweden_Review`. The source currently places it under Norway,
with Denmark as base creator. Map must establish the intended carrier
before any political inference is made. Both controls have null proposals.

## Replay

`SWEEP.json` records the 41 active IDs, inactive context, reviewed row
preimages, both scene block hashes, native declaration lines, marker actors
and source/evidence pins. Every native edit field is null. To reproduce the
partition, take the region headings between the four marker comments named
above and filter the crosswalk join on `active=true`. For each finding,
use the existing `tools/validate_settlement_cores.py` parser to reproduce
the two settlement-block spans and hash their raw bytes. Read owner from
the enclosing faction section and creator from the settlement body. Use
the region definitions for the base creator and the marker coordinates for
the actor lookup. The first-settlement ID shows order in the scene, without
claiming the engine's capital rule.

Cold patch checks used a disposable receiver with the eleven exact inputs
in the matrix, verified against the parent Git tree. The add-only inverse
is `git apply --reverse --check`, then `git apply --reverse` on the same
patch. It removes only this note and the matrix. No height, region, game,
actor, calendar or runtime input is included.

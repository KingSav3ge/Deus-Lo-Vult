# Opening actor host review

Alpha 1.11 `cf4fbe9a2f868e6be5e35f8459e6e2b236dbec42`, tree
`ff62bca30ba345e3e9c4094cdab2a311d72229af`. Hold all four relocations.
This review adds evidence for the deferred region phase. The Stuttgart
height gate and separate region release still precede any physical work.

| Current seat | Bound opening actor | Source stack at marker | Disposition |
| --- | --- | --- | --- |
| Odense 42 | Swedish general Asbjorn | Peasants, one company | Held. Every Swedish settlement marker is occupied. |
| Roskilde 40 | Swedish general Alf | Peasants, one company | Held on the same constraint. Odense and Roskilde cannot serve as a fallback for one another. |
| Carlisle 10 | Scottish general Aengus | Peasants, one company | Held. Every Scottish settlement marker is occupied. |
| Shetland 1 | Scottish leader Amlaib | NE Bodyguard, one company | Held. The host search has the same collision and would also affect the faction leader and bodyguard placement. |

## Exact source constraints

Each faction has eight authored holdings in both scenes. The Imperial
scene gives all sixteen markers one same-faction actor and one attached
army stack. Thirteen of the sixteen markers belong to the first 41.
The extra holdings were checked only for vacancy, without extending the
authority review. The Editing scene has no actor at those sixteen
markers. Its empty markers are not Imperial vacancies. The region TGA
confirms a black town marker with cardinal support from each stable
region's own colour. This confirms marker attribution only.

Every reviewed settlement block contains zero inline unit records. Moving
any of the four bound actors with his stack removes the only source army
stack observed on that marker. The destination search found zero unoccupied
same-faction settlement markers. Moving a stack and conserving its unit
definition cannot solve those two constraints. The pinned EDU confirms
nominal Peasants 80 men, 590 value and 59 upkeep, and NE Bodyguard 16 men,
1,665 value and 166 upkeep. Both definitions list Sweden and Scotland.
The receipt makes no native garrison, recruitment, manpower scaling or
billing claim. It approves no off-seat coordinate, extra company,
reflagging, name, history for a generic actor, or change in first holdings.

Bain volume I, printed p. 23, no. 155 calendars Robert de Vaux's Cumberland
account, rendered by Roger of Leicester for him, in the Pipe Roll of
26 Henry II, rot. 4 dorse. This independently witnesses English county
fiscal administration in the relevant period. The calendar cannot supply
the 1180 perimeter of the DLVA Cumberland polygon or an exact-day actor
placement. The calendar was read from the local scan. The original roll
was not examined. [Bain, no. 155](https://electricscotland.com/history/records/bain/CalendarOfDocsVolume01Page008Years1065To1212.pdf#page=23)

Shetland's local lord in 1180 was Earl Harald Maddadsson under Norwegian
overlordship. Sverre's 1195 settlement separated Shetland from the earldom
and brought its revenues directly to the Norwegian Crown. Neither the
later settlement nor the realm-level gameplay label establishes direct
Crown dues in 1180. This evidence cannot turn the existing Amlaib actor
into Harald. [Historia Norwegie, V.3 and commentary](https://medieval.wiki.uib.no/Historia_Norwegie) · [Wærdahl, *Incorporation and Integration*, chapter 3](https://www.degruyterbrill.com/document/isbn/9789004206144/html)

## Reproducible handoff

From the exact hydrated input root, run:

```bash
scope=reports/dlva-cycle12/factions-actor-hosts-v1
set -o pipefail
python3 -I -B "$scope/verify.py" --root . | cmp - "$scope/RESULT.json"
```

The nine pins in `INPUTS.json` bind the selected receiver. Acquire the
EDU as exact Git blob bytes. The raw Contents response used during intake
was four bytes longer and was refused. The canonical blob matches the
tree and selected manifest. The map pin binds the hydrated LFS body.
The verifier only reads these inputs and produces JSON on stdout. Its
fictional positive control preserves a separate local company, moves a
fictional stack to a vacant friendly settlement and reverses exactly.
Four negative controls cover enemy ownership, unproved land, an occupied
destination and removal of the last local company. It emits no modified
scene or actual relocation coordinate.

Bring forward the two dependencies separately if this is resumed after
height. Map must qualify a truly vacant friendly host and its placement
mechanism. Campaigns must review how the original site keeps units
without changing faction identity or stripping the moving actor. For
Shetland, leader and bodyguard continuity require separate review too.
The add-only patch inverse removes these four review files with
`git apply --reverse --check` followed by `git apply --reverse`.

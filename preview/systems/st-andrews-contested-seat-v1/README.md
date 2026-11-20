# St Andrews contested seat, 1180

Cycle 7 offline Systems fixture on Alpha 1.6
`de45ca94d7b2b15ad77f666c119bdca0afd01485`, tree
`04100170c940475b0d85a3493ee30259d67ccbca`.

## Historical observations

At the preview's 14 April opening, John the Scot is elected, Hugh is already
consecrated with King William's backing, and possession of the see is
contested. The annal establishes those starting roles without fixing which
papal decisions or proceedings had happened by that exact April day.
[Melrose, f. 22v](https://www.melrosechronicle.gla.ac.uk/pages/viewer.html?folio=22v&lang=lat&source=faustina)

Both chronicles report one consecration of John at Holyrood. Melrose names
Alexius and Matthew of Aberdeen and gives the Roman date corresponding to
8 June. Anderson reconstructs 15 June from the Pentecost octave, with Pentecost
on 8 June. Both dates are Julian readings for the same event. Melrose reports
that John left without possession of the bishopric.
[Melrose, f. 23r](https://www.melrosechronicle.gla.ac.uk/pages/viewer.html?folio=23r&lang=lat&source=faustina) ·
[Holyrood, pp. 168 and 192](https://deriv.nls.uk/dcn23/1266/1376/126613769.23.pdf)

Melrose places an interdict on the St Andrews diocese before the ceremony in
its account. The fixture keeps that observation undated. Anderson's notes
distinguish the broader interdict and royal excommunication discussed for
1181. The later measures are outside this fixture.
[Melrose, f. 23r](https://www.melrosechronicle.gla.ac.uk/pages/viewer.html?folio=23r&lang=lat&source=faustina) ·
[Holyrood, pp. 165–168](https://deriv.nls.uk/dcn23/1266/1376/126613769.23.pdf)

## Review rules

`SeatState()` represents the opening. `review(state, ...)` takes the count of
completed **synthetic** rounds and an independently confirmed observation.
The [fixed-quarter preview](../fixed-quarter-calendar-v1/CONTRACT.json) reaches
1 July after one completed round. The boundary makes evidence eligible for
review. A confirmed observation submitted before it leaves the state alone.

| Observation ID | Required scope | Required historical roles | Date input |
| --- | --- | --- | --- |
| `john_holyrood_consecration` | `holyrood` | John the Scot as consecrand, Alexius as legate, Matthew of Aberdeen as consecrator | 8 June, 15 June, or unspecified |
| `st_andrews_diocesan_interdict` | `st_andrews_diocese` | Alexius as the legate in the account | Unspecified |

Each observation is recorded once. The two June readings share one ceremony
ID. Repeating either reading leaves the same state, and the seat remains
contested. Each observation requires its own confirmation. Evidence may be
reviewed in either order without changing the historical sequence reported
by Melrose. Missing actors or confirmation, extended sanction scope, attempts
to award possession, and exact April papal-stage guesses are refused.

All actor IDs are historical labels for offline evidence. This fixture has
no game hooks, actor bindings, calendar writes, or save effects. The native
trial remains `NOT_RUN`.

```sh
python3 -I -S -B -m unittest discover -s preview/systems/st-andrews-contested-seat-v1 -p test_seat_review.py -v
```

# London Settlement Details evidence

Alpha 1.6 commit `de45ca94d7b2b15ad77f666c119bdca0afd01485`, tree
`04100170c940475b0d85a3493ee30259d67ccbca`. The prior London input proof
remains in force. This review advances the identity of the scroll only.

## Selected scroll witness

`runtime-overlay/files/data/export_descr_advice.txt` is the exact 666,979-byte
body for logical `data/export_descr_advice.txt` in the retained Projection71 B
map. SHA-256 `4d42abfaffbe15590983c3c5b78f9456dad930c7f314e7ef9f9e872552e9f86e`.
Lines 11690–11697 bind `0013_UI_Scroll_Settlement_Details_Trigger` to
`ScrollOpened advanced_settlement_info_scroll` and exclude
`data/world/maps/campaign/norman_prologue/descr_strat.txt`. Lines 12297–12302
independently name the same scroll in the `ScrollAdviceRequested` trigger.
These are advice conditions scoped to a scroll. London is supplied by the
existing opening scene, and the selected advice source supplies no per-religion
request or draw rule. A generic `SettlementPanelOpen` event does not identify
this scroll. A missing advice popup is inconclusive.

## Read-only receipt for an independently authorized observation

Start the receipt with `NOT_OBSERVED` for each of the three evidence columns.
Record one process/session, start time and PID, campaign, turn, selected
London/`London_Province`, screen-open interval and event ordering. Pin the
observed executable, effective configuration, mod root, region/scene, religion
descriptor and advice body to the nominated build. A source hash alone does
not attest to the inputs observed by that process. Pin each original log or
capture by byte count and SHA-256 and provide record offsets or frame times.
Use existing read-only evidence only. If any witness is unavailable, leave
that column unresolved.

Use the 12 exact routes in
`validation/religion-pip-coverage-v1/COVERAGE.json`. Include all 12 keys with
their same-run London shares, observed screen origin and independent columns:

| Evidence | What qualifies |
| --- | --- |
| Requested | A screen-attributed event names the religion key and exact logical request, including requests served from cache. Keep failed and successful requests distinct. A filename from generic preload or an archive-open event supplies no screen attribution. |
| Provider | A successful resolution is tied to that request or its explicit cache origin. Record the exact resolved loose path and body pin, or the container path and pin plus the exact member/index record and body pin or bounded member range. Use the accepted matrix to compare the pinned candidate. A basename, configured priority or an image alone supplies no provider attribution. |
| Rendered | A same-screen frame shows the identifiable religion pip and key or tooltip; record its location and frame time. If reporting a row as not visible, show the complete relevant panel region across any scrolling or pages. Keep unresolved clipping and coverage separate. |

For zero-share behavior, distinguish `NOT_REQUESTED_ZERO_SHARE` from
`REQUESTED_BUT_NOT_DRAWN`. The former requires an explicit same-screen skip
with a zero-share reason, or a complete screen-level decision trace with
zero-share attribution for that key. The latter requires a request plus
complete render coverage or an explicit no-draw decision. A missing pip in
a screenshot or no file read in a passive trace is insufficient. Missing
cache coverage leaves request suppression unresolved. Qualify each key
separately; all-ten suppression requires ten qualifying rows.

Use the prior nonzero Catholic and Heretic rows as attribution controls.
If available evidence cannot associate either positive control with this
exact screen, refuse a negative inference from the trace's silence. Keep
wrong scroll, wrong settlement, wrong case/path, mixed session and stale
hashes out of the joined receipt. Retain a partial result for whichever
independent columns are actually proven.

No runtime observation was made. Request selection, effective provider,
zero-share suppression and rendering remain unresolved.

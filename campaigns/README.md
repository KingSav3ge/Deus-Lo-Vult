# Isolated historical campaign candidates

These are implemented **review inputs**, not playable or installable native scenarios.
No 1180 holdings, generic leaders or armies are copied into a historical start.
All nine accepted years have independent files under `scenarios/`; unknown fields
remain null. Dates remain undecided, including engine season. Only Early Medieval
has initial event research; the remaining six catalogues are explicitly empty.

Run from repository root:

```sh
python -B tools/build_campaign_candidates.py
python -B -m unittest discover -s tests -p 'test_campaign_*.py' -v
python -B tools/build_campaign_candidates.py --output /tmp/dlva-new-review-bundle
```

Output must be a new directory. Nine `scenario-inputs.json` bundles contain joined,
chronologically ordered event records and start-date applicability classifications.
`BUILD.json` fingerprints all actual local inputs and outputs. No `descr_strat`,
`descr_events`, campaign script, localization override or native data is generated.
A full clone can run the same commands; this batch was executed using a GitHub
text-file subset. Binary rasters were neither read nor transformed. Source API
blob identities are preserved separately in `audit/source-receipt.json`; local
text snapshot SHA256 values describe the exact local inputs, including newline
normalization, not necessarily original Git blob bytes.

## Calendar and execution audit — batch 001

Source: cba29c6f63b8e8eddd956c07df88347192738463; main independently resolves to
61422607177de62a4ea4b076778196146d21be43. No previous implemented batches existed.
The complete, non-truncated recursive branch tree contains no AGENTS.md, campaign
script or Lua entrypoint. Both canonical and default-overlay scenarios use
`start_date 1180 summer`, `end_date 9999 winter`, `timescale 0.50`. This is source
syntax evidence; the half-year increment suggested by 0.50 is not a verified
M2EX mapping to days, turn callbacks, seasons or a custom calendar. No arithmetic
conversion to native event turns is emitted. Historical date labels stay Julian,
without Gregorian conversion; Julian century leap years are checked accordingly.

The overlay `descr_events.txt` contains one comment and no imported events.
`data/descr_event_effects.txt` defines sound/impact effects, not campaign events.
`data/text/event_titles.txt` has keyed localization entries, not event execution.
The larger historic/event-string resources are inventoried, not fully content-audited.
The only standalone script found is overlay `data/scripts/city_view.txt`: it sets
`view_city_event` inside a script block. This does not establish a persistent
campaign dispatcher or a save-safe event counter API. `dlva.cfg` configures the
mod/file-first/log/game settings and supplies no campaign scripting entrypoint.
M2EX source-constraints documentation does not verify calendar/event APIs for the
actual executable. A matched authoritative engine contract and native observations
are required before an executable adapter can be added.

All 33 canonical formation designs explicitly report non-executable status and
require province/dynastic/runtime bindings. Their dates never become automatic
unions or annexations here. The separate union owner currently has Swiss and
Hanseatic proposals on PR8; reviewed Forge evidence reports no canonical slot
allocation. The map owner's PR11 has cumulative Alps/Pyrenees physical candidates;
this batch uses only the unchanged current crosswalk for region joins. Neither
owner branch is edited or imported.

## Research and current limits

`events/sources.json` records URL, locator, access level, source type and limits.
`events/catalogue.json` contains three stable records:

- Hastings: institutional evidence for historical battle context. Normandy's
  registry identity DLVA-0040 has no engine actor; do not equate the 1180 England
  slot/Normandy ownership with a researched January or October 1066 setup.
- Adhemar: Urban's December 1095 letter, section 6 in Fordham's translated primary
  collection, gives an intended Assumption departure. The August 15 label is an
  explicit interpretation, not proof of actual departure or all crusader movement.
- Thessalonica: only a research lead with year precision. DIR full-text access
  timed out twice. Search evidence about siege arrivals does not certify capture
  chronology, ruler changes, or a day-level gameplay trigger.

All records have empty effects and null adapters. Historical context may describe
what happened historically even if a player's world diverges; it must never be
shown as a claim about the current game world. The dated notice concerns an
announced intention only. No battle, victory, death, spawn, union or ownership
change is forced. Once-per-campaign keys and missing-actor/persistence policies
are candidate contracts, not tested runtime behavior. The validator rejects
executable effects, unsupported adapters and conditional gameplay records until
that contract is deliberately upgraded with engine evidence.

The validator checks accepted years, reciprocal bookmark/event joins, sources,
registry identities, actual native actor declarations, active non-wasteland
crosswalk regions, date precision/intervals, dependency ordering/applicability,
duplicate IDs/state keys, repeated scenario events and changed fixture calendars.
Temporal classification distinguishes before, on, after and uncertain overlap
with a start date. An undecided start remains `start_unresolved`; there is no
implied January 1 or summer default. Unknown starting states are enforced by this
first schema; a later researched state batch must explicitly extend the validator.

Next: research date-bounded ruler/claim intervals for England and Normandy in 1066,
then 1096 actors and 1185 Jerusalem/Byzantine transitions. Find the matched native
calendar and campaign-script documentation. Add actual holdings only after joining
current crosswalk geography and an independently sourced dated political scope.
No default lifecycle repair, native test, release qualification or deployment has
been performed. Run broader package qualification only when preparing a combined
source edition; these workstream files are intentionally outside the sealed ZIP.

## Batch 002 continuation

The1066 succession packet and proposed-date review extend the foundation. See
[research notes](research/README.md). The packet does not fill starting-state
fields; all nine dates remain undecided and native_adapter_blocked stays true.
Batch001 checks remain historical; batch002 has its own exact tested-commit receipt.

## Acceptance correction, batch 005

Earlier passing test totals do not establish malformed-input acceptance safety.
The coordinator supplied thirteen counterexamples; see
[audit correction](audit/ACCEPTANCE_FIX_005.md) and the separately pinned successor.

Batch018 adds1415 conciliar-authority and conditional-service documentary review inputs.6April decree and29April contract dates do not select a start, certify universal obedience or spawn armies. Earlier30March decree version is distinct. The Tunstall translation was available only as an indexed excerpt after a direct timeout; original French/full clauses and muster remain uninspected. Builder/auditor and all native states remain unchanged/blocked.

Batch019 adds1444 diplomatic-document and Varna review inputs.12June is the Latin document date; requested reciprocal oath does not certify its performance or a peace interval. Printed122–123 left-column excerpts were checked against page images to exclude the1489comparison. Full primary edition/manuscripts remain open. Varna_Province is an active location join only; fixture ownership is not historical1444control. The10November context never forces death, victory, union dissolution or successor. All nine starts remain undecided/native blocked.

Batch020 broadens1337diplomatic review:25June pardon/negotiation powers and27JuneColom security letter. Delegation, promise and actual compliance remain distinct.219inherits27Junefrom218; separate25Juneletter220does not replace its date.218.1has no names; no recipients invented. The same regnal roll contains1338entries, including498; these are not silently executed in1337. No actual pardons/alliances/payments/native allegiance follow.

Batch021 adds a derivative1337confiscation dossier:inventory-reported royal letters24May,subcommission3June and notification/refusal13June. These date labels do not upgrade the prior year-only assertion or establish possession. Dordogne’s institutional concordance identifies Périgord11/Gallica; the manuscript was inaccessible. SHAP’s indexedCarpentras lead retains a cited1338variant; fullPDFoversize and year/copy comparison remain open. The summary’s unnamed seneschal is not silently identified. Native states stay null/blocked.

Batch022 adds1444ratification review and22Septemberroyal letter. Annal15Augustlabel does not itself certify all-party ratification; Engel’s15AugustVárad reconstruction and Łukasiewicz’s4Augustconfirmation/antedating hypothesis remain separate.2007fulltext restricted,primaryannal/letter excerpts only throughEngel. Royal allegations do not adjudicate performance or trigger war/ownership; priorJune12document/request remain unchanged.

Batch023 adds qualified1415Tunstall service and Bohemian Protest reception. Academic retinue total24includesTunstall; originalmuster/accounts uninspected and apparentbattleattendance staysqualified. SeparateLancashirecompany is not added without overlap/strength evidence. EdinburghdatesProtest2September; translateddefense is an attributedclaim,not universalreligion. Foxe’s54sealtransmission differsfromEdinburgh100sealcopy; no aggregation/fullLatin certification. Nativefields remainnull/blocked.

Batch024 adds tools/run_campaign_qa.py for process-gated, source-pinned offline
success receipts. Use campaigns/audit/QA_RECEIPT_WORKFLOW_024.md; copy generated
SUCCESS.json unchanged, derive ledger counts from it, and retain failed RUN.json
as failure evidence. No manual success/count flag exists. Batch023's initial
false receipt remains preserved/superseded; corrected reception evidence and
all native blocking are unchanged. This is a QA script, not a scheduled task.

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

Batch028corrects the receipt guard:isolated standard-library/module resolution
and parent-validated completion of every discovered test. Test-written result
JSON is retained as untrusted evidence,not accepted counts. Read the028trusted
contract; independent QA remains pending and prior research receipts stay separate.

Batch029obtains/replays the exact coordinator fixtures and rejects repository
bytecode caches,which -B alone does not prevent reading.028cache counterexample
and024false-success evidence remain historical failures; independentQA pending.

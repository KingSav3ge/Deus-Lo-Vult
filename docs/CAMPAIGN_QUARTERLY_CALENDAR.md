# Quarterly campaign authoring

The selected authoring policy is **4 turns per year, three calendar months per
turn**. This patch adds calendar math, review output and explicit fixture-mode
validation. It edits no native campaign, start date, loader, shared calendar or map.
All official starting-state data and all nine selected years remain intact.

`config/campaign-calendar.json` selects `quarterly_4tpy` while declaring the existing
source fixture as `legacy_2tpy`. Thus a source build can review quarters while
preserving its `1180 summer` / `0.50` fixture bytes. The output reports that mismatch and
keeps native adapters blocked. If the integrator separately prepares a `0.25` fixture,
its explicit `fixture_mode` must become `quarterly_4tpy`; mixed or undeclared source
scales still fail. Absent policy preserves the original legacy workflow.

Supported validation modes are annual 1tpy/1.00, legacy 2tpy/0.50 and quarterly 4tpy/0.25.
These are declared numeric representations and offline math, not native gameplay
certifications. The user's selected policy remains quarterly. The old 1180 fixture
start/end guards and comment-only event entrypoint guard remain in place.

## Representation inspected before implementation

The pinned [upstream campaign bindings](https://github.com/EOP-Labs/M2TWEOP-library/blob/b525628d3d59f7b07a02bc1a2e615101aa29b516/M2TWEOP%20Code/M2TWEOP%20library/types/campaign.cpp)
and [official API reference](https://eop-labs.github.io/M2TWEOP-library/_static/LuaLib/index.html#campaignStruct)
expose a numeric `timescale`, turn counter and date fields, with binary
summer/winter season codes. They do not establish four native season names or
equivalence with this project's selected M2EX/Squirrel build. No runtime call,
include directive, season mutation or callback is guessed or emitted by this patch.

## Exact semantics

- Historical labels use the Julian leap rule, with no Gregorian conversion.
- Turn index 0 starts at an explicitly identified official date or review proposal.
  Unknown starts remain null. A native global-turn origin must be measured rather
  than assumed to be 0 or 1; faction callbacks are not clock ticks.
- Each quarter adds three months from the original anchor. If that day does not
  exist in the target month, clamp to month end. Subsequent dates use the original
  anchor again: 31 January→30 April→31 July, preserving the day without cumulative drift.
- Windows include their start and exclude their end. On 7 January 1066, the boundaries
  are 7 January, 7 April, 7 July, 7 October and 7 January 1067.
- Event evidence retains its exact earliest/latest labels and precision. Possible
  turn bounds are review context, not a chosen event day. Pre-start and boundary
  facts do not become queued executions. No historical battle/outcome is forced.
- Four logical quarter labels are authoring data. They are not four native season
  codes. The Features contract specifies a warm/cold compatibility proposal and
  keeps counter ownership, execution and persistence separate.

## Use

```powershell
python -B tools/build_campaign_candidates.py --root . --output NEW_EXTERNAL_BUNDLES
python -B tools/audit_campaign_build.py --root . --output NEW_EXTERNAL_BUNDLES
python -B tools/build_campaign_candidates.py --root . `
  --review-bookmark campaign_1066 --review-date 1066-01-07
python -B -X utf8 -m unittest discover -s tests -p test_campaign_calendar.py -v
```

The preview date remains a proposal and writes no bookmark data. The dated English
pilot and subsequent research reconciliation are separate authoring artifacts.
The source fixtures remain `1180 summer`; generating review bundles does not create a
native 1066 scenario. The independent hash auditor requires the new policy and model
in the receipt when selected: 38 inputs instead of the legacy 36. A mismatched calendar
receipt is rejected. The held campaign receipt guard is unchanged and is not used.

## Features handoff and native-only gates

`config/campaign-calendar-features-contract.json` defines the exact tick, epoch,
boundary, phase and counter vocabulary. Its 804-byte fragment binding was checked
read-only. The original fragment's local-turn alternation is not activated as a
quarterly producer; no donor source is copied into this patch. The authored
two-phase proposal holds a phase across consecutive quarters and is not a claim
that BB's different seasonal model has been accepted. Features must review its
consumers and cadence against this contract before producing a native adapter.

The upstream native season code for summer is 0; the DLV script counter's summer
value is 1. Tests protect that distinction. Neither value is written into the game.

Still required on one integrator-selected stage/engine: supported loader/API
binding, measured global turn origin/cadence, four ticks and date/aging behavior
across a year, actual binary season behavior, consumer/writer inventory, native
event ordering and save/reload deduplication/persistence. The six Features receipt
gates remain unverified. Existing physical-Escape restrictions are respected.
No editor/game launch, shared loader activation or global consumer audit occurred.

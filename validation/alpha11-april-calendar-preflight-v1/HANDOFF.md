# Alpha 1.1 Campaigns — one April calendar preflight control

Released-complete: one new offline regression control; no new calendar/carrier implementation.
Exact accepted input: 01d804f193709a27fc9eb9ed46504951448547c1
Tree: 03b9f76f07cc7681a87153aa68b48288a5824464
Private origin ref: codex/alpha10-source-sync-20261117 (independently matched).
Claim: /workspace/dlva-campaigns-alpha11-calendar-preflight-v1/** only.
Proposed receiving additions only: validation/alpha11-april-calendar-preflight-v1/test_preflight.py and HANDOFF.md.
No shared-source edit or new commit. Existing checkout remains clean on codex/campaigns-cloud-intake-20261113 at cde69128bc8901c61a4f41e60672cd47dbb0aed2; only the accepted origin tracking ref was fetched.

The unchanged Systems fixed-quarter preview already implements the requested arithmetic. The new single control pins nine exact input bodies, including that module/contract/25-test suite, both scenes, native inventory, provider map, existing June reference and original campaign_calendar.py. It verifies the cross-boundary contract on the accepted source instead of creating another date ledger or converter.

Offline preview: April14 Julian opening, index0; first interval [1180-04-14,1180-07-01),78 days. July1 starts index1; July13/14/15 remain index1 and July14 refuses boundary lookup. Later boundaries are October1, January1 and April1. No additional July14 turn is inserted. Played intervals are one-based; adapted indices are zero-based. The caller-supplied73/74 example is arithmetic, not an observed native origin/callback. Q2/Q3 both carry the preview's legacy Summer label, so repeated Summer alone is not a turn-completion test.

Preservation: both actual source scenes remain start_date1180 summer and timescale0.50. Exact source metadata retains414 selected inputs; exact provider map retains40 unique routes with no preview/validation provider. June reference and original calendar stay byte-exact. The patch contains only the two inactive validation additions; no native/provider body, selector, actor, prose, script, cfg or runtime change. All nine read bodies remain unchanged after the control. Full414 physical-body readback is not claimed.

Run from the proposed two-file directory with an exact-base source materialization:

    DLVA_ALPHA11_SOURCE_ROOT=/exact/source/root python -I -S -B -m unittest discover -s . -p test_preflight.py -v
    python -I -S -B -m unittest discover -s /exact/source/root/preview/systems/fixed-quarter-calendar-v1 -v

Results:1 new control PASS and25 unchanged inherited tests PASS. Cold code-patch receipt repeats the1 new control only; it is not another distinct test. Cold inverse removes exactly the two proposed additions and restores an empty disposable receiving tree. No active or native rollback occurred.

Root separately reports Alpha1.0's five native capabilities passed in one M2EX session; no native receipt was independently inspected here and no new native claim follows. The installed Summer setup,0.50, Steam, Windows, saves/cache and session are untouched. April activation, global turn origin/callback cadence, season mapping, timers/aging/economy and persistence remain separate reviews. No upload/push/merge/publication, game/build copy, external compute or later-cycle task.

Next one item, only when Integration opens the next cycle: reconcile a single versioned native turn-origin/completion evidence contract with Systems before proposing any April activation. This is a roadmap suggestion, not a started task or new startup gate. Integration alone receives this inactive source patch.

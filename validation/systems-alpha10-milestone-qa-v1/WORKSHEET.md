# Alpha 1.0 human-run milestone worksheet

Prepared in Alpha 0.9 on source `e96e82b0108e099df3657edbe6884262c062cf0a`,
tree `a49255f28b92663b9fbf606d27cf36aa2b9becbb`. **All new native steps are
NOT_RUN.** This worksheet prepares the later nominated Alpha 1.0 test; it does
not nominate that candidate, authorize installation or start a game.

Use the adjacent EVIDENCE-TEMPLATE.json as a fresh local receipt. Record short
observations and references to existing approved screenshots/readbacks/logs;
do not enable a console, hook, new logger or save editor. The optional
check_blank_template.py checks the blank source artifact only, never a filled
receipt or native acceptance.

## Before the human run

Integration supplies the exact later candidate and the operator's normal
handover. Keep the installed Alpha 0.5, current game, saves and cache untouched
during this preparation. Any later approved in-place update is a separate
Integration/operator action under docs/ALPHA06-INPLACE-TEST-AUTHORITY.md; this
worksheet requires no extra checkout, game copy, folder rename or engine change.

Fill the candidate block once: source commit/tree, mod artifact and physical
provider/readback references; actual engine path/hash/reported version and DLL
binding; launcher path/hash, arguments, working directory, resolved configuration
and effective mod root. Use that same tuple for every step and restart. Leave
unknown values unknown; an old receipt or a repository config filename is not
evidence of the effective launch context. A changed tuple starts a new receipt.
Account for permitted generated logs/preferences/cache separately from that fixed
authored tuple; their presence is not proof of a build change or cold compilation.

Record the approved receiver/output/protection scope and before-state reference,
manual save root, effective autosave policy and every permitted automatic/script
save route. Unknown or escaping write routes stop the run before dependent
actions; do not discover them by risking an existing save or silently toggling
preferences. Record the existing cache state; **clean launch means a fresh
process, not a deleted cache**. Wait for a current game to exit normally through
its owner. No force quit, cache removal or unrelated save operation is prescribed.

Use a unique ASCII save pair, for example
`A10_YYYYMMDDTHHMMSSZ_NN_S0` and `A10_YYYYMMDDTHHMMSSZ_NN_S1`, with actual UTC
and a collision suffix. Check both names against the approved save directory
and load list, including filename case/extension behavior. If either exists,
choose another pair; never overwrite. Verify the engine accepts the names. If
its length/character limit requires shorter names, record two still-unique ASCII
names and the collision check. The example is not a proved engine naming limit.

## One-build run card

The two saves have distinct jobs: S0 establishes the fresh initial save; S1
captures the completed turn. Reload **that exact S1**, not S0 or an autosave.

| Step | Do once | What qualifies; record evidence |
| --- | --- | --- |
| 1 Menu | Launch the nominated engine/config in a fresh process. | Interactive main menu and actual process/launch identity. A loading image or process existence alone is insufficient. |
| 2 Fresh England | Choose a new 1180 imperial_campaign as England (`england`); do not load a prior save. | Campaign map, England identity and free player control. Record displayed year/season verbatim, visible turn/round only if available, treasury and one visible settlement/unit witness. |
| 3 Save S0 | Save the initial state under the reserved unique S0 name. | Normal write completes; actual absolute path is inside the approved root. Record bytes/hash, time, collision check and initial-state reference. |
| 4 End turn | Press End Turn once; handle normal prompts and note choices. | One complete campaign cycle returns free England control. Record before/after states and the observed completion sequence. A busy CPU, button click, label change or isolated script/economy effect alone is insufficient. Do not click again while it processes. |
| 5 Save S1 | Save the post-turn state under the other unique name. | Completed contained write, absolute path, bytes/hash and post-turn-state reference. Preserve S0 and S1. |
| 6 Reload S1 | Exit normally, confirm termination, then restart the exact same build/engine/config and load S1. | Same-build recheck; loaded path and bytes/hash identify S1. Restored England, displayed date, treasury and recorded witness match S1. Reload itself does not advance another turn. Record S1 pin before/after loading; a matching menu name alone is insufficient. |
| 7 Close | Exit normally and confirm termination. | After-state protection check accounts for only permitted QA outputs. Preserve both test saves and evidence; no cleanup, restore or unrelated save change. |

## Clock to expect, and what remains unknown

The pinned current scene declares `start_date 1180 summer` and `timescale 0.50`
at lines 102 and 104. The checked-in selected native epoch remains Alpha 0.6;
CURRENT-BUILD.json retains the June 14 reference. Record **Summer 1180** as the
expected starting display for this unchanged scene, and record what is actually
seen. If the later nominated candidate differs, stop to reconcile its reviewed
expectation with Integration instead of rewriting this worksheet's source pins.

The separate April 14 Julian preview computes July 1, October 1, January 1 and
April 1 boundaries offline. It writes no engine clock and is not selected by
this worksheet. Do not expect an April date, use July 1 as an end-turn pass
criterion, derive four native turns/year or rescale age/recruitment/construction
from `0.50`. Q2 and Q3 can both carry an old Summer label in a proposed mapping;
that proposal proves no running-engine behavior. A repeated Summer label alone
proves neither a stuck turn nor a completed one. Use the observed complete
cycle/control return for this smoke and retain exact readings for later clock
qualification. No getter, event delivery or persistence API is assumed.

## Result and stop rules

Each stage begins NOT_RUN. Use OBSERVED_PASS, FAIL, BLOCKED_SAFETY or INCONCLUSIVE
with observer, UTC time, build reference and evidence. Only a reviewer can accept
the bounded smoke after all seven rows pass on one tuple, S1 identity/state
matches and protection/closure evidence is complete. Do not combine passes from
different builds, restarts with changed settings or previous Alpha 0.5 results.

Record the first current error, warnings, actual evidence locations and process
state. A severe/unclassified error, route/protection mismatch, unknown process
state or exhausted agreed observation budget stops dependent steps for triage.
Preserve available fresh evidence; no automatic retry, forced quit, cache purge
or guessed fix. A warning needs explicit same-run reviewer disposition; old
warnings are not automatically waived or assumed to recur.

Alpha 0.5's menu/England/save/turn/reload success remains **owner-reported prior
evidence**, as recorded in reports/alpha06/ALPHA05-BASELINE.json. Its engine/path/
save details were not independently reconstructed here. This Alpha 1.0 worksheet
inherits none of those passes. Even a later completed smoke does not qualify
battles, all factions, long campaigns, cold compilation, calendar/age/timer
semantics, all save routes or existing-user-save compatibility. Final release
authority remains with Integration and Ian.

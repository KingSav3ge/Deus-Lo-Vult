# DLVA half-point native QA protocol — v1

Authored as the **one Systems task for Alpha 0.6**. Every half-point (0.5,1.0,1.5,...) requires the same-build native launch, fresh campaign, save, completed end turn and reload. Alpha0.6 is an intermediate composition cycle; this document does not run or claim a new native pass.

Integration combines exactly one task from each of the six workstreams into one iteration, coordinates matching local/cloud/private-Git identities, and opens the next cycle. This lane stops after this handoff. No deployment, public push, audio change or donor payload is included.

## Status and identity

Source70 `7a50fc21cf8b380b25a79ffa12e784ce2d4e4ad1` is **Alpha 0.5**, with a passed user-observed milestone relayed by the coordinator. ALPHA05-USER-OBSERVATION.json preserves that status and its attribution. Its detailed engine/path/save receipts are not supplied here; unknowns remain null. This is not a new Systems native test or full QA certification.

The current physical Steam folder name may still contain a historical Beta label. **Do not rename it or change the current installed build, active game, saves or map cache.** Version labels in this handoff are metadata.

Use EVIDENCE-TEMPLATE.json as a fresh receipt for EACH later candidate/run. Fill candidate-under-test fields from that candidate, never from the reference Alpha0.5 record. A changed source/provider/engine/config identity creates a new run; no pooling of successful steps across builds. Approved generated logs/preferences/cache outputs are recorded separately from authored build identity.

## Preparation for a later released run

Only the existing sole operator acts after the explicit reviewed receiver/release and Ian's handover. A current game is not killed or interrupted to obtain a clean process. If no safe QA receiver or save route is authorized, stop that dependent step; this document authorizes no copy/install or security change.

Record locally:
- Run ID, candidate/version/source commit/tree, complete selected-provider/physical readback references, and mod artifact pin.
- Actual engine absolute path, bytes/SHA256 and reported version with evidence; do not assume an earlier M2EX hash/version.
- Actual launcher, working directory/arguments, resolved config and effective override chain, mod root and their pins. Repository dlva.cfg alone is not staged-launch evidence.
- Current approved protection-scope and before-state references for the existing install/game/saves/cache and other already-protected dependencies; permitted QA outputs and receiver paths. Do not replace private protection rows with a shortened cloud list.
- Approved manual save root, observed/configured autosave policy and contained output routes. Unknown autosave routing is not tested by risking an existing save. No silent preference toggle.
- Actual log/evidence locations and the reviewed observation budget, without guessing a log path. Record warnings/errors and process outcomes.

“Clean launch” means a fresh native process on the approved unchanged candidate. It **does not mean deleting a cache**, rebuilding the map, clearing preferences or reinstalling. Preserve the current Alpha0.5 cache. Record the approved QA receiver's cache state; this protocol alone does not qualify cold compilation.

## Ordered native observations — all NOT_RUN in this delivery

| Step | Action on the later approved QA receiver | Required observation |
| --- | --- | --- |
| 1 Launch | Start the exact reviewed engine/config context with no conflicting game process. | Actual process identity, interactive menu and contemporaneous evidence. Process existence or a loading image is insufficient. |
| 2 Fresh 1180 | Start a NEW imperial_campaign 1180 campaign through normal selection; record faction/internal ID and expected bookmark from the candidate. No existing user save or reveal cheat. | Campaign map and free player control; initial faction, year/season verbatim, treasury and one additional visible witness. Record a turn number only if already available; no invented getter. |
| 3 Save S0 | Choose a unique, engine-accepted ASCII test name absent from the approved save baseline. Save the initial state. | Normal completed write, actual absolute contained output, bytes/hash and initial-state reference. Never overwrite a prior test or user save. An empty load list does not establish routing. |
| 4 End turn | Request exactly ONE complete campaign round. Observe normal prompts and record choices; do not click again because processing is busy. | Return of free player control, before/after state and observed completed-round count. Record date labels exactly. A quarter may advance while a Summer label remains unchanged; census sequence/trait/economy changes are not an authenticated clock. |
| 5 Save S1 | Create a SECOND distinct unique save after the completed turn. | Completed contained write with absolute path, bytes/hash and post-turn state. Keep S0 and S1 separate and preserve both. |
| 6 Reload exact S1 | Exit normally, observe termination, start a fresh process with the same candidate/engine/config, and load that exact post-turn S1. | Same-build recheck; S1 path/pin before and after loading; restored faction/date/treasury/additional witness matches S1. Reload alone must not advance another round. A save-menu name alone is insufficient identity. |
| 7 Close/protect | Exit normally and observe termination. Recheck the current approved protection scope. | Existing protected install/game/saves/cache unchanged; only permitted QA outputs accounted for; no silent cleanup/restore. Preserve test saves and evidence under the agreed local policy. |

Two saves make the required initial save and post-turn persistence reproducible. Loading S0 after a turn only restores the earlier state and does not establish persistence of that completed turn. Initial S0, post-turn S1 and reloaded S1 state tuples are separate template entries.

Observe state through already supported UI/local evidence. No console, hook, logger, arbitrary API or save editor is enabled here. If a witness cannot be observed, mark it unknown and let the reviewer bound the conclusion; do not invent an observation.

## Outcomes and acceptance

Each step starts NOT_RUN. Allowed outcomes are OBSERVED_PASS, FAIL, BLOCKED_SAFETY or INCONCLUSIVE. Record observer, UTC time, same-build reference and evidence references. These are observations, not automatic release decisions.

The later half-point result is accepted only after review confirms all five required capabilities (launch/fresh campaign/save/completed turn/exact reload) on the SAME build and the preservation/closure conditions. A menu pass or existing user save cannot substitute for a fresh campaign. A save/reload pass qualifies the observed transaction, not every autosave/script-save path or existing-save compatibility.

Preserve the first contemporaneous error and all relevant warnings. An incomplete/interrupted step is not a pass. Severe or unclassified errors, escaping save paths, changed protection scope, unknown process state or a timeout stop dependent actions for coordinator triage. CPU activity alone proves neither progress nor a hang. No automatic retry, force-kill, cache deletion, restoration or speculative fix follows. Reviewed non-stopping warnings remain explicit known issues; this template neither silently waives them nor retroactively rewrites Alpha0.5's reported pass.

Half-point smoke does not establish all-faction, movement/battle, long-campaign, cold-map, four-turn/aging, economy/education, fog or historical-event correctness. Keep those cases separate. No Alpha0.6/future native result is filled in this delivery.

## Submission boundary

Only this docs/template packet is submitted. Integration selects the final iteration, reconciles the append-only ledger, verifies the new paths are absent or consciously reconciled, and owns local/cloud/private-Git synchronization. No push, publication, installation or native release follows from this lane's commit. After submission, Systems waits until Integration opens the next cycle.

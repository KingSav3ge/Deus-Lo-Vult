# Angers opening garrison production handoff v2

Use v2 for the restored 0a798c6d receiver. The previously generated v1 operator used the original scene pin in the inherited provider loop after Apply. The coordinator confirmed the Angers B witness and restored the owned scene bytes and metadata. The retained A/B evidence can be reused on this epoch. Use a fresh transaction ID for v2 and preserve any prior journal. The generated operator remains next to the native evidence.

The proposal changes one company in the original Angers opening record from Peasants to Town Militia. It preserves the carrier, location, settlement, faction, experience, armour, and weapon level. The receiver replay changes line 2848 at zero-based offset 41487.

Main was authenticated at 0a798c6dd3cd02a09628bf561660d45a5d9a610c. The one-commit Flanders portrait promotion was already admitted by that epoch. The coordinator reported a normal closed stationary A at run-A-angers1601, PID 39456. A showed one Peasants company of 200, unchanged village, population 400, Wooden Palisade, and London with seven companies. The production gate pins the exact A operator and closure digests. The coordinator confirmed matched Angers B and the original preflight. A corrected v2 production Plan and Apply remain coordinator steps.

## Source replay

The integration payload is add-only under integration/angers-town-militia-v1. Keep the default exporter, selected source and earlier replay files as they are. The publishable mechanic is replay.py. The other source in this packet qualifies or tests the coordinator's production transaction. Apply the Angers replay to the explicit Leicester-then-Shrewsbury output for the combined authoring projection. Choose authoring only when isolating Angers for review.

| Profile | Exact before | Exact after |
| --- | --- | --- |
| authoring | 536304 / 9d8abcdda65b9242aa9e8742cddcaba9b6596988fb5b92f42ae57798b0851dc5 | 536308 / 36425100c97ede98f334e7dc14f96e15ec43ba2fbb52e7fe84efaa2a982c1066 |
| authoring-composed | 536312 / 50aaf1be0f9d196a83c360ad85b3c55c46a359a3637e83e4e3ecf6054d6544a2 | 536316 / 9dd2bdb1a6635ac8d3d111940adae35bfb66c5d16460be34d79feed7bd53427a |
| runtime | 536939 / 1523cc952bf984996dd92a6285cad085c5f28c8b5c5dcced4a4f0b97e9af486e | 536943 / c30245cf54e2e5cde545fb8968a94c446242f7eb88733937ebe436548a5544f6 |

Canonical source Git blob f2b245714d03fb0310b1bed18e5b16fcb7c31ef5 produces c2e2d920a0cb010820c8c425c47ec70ab877755f. The composed result is 6536d747a8e0fa983fdfab53a2efdcc77ecf3eba.

    python -I -B replay.py EXACT_LEICESTER_THEN_SHREWSBURY_SCENE --profile authoring-composed --output-new NEW_SCRATCH_SCENE
    python -I -B replay.py NEW_SCRATCH_SCENE --profile authoring-composed --inverse --output-new ANOTHER_NEW_SCRATCH_SCENE

## Coordinator production order

Keep this source in its own scratch folder. Use the existing native packet in work/systems-angers-native-48d9ffc0-20261129 as both BaseNativeDir and NativeDir. Each native operator record requires the Angers and London cards and normal closure. Finish B only after the controlled stationary test, with the exact approved A. Fill APPROVAL.json from APPROVAL.template.json, independently check B's Town Militia company and both settlements, and hash the final approval file. Bind the three A and B receipt digests asked for in the template. For this epoch the A OPERATOR digest is 016f5eff4523d49223216ee5ae5e4078d58460f2c0b89f503774b6031bf820d6 and the A CLOSED digest is 160864c519a65befb72a7e751489b22842160106498a1453ae3a783e9cfe413f. Use the observed A INTENT digest. The approval requires an exact full Main SHA authenticated through Integration immediately before running Plan and Apply. A mismatch holds the transaction.

    py -3 -I -B $source\production.py build --base-dir $base --native-dir $native
    & "$native\Invoke-AngersProduction-v2.ps1" @common -Mode Plan
    & "$native\Invoke-AngersProduction-v2.ps1" @common -Mode Apply -OperatorAuthorization ANGERS-PRODUCTION-APPLY
    & "$native\Invoke-AngersProduction-v2.ps1" @common -Mode Rollback -OperatorAuthorization ANGERS-PRODUCTION-ROLLBACK -IntentSha $intentSha

For all three commands, common is a PowerShell hashtable with Transaction set to a fresh lowercase run ID, ConfirmMain set to the verified Main, BaseNativeDir set to the original packet, SourceDir set to this package, Approval set to the local completed approval path, and ApprovalSha set to its lowercase SHA-256. Run only from normal coordinator PowerShell on the MSI with a free shared slot. Plan validates the receiver and writes nothing. Apply takes both shared mutexes and five save read locks, checks caches are absent and native providers agree, creates and verifies an inverse in scratch, then writes one installed file in place. The journal appears under production-<ID> beside the native packet. A successful Apply leaves APPLIED.json. Rollback uses the printed exact INTENT digest. It requires the exact installed candidate and original epoch, same approved receipts, unchanged timestamps, and empty cache slots. An unknown or interrupted state preserves the journal for coordinator adjudication. No generated operator includes a game launcher.

## Sequencing around Caux

A matched Caux comparison that restores its original ground and incidental files can finish first. Use the existing Angers epoch after the exact comparison closure and a new production Plan. The existing A may only pair with Angers B on that same receiver.

If Caux is permanently promoted first, require its independently reviewed direct successor of 0a798c6d, same Angers scene, exact four-word ground-only candidate and its own compiled cache pin. Use a **new sibling folder** under the MSI work directory. Copy the exact Caux candidate ledger as CAUX-CANDIDATE.json, the authenticated source review as CAUX-SOURCE.json, the independent permanent readback as CAUX-INSTALL.json, and the matching compiled receipt as CAUX-CACHE.json. Fill and hash CAUX-REBIND.json only after checking these actual artifacts and the unchanged providers and saves. CAUX-CANDIDATE.json must match the reviewed 770c6c764c3938e935b08a61d4adf0566768e09bd82988a5d46654d615548c57 ledger. Confirm the four-word replay's exact postimage independently before signing the seal. This package binds the supplied receipts and live pins, and depends on that documented coordinator source/readback review.

    py -3 -I -B $source\production.py bind-caux --base-dir $base --native-dir $native --caux-sha $cauxSha
    py -3 -I -B $source\production.py build --base-dir $base --native-dir $native --caux-sha $cauxSha

Use the new sealed native runner with the new Main to obtain a fresh, stationary A and B. Set CauxSha in common and fill a new approval from the pair. Each new intent and closure carries the new terrain epoch. The production verifier rejects the old A, old cache, different epoch and stale readback. Source and native evidence for a permanent Caux promotion were unavailable during this handoff. The successor path was exercised with synthetic receipts.

## Verification receipt

The v1 regression reproduced on Windows scratch with the actual emitted Current-Baseline function. After the candidate write, the inherited provider list rejected the scene. v2 changes the pin only for the unique canonical scene path in installed mode and independently requires the manifest's exact original scene pin in both modes.

On Windows PowerShell 7.6.9, test_operator.py passed 4/4. It exercised the generated function on scratch files with isolated mutex names, including Plan, Apply, exact rollback, invalid receiver pins and aliases, unchanged non-scene provider enforcement, and a post-write failure with exact intent-led recovery. The v1 negative control failed on the scene hash after the synthetic write. Production v2 has not run in the live environment. The actual scratch source receiver manifest has 13 mod entries, including the unique original scene pin, and the separate 46-entry provider book excludes the scene.

To rerun only the Windows regression, ANGERS_TEST_INPUT may contain just a native/ subdirectory with the three exact source files. Set ANGERS_TEST_WORK to a private scratch directory and ANGERS_PWSH to PowerShell 7.5+. Run python -B -m unittest -v test_operator. The tests use only synthetic scene and save files.

On Linux, authenticated current Main matched 0a798c6d, exact canonical, Leicester and Shrewsbury sources were read by commit, and the original review packet was reconstructed to its three pinned hashes. Thirteen tests passed. They checked both authoring profiles and exact inverse, refusal of stale or mismatched evidence, Caux rebind and refusal, PowerShell parsing, and a generated transaction body on filesystem scratch with a simulated receiver. That transaction exercised Plan, rejected authorization and evidence, Apply, refused a foreign rollback intent, performed exact Rollback, and preserved five synthetic saves. These historical Linux tests did not exercise the inherited provider loop. The coordinator subsequently confirmed the native B evidence. The original Windows read-only runtime splice already verified the runtime pair and 46 local providers.

For a rerun, set ANGERS_TEST_INPUT to a scratch directory holding the exact scene as scene, prior branch recipes as leicester.py and shrewsbury.py, and the exact native EPOCH.json, review.py and Invoke-Angers.ps1 under native. Set ANGERS_PWSH to PowerShell 7.5+. Run python -B -m unittest -v test_production test_operator from this source directory.

Coordinator handoff status is released-partial for integration/angers-town-militia-v1. All files are isolated proposals. The coordinator owns admission, the production transaction and any ref update.

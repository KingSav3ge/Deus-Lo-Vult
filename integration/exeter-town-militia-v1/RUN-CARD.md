# Exeter 1180 starting Town Militia

Replace the sole regular Peasants company under Roger in the English Exeter village (Devon_Province #20, game tile 2289,1112) with one Town Militia company. The actor, owner, 400 population, wooden palisade, unit experience/armour/weapons, recruitment, and all other sites stay unchanged. This one-for-one swap keeps 80 nominal rank-and-file and adds the existing militia’s two officers. Purchase changes 590 to 496 and upkeep 59 to 49 before free-upkeep rules.

PINS.json gives the independent Main source and installed post-Norwich preimages. The authoring scene still carries its historic Norwich Peasants row and the already-admitted Norwich replay remains opt-in. The MSI profile preserves the installed Norwich Town Militia. Composing both opt-ins on a new authoring receiver needs a separate exact scene pin. Do not use the Main candidate as an MSI overlay.

Forward preflight is read-only unless a fresh scratch output is supplied.

    python -B replay.py --profile msi --source-root MOD
    python -B replay.py --profile msi --source-root MOD --output-new CANDIDATE
    python -B replay.py --profile msi --source-root CANDIDATE --inverse --output-new RESTORED

The canonical source profile uses the same commands with main and the exact repository root. Run python -B -m unittest -v test_replay in this directory. Set DLVA_EXETER_MAIN_SCENE for the real canonical source check when the package is outside the repository.

## Native acceptance for the integration operator

1. Confirm the receiver and compare fresh standard England starts on the same build and scale. Select Exeter at (2289,1112). A should show a single Peasants company, normally 200 displayed at the existing QA scale. B should show one Town Militia company, with the small roster card and large unit-information portrait. The B85 Norwich result makes 202 personnel the expectation at that scale. Record the actual value and both displayed costs.
2. Verify the English village and palisade, with one militia company at Norwich (2342,1146), Lincoln (2314,1156), and Gloucester (2317,1119), and one Peasants company at Leicester (2309,1146).
3. Leave the armies in place, end turn once, and recheck when England regains control. Save the post-turn state to a disposable slot, return to the main menu and reload that slot. Recheck the Exeter company and controls. Report same-process and cross-process reload separately. Check the protected saves and remove only the owned QA slot.
4. Revert the comparison fixture and verify the exact prior scene before any separately authorized installation.

Exeter native acceptance is pending. The packet contains authored source and hashes only.

## Accepted Wenlock ground and B88 baseline

This refresh uses Main 55a469ef for the source replay and the independently accepted Wenlock ground for the MSI readset. B88 showed Exeter's one 200-person Peasants card, purchase 590 and upkeep 59, in an English village with 400 population and a palisade. This is the recorded baseline observation. Exeter's Town Militia candidate still needs its own native acceptance.

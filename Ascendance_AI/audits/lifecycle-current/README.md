# Current leader and succession source audit — DLVA Source Edition 2026.10.30.3

Input anchor: `ef1d11500ef9a8bb9bda83542c15417ab00dd93c`. The audit fingerprints the exact current manifest, preflight, source files and parser dependencies. The final qualified source and archive commits are identified separately by publication receipts; a caller-selected baseline is not a remote-HEAD assertion.

The original owner delivery `e16ed496a463e29e4d52300af93864e04ae24d8a` is preserved byte-for-byte under `../history/leader-succession-e16ed49/`. Active evidence is regenerated after combined metadata and parser corrections. Historical results are not relabelled as new runs.

## Observed source

All 93 actors resolve. The provisional scenario records 65 starting leaders and no explicit heirs; the editor fixture has no starting characters. Both faction-definition layers use family trees for 91 actors and disable them for papal_states/slave. Canonical lifecycle flags occur on 57 actors versus 11 effective actors: 46 existing overlay differences remove spawned_on_event. Twenty-seven non-rebel actors remain completely empty. These are bounded source observations, not a native crash diagnosis or a proposed default-overlay change. Absence of relationship records here does not establish engine succession limits or historical ruler validity.

The auditor now compares published actor/count/fingerprint values with exact JSON types, rejecting true or 1.0 as substitutes for an integer. The read-only evidence gate reruns the audit and checks full saved JSON plus the exact typed CSV. It works from a package without Git and rejects stale fingerprints, contradictory rows and false native claims.

## Verify

From the selected source root:

```sh
python -B tools/verify_ai_lifecycle.py
python -B -m unittest discover -s tests -v
python -B Ascendance_AI/validate.py
python -B tools/verify_current_matrix.py
```

The recorded run passed 15 audit checks, 6 evidence checks, 140 unit tests, 872 AI decision cases and 16 matrix checks. `validation.json` and coordinator reports identify the actual commands and limits. To explicitly regenerate active files after reviewing changed inputs, run the owner auditor with the exact selected input anchor and `--output Ascendance_AI/audits/lifecycle-current`; do not rewrite historical evidence to satisfy an active gate.

No native, map, profile, canonical registry or default-overlay input changed. Only the two overlay files read by this auditor are fingerprinted here; full overlay validation remains a separate current-package check. Campaign start, battle, end turn and save/reload still require the identified Windows/M2EX installation. No game was run for this audit.

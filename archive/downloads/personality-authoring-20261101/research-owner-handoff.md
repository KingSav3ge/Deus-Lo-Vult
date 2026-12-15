Integration review for the EXISTING Factions & Personalities owner: please make the bounded receipt-inventory corrections below on your preserved research successor. This is a review handoff, not PR approval or a competing fix. The independently clear d0e168ae authoring-only increment is being qualified separately against Main4cac; Burgundy/terms/Arras research adoption remains held. Prior Windows valid-input passes remain true and are not reclassified as completeness tests. No new Windows rerun is claimed here.

# Same-owner handoff: Burgundy receipt-completeness false successes

Owner: existing DLVA Factions & Personalities, `01a18eec-24f6-747c-9014-8368387860da`. Repository: KingSav3ge/Deus-Lo-Vult. **No source correction, integration, publication or Windows rerun was performed by these reviewers.** Main remains `4cac49448cf89e734ff06c945ae0b9a94c608cd2`.

## Exact failing pins and fields

| Research pin | Checker location | Mutable receipt array | Original required count | Expected empty-array result | Actual reproduced result |
| --- | --- | --- | --- | --- | --- |
| `ea51362ceab224f0817c75e0dd50f7f9aec75adf` | `historical-registry/research/burgundy-identity-review-v1/verify.py:87–89` | `source-receipt.json` → `inputs` |3 | FAIL `input_fingerprints_current` | PASS19/19, that check=true |
| `dbd334d250792cdf4dba6fa96ed160dd4eafc201` | `historical-registry/research/burgundy-arras-1435-terms-v1/verify.py:111–113` | `source-receipt.json` → `files` |6 | FAIL `protected_inputs_keep_exact_fingerprints` | PASS20/20, that check=true |

Both guards are receipt-directed `all(...)`; `all([])` succeeds. Neither original checker independently fixes its expected inventory. Actual original data has no detected fingerprint mismatch. Passing original19/20 checks remains true, but is not completeness qualification.

Original immutable identity receipt: Gitblob `c7319188ecab94be4ab1ee519e7d94c1a74950ce`,1265bytes,SHA256 `aae6acd83ca123e70c21f4e06a32764ce724a20458f145f6f5f931cc2921c39b`. Identity checker6596bytes,SHA256 `2e1758fa974a72b768b7d9126d05c74893aef64f074dd5ca87dc26a74ca128d1`.

Original immutable terms receipt: Gitblob `b9d0e059863f2307ec1be1b57d640855c6b1b398`,1960bytes,SHA256 `8fae41b0d1a96c1e2d1d027658c483afb8a243cf4f2f8758d8aaf799275bb616`. Terms checker Gitblob `b8e9f1e5ffb79b92aecc6d905af9fc170b7cf5a4`,8051bytes,SHA256 `bfad7a1e29c783305f4fecfae5eba600ff5e0b606acc9a3b569326d8f6505fe3`.

## Required inventory reference — eight unique paths

The exact original pinned receipts declare3 identity inputs and6 terms inputs, sharing the canonical registry:8 unique paths. This table is a **reference from those immutable pins and their documented dependency context**, not a claim that the old code already enforces complete sets. Identity verifier explicitly reads registry/starting evidence at lines84–85; terms verifier directly reads the registry at line109, while its additional protected-input contract is declared by the original receipt. The corrected checker must define the approved fixed sets independently of the mutable receipt under test; deleting a row or the entire array must not shrink the contract. Retain the original hashes/bytes and quotes unless an explicitly reviewed successor changes an input.

| Path | Required by | Bytes | SHA-256 |
| --- | --- | --- | --- |
| `historical-registry/faction-registry.json` | EA.inputs, DBD.files | 704846 | `1f44e5b8aebd9eeeb83e05da9e533f109352c309b78a91395de7ef900ee5ee9f` |
| `historical-registry/research/dynamic-faction-pool-v1/starting_roster_evidence.json` | EA.inputs | 1406495 | `9f32e7a9c5090818816eb87d8b7941a555810898a54ef9b982231cb73271973e` |
| `historical-registry/research/dynamic-faction-pool-v1/source_inputs/DLVA_Nine_Campaign_Faction_Rosters_v1.xlsx` | EA.inputs | 230993 | `fafcae392c92b855a677dee13f9d6178537913ae6c19696c7706a905d3cfcbd2` |
| `historical-registry/research/burgundy-identity-review-v1/review.json` | DBD.files | 9873 | `0b1a304ed689c4a9cbb18a960af3333ec5dc148beefdc57ef78d0317eae99eac` |
| `historical-registry/research/burgundy-identity-review-v1/claims.json` | DBD.files | 5230 | `8f69c32cd68d952c5e405025046f532ada4c389bd458b6dada4e0d8ae1b938a7` |
| `Ascendance_AI/build.py` | DBD.files | 17006 | `439a71cca7a6dd69b4020b3bebe517e01b1b2c6b4299c55e56dddb0ea2cce8bf` |
| `Ascendance_AI/personalities.json` | DBD.files | 181866 | `c9903882aa7c08040be591f6f5c3d4d39c1a7f0613d1165364d94df23693a789` |
| `Ascendance_AI/canonical_mapping.json` | DBD.files | 2477 | `12e444ae80d81db967ff2eb7fac62caf4aa6c7af0c7cab4541ee6138c380a411` |

Full machine-readable table: `EXPECTED-RESEARCH-INPUTS.json` beside this handoff.

## Minimal verified reproduction

`reproduce_empty_receipts.py` beside this handoff imports each exact checker without running its writing CLI, checks the original, clones its loaded model, replaces only the named array with `[]` and calls the full verifier. The mutation stays in memory; no source/native file is edited. Use each exact source tree (or an exact protected-input snapshot) as its corresponding `--*-repo` argument. Python3.13.5 was used here, bytecode disabled. This is a source-logic probe, not Windows evidence.

```sh
python -B reproduce_empty_receipts.py --identity-verify <ea-tree>/historical-registry/research/burgundy-identity-review-v1/verify.py --identity-repo <ea-tree> --terms-verify <dbd-tree>/historical-registry/research/burgundy-arras-1435-terms-v1/verify.py --terms-repo <dbd-tree>
```

Actual full output is `COMBINED-EMPTY-RECEIPT-PROBES.json`; expected corrected output rejects each empty required inventory. The packet CLI writes its validation file, so this read-only reproducer deliberately calls `verify()` directly instead.

## Requested bounded correction / ownership

Please correct both checkers through the **same existing faction owner**. Independently enforce the exact required path set/count, unique paths and approved row schema/types (integer bytes excluding bool; valid SHA256); compare actual bytes/hash after the inventory check. Cover valid original/reordered receipts plus empty, deleted, duplicate, unexpected and same-count replacement cases. Preserve UTF-8 decoding, literal quote/source bytes, canonical IDs, chronology/placement uncertainty and every original failed/superseded receipt. Return a pinned successor and a full-verifier regression; do not normalize historical evidence or undertake broad hostile-repository hardening.

The stable Main dynamic-pool verifier SHA `b06c3c19472cbc9c66e683bcec08c71ae7ab3faf73d61527539546da4f0ebc1a` (d73), builder SHA `32ae22b1cd1c8468f8a8d4688157c310242f0aa7181705e3101fa8f6e65040bc` (4fe), UTF-8 and cold-builder tests must survive. These research branches diverge atcd201 and must not replace current Main's tree.

`e29fe0e0d796201679362569722ff285cd8b070c` independently enforces its own9 input paths and passes14checks/8tests, but depends on3 terms data files and2 identity JSON files. A minimal data-only bridge was experimentally feasible; it is **not** an integration recommendation or a workaround. Hold the whole EA research / dbd / Arras packet pending the same-owner completeness correction. Root may separately integrate qualified authoring-only `d0e168ae25cadc385c213a5578f062c117f628c6`.

## Authoring-only delta that clears independently

Exactd0 commit changes8files: `Ascendance_AI/build.py`, `tests/test_ai_authoring_fields.py`, and `Ascendance_AI/audits/authoring-native-v1/{README.md,field-map.json,native-enum-review.json,phase-routing.csv,source-receipts.json,validation.json}`. Its code-only patch applies cleanly to Main4cac (`git apply --check`, no apply performed), and all7 added paths are absent. All6 audit input fingerprints match exact inputs/newbuilder. Newbuilder17006bytes,SHA256 `439a71cca7a6dd69b4020b3bebe517e01b1b2c6b4299c55e56dddb0ea2cce8bf`.

Actual Linux results:10 authoring tests +11 existing reference tests PASS;109profiles/872decision cases PASS; actual current93-actor scenario, XML and report bytes identical before/after. Native/current profile inputs are unchanged. These finite/type/style guards certify no numeric ranges, historical calibration, installed engine behavior or native API compatibility. No observed authoring-only hold was found.

## Complete standalone read-only probe

```python
"""Read-only synthetic omission probes; no source files or receipts are edited."""
import argparse
import copy
import importlib.util
import json
from pathlib import Path
from unittest.mock import patch

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--identity-verify', required=True, type=Path)
parser.add_argument('--identity-repo', required=True, type=Path)
parser.add_argument('--terms-verify', required=True, type=Path)
parser.add_argument('--terms-repo', required=True, type=Path)
args = parser.parse_args()
results = []
for label, script, repo, field, check, count in [
    ('ea51362ceab224f0817c75e0dd50f7f9aec75adf', args.identity_verify, args.identity_repo,
     'inputs', 'input_fingerprints_current', 19),
    ('dbd334d250792cdf4dba6fa96ed160dd4eafc201', args.terms_verify, args.terms_repo,
     'files', 'protected_inputs_keep_exact_fingerprints', 20),
]:
    script, repo = script.resolve(), repo.resolve()
    spec = importlib.util.spec_from_file_location('probe_' + label[:8], script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    original = module.verify(root=script.parent, repo=repo)
    model = copy.deepcopy(module.load_model(script.parent))
    original_rows = len(model['source-receipt'][field])
    model['source-receipt'][field] = []
    # This is exactly the parsed-domain change made by an authored empty array.
    # Keeping it in memory avoids modifying either the tested packet or Main.
    with patch.object(module, 'load_model', return_value=model):
        omitted = module.verify(root=script.parent, repo=repo)
    results.append({'pin': label, 'receipt_field': 'source-receipt.' + field,
        'original_rows': original_rows, 'original_status': original['status'],
        'mutation': 'replace only that receipt array with [] in memory',
        'expected_after_correction': 'FAIL ' + check,
        'actual_status': omitted['status'], 'checks_passed': omitted['checks_passed'],
        'checks_total': omitted['checks_total'], 'actual_provenance_check': omitted['checks'][check]})
print(json.dumps(results, indent=2))
```

## Actual probe output

```json
[
  {
    "pin": "ea51362ceab224f0817c75e0dd50f7f9aec75adf",
    "receipt_field": "source-receipt.inputs",
    "original_rows": 3,
    "original_status": "PASS",
    "mutation": "replace only that receipt array with [] in memory",
    "expected_after_correction": "FAIL input_fingerprints_current",
    "actual_status": "PASS",
    "checks_passed": 19,
    "checks_total": 19,
    "actual_provenance_check": true
  },
  {
    "pin": "dbd334d250792cdf4dba6fa96ed160dd4eafc201",
    "receipt_field": "source-receipt.files",
    "original_rows": 6,
    "original_status": "PASS",
    "mutation": "replace only that receipt array with [] in memory",
    "expected_after_correction": "FAIL protected_inputs_keep_exact_fingerprints",
    "actual_status": "PASS",
    "checks_passed": 20,
    "checks_total": 20,
    "actual_provenance_check": true
  }
]
```

Please return a pinned same-owner successor with full-verifier negative regressions. Root will review and requalify the corrected combined source before any Main move. Comment delivery alone will not be reported as owner acknowledgment.

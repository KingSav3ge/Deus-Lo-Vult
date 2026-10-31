# DLVA feature tooling and private source review

For the scoped dependency-validator successor, see
[DEPENDENCY-VALIDATION-HANDOFF.md](DEPENDENCY-VALIDATION-HANDOFF.md).

Selected baseline: main `61422607177de62a4ea4b076778196146d21be43`, Source Edition `2026.10.30.3`.

This branch adds independently authored source-inspection, candidate-composition and reference-packaging tools plus 20 passing regression tests. It changes no native game files, installed game, executable, default loader or engine setting. Native runtime testing remains stopped.

The full donor-source package, feature plan, repaired declaration patches, isolated seasonal candidate, exact-input receipts and detailed reports are saved privately as [DLVA_Feature_Source_Review_20261030.zip](https://chatgpt.com/library?file_id=libfile_d12bb725b33c8191af73438bcf89ba5b&account_id=personal). Its Library identity is `libfile_d12bb725b33c8191af73438bcf89ba5b`; retain that identity on replacement. Read its full `integration/features/OVERNIGHT-HANDOFF.md` before continuing. Use the current file version, not a stale local copy.

Automatic approval review rejected uploading the donor-derived report/source payload to GitHub for lack of explicit payload/destination authorization. The canonical destination was subsequently verified as private with administrative connection permissions. The safer delivery keeps those reports and source bundles in the private package; this Git branch carries only the new tools/tests and this pointer. Do not upload the private source package, its extracted source bundles, source fragments or detailed donor reports to GitHub without explicit approval of that payload. Do not merge this PR or modify main during the overnight work.

Extract the private package into a new external directory, separate from the repository. The package root supplies exact `CURRENT-BUILD.json`, plan and inert bundles. Run these tools from the checkout, using external paths for `--plan`, `--bundle`, `--baseline` and a new output directory. Never copy an old complete campaign script or a donor settings tree over native defaults.

```sh
python -B -m unittest discover -s tests -p 'test_*feature*.py' -v
python -B tools/absorb_campaign_features.py --plan EXTERNAL/integration/features/FEATURE-PLAN.json --bundle EXTERNAL/reference-only/feature-sources/campaign-donors.json --baseline EXTERNAL --output NEW_EXTERNAL_CANDIDATE
python -B tools/audit_gr_feature_graph.py --bundle EXTERNAL/reference-only/feature-sources/gr-script-sources.json --entry data/campaign/sub/GrimReality/script/main.nut --baseline-commit 61422607177de62a4ea4b076778196146d21be43 --output NEW_EXTERNAL_REPORT.json
```

Continue one bounded mechanic/dependency group per pass. Private package reports and candidates may be updated in place through Library versioning; publish only independently authored tools/tests and minimal non-source metadata on this review branch. Preserve accepted religion/guild integration, all native geography/actor/ownership contracts, AI profiles and registry identities. Forge item `mod-features-overnight-20261030` tracks actual progress. Source checks do not establish native playability.

## Explicit native reference auditing

The independently authored `tools/audit_native_trait_closure.py` checks an externally supplied trigger/trait selection against trait definitions, literal AntiTraits, localization keys and school-level declarations. It reports only that bounded literal reference scope and always leaves native activation disallowed. CLI exit 0 means those selected references resolve, exit 1 means references are missing, and exit 2 means invalid or ambiguous input or an unsafe output path. It does not evaluate culture eligibility, callback order, asset support or engine behavior.

Thirty-four targeted feature tests pass, retaining all twenty earlier tests and adding fourteen synthetic reference-audit regressions. Detailed source comparisons, selections, fragments and qualification limits remain in the same private source-review package. No native or donor files changed in this commit.

The reference auditor preserves plus signs in building-level identifiers. It rejects a missing higher-level identifier instead of silently matching its shorter base name; synthetic failure and resolution cases cover this distinction. No native data changes or activation are implied.

Literal `SpouseTrait` dependencies are included in the reference audit. Synthetic missing and resolved spouse-trait cases prevent a missing marriage-related trait from being silently omitted. The selected literal reference scope still does not certify inheritance, event timing or native behavior.

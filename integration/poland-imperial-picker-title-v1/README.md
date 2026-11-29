# Correct Poland’s 1180 campaign subtitle

The Imperial faction picker now shows `Piast Principalities`, matching the existing heading `Poland - Piast Principalities`. Only `IMPERIAL_CAMPAIGN_POLAND_TITLE` changes in the two locale mirrors. Native ID, historical campaign key, description, shield, art, ordering and all other bytes stay the same.

Use `python -B replay.py --source-root EXACT_ROOT --profile installed` for the tested runtime input, or `--profile source` for the separately pinned authoring input. Add `--inverse` to validate restoration, and `--output-new NEW` to produce a new scratch copy. Runtime and authoring fingerprints differ; do not apply one profile to the other or layer it onto a changed provider without rebasing the exact keyed edit. This packet does not change packaging by default.

Matched M2EX picker runs directly showed old and new titles and the same Poland, Portugal and Hungary control content. The same two native-tested locale bytes were installed; five existing saves stayed unchanged. No campaign, battle or save/reload was tested for this picker correction.

# Current 1180 campaign and required-feature source composition

`tools/compose_current_feature_source.py` creates one source-only candidate with the current BASIC650/towns2 army allocation, I-03 London initialization and 4,127-byte lifecycle/context script, Henry II's London header, and the admitted BB/KU/FX source refinements. It does not install, launch, change saves, migrate an old game or certify native behavior.

The candidate ID is `1180-basic650-henry-required-features-source-v1`. The producer accepts no feature switches, alternate identity, guard override or arbitrary component profile.

## Inputs

Use `--inputs`, `--inputs-sha256` and a nonexistent `--output-new` directory outside every input tree:

```powershell
python -I -S -B tools/compose_current_feature_source.py `
  --inputs REVIEWED-INPUTS.json `
  --inputs-sha256 EXACT_PLAN_SHA256 `
  --output-new NEW_SOURCE_CANDIDATE
```

The input JSON has exactly these ten fields:

| Field | Required value |
| --- | --- |
| `schema` | `dlva-current-feature-source-inputs/1` |
| `candidate_id` | The fixed candidate ID above |
| `source_root` | Explicit source checkout containing both frozen campaign profiles |
| `feature_recipe` | Systems' sealed `recipe-02` directory |
| `foundation` | The original optimized Americas source image, receipt `f68466a8…` |
| `base43` | The sealed beta BASE43 payload, receipt `43e5d4bf…` |
| `asset_projection_222` | The admitted physical current 222-file projection |
| `merger` | Exact unchanged `merge_1180_beta_components.py`, SHA-256 `8a9fcd91…` |
| `beta_builder` | Exact unchanged beta builder, SHA-256 `ada85b5f…` |
| `actor_consumer_review` | `{ "path": "ABSOLUTE_REVIEW_PATH", "bytes": 3361, "sha256": "f6433e13d6b6ec476bf9efc3969b7d73e2f3a736c1bff5cea6a98551c7d92b20" }` |

All path fields are explicit absolute local source paths. The receipt identities, London profile, BASIC asset metadata, merger, beta builder and updated actor review are intrinsic finite pins. Changing the input plan's hash cannot substitute another body for one of those pinned authorities. Duplicate JSON fields, reparse paths, LFS pointers, named game-installation ancestry and source drift are rejected. Valid empty source logs retain their ordinary zero-byte fingerprints.

The exact Systems receipt is `b2a6851a780e5bcbb18ef30e51adc9fff22fc826b1a7ced6c55c08c258f76887`; its 38 manifested artifacts and original 58-input readset are checked. This is retained-source replay, not independent donor extraction or a portable reconstruction of every provider.

## Original-baseline composition

The BASIC six-target component is net against BASE43, while the ten-component Systems recipe is net against the earlier foundation. They cannot be co-selected verbatim. The producer preserves that existing merger rule and constructs new net spans against the original foundation using a linear common-prefix/suffix operation.

The three original scene contributions are captured in provenance, then consolidated into the current Henry scene `a9d5f612…`. The older 233-byte context script is removed from its contributor and replaced by the exact admitted 4,127-byte lifecycle script `6c2515b2…`. Two empty original components are removed only after their contribution records are retained. All actual non-scene/non-script targets remain in their original components. EDU and modeldb targets are explicitly rebased to the current BASIC postimages; two export-units localization targets receive their own new component.

The result is ten components and 38 targets. All 25 feature postimages remain exact, including EDCT `5eb68866…`. All six current campaign/roster/localization outputs remain exact. Every target is replayed and reversed to its original bytes or original absence. The original CFG remains 288 bytes / `d961bb9e…`; this source composition makes no new autosave preference decision.

Seven other original targets exactly match sealed BASE43: crosswalk, faction definitions, ancillaries, buildings, ground, regions and CFG. Their actual bodies are rechecked but referenced rather than duplicated. The sparse output materializes 31 changed payloads and records those seven exact BASE43 references. It is not a complete playable directory.

## Asset closure and projection

The original 126 asset targets and current 222 targets are disjoint. All 348 files, totaling 34,252,527 bytes, are read, hashed, copied and read back into one new `asset-projection` tree. The 12 older `base_game` rows are read from sealed BASE43 source, never a game installation. Original provider/source/target/fingerprint rows are retained in provenance, including the 48 older rows whose source and target differ.

The emitted external-additions metadata deliberately rebinds every row to the existing supported `assets_owner_projection` provider, using canonical target-relative source paths. It is therefore not byte-identical to the older metadata. The unchanged beta builder validates the new metadata and verifies its actual unified projection. No new provider enum or unchecked asset escape hatch is added.

`PROJECTED-FULL-MANIFEST.json` declares 19,064 files after the retained 18,694-file foundation, current net targets and asset union. It is a projection from the exact declared foundation manifest. The producer does not hash or copy the entire 6 GB foundation and does not label that projection an actual verified runtime tree.

## Output and failure behavior

The output includes the ten-component recipe, external-additions metadata, 31 payload files, 348 asset files, seven-target BASE43 references, full-manifest projection, source/provenance report and a final `CURRENT-FEATURE-SOURCE-RECEIPT.json`. The receipt is published only after source/absence checks and output readback. Partial files remain on failure; an existing output is never reused. A detected postpublication change quarantines the success receipt as `FAILED-CURRENT-FEATURE-SOURCE-RECEIPT.json`. Inspect an interrupted result before any new attempt; there is no automatic resume or rollback.

The focused tests use small owned publication fixtures for failure injection and actual finite recipe/current-target metadata for the six-target rebase. The private actual-fixture test is explicitly skipped if its separately supplied local input plan is unavailable. These tests do not themselves run the final 38-target producer or claim native qualification.

## Retained limits

Henry's age 47 changes the unchanged generic starting-age branch; mechanically identical behavior is not claimed. The bounded actor audit covers the changed trait body and exact required descriptors, not every engine consumer. Native feature parsing, `TotalSiegeWeapons`, audio playback, compiled localization/cache precedence, progression, persistence, succession, four-turn calendar, shoreline and complete combat gates remain unrun. The 0.50 calendar and held Hanse/Thorn founder paths remain explicit.

All 1,613 settlements retain source military coverage. Village commanders are exempt under the accepted Campaigns policy; York and Rouen remain two non-village persistent-role gaps. Faction aliases remain intermediate authoring compatibility, not full internal/display migration. This is a fresh-campaign 503-type candidate; old saves are not upgraded. No Ranulf/Rouen actor, map/terrain successor, names migration or minimap renderer change is included.

The installed Beta checkpoint, its saved games and cleanup reconstruction dependencies are outside this producer's source inputs. No deployment, game execution, publication or cleanup operation is provided.

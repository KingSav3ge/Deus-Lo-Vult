# Village commanders and faction IDs: source integration

This isolated source increment starts at `fd8265efb6c470f3bb40b5c726ec745ebc43dc29`. It adds the accepted Campaigns village policy and Factions alias catalogue, and binds the aliases at two existing authoring interfaces. It changes no native game data, actor, unit, map, campaign script, installed file or save. It grants no launch or deployment operation.

## Commander policy

The authority is `tools/campaigns1180_commander_scope/COMMANDER-POLICY.json`, unchanged from Campaigns' `village-commander-policy-1180-25` packet. Its companion `review_1180_commander_scope.py` audits exact scene, ledger and component inputs; it does not place actors or troops. The existing garrison progression checker and all old sealed reports are unchanged.

Only civil-branch `village` settlements are exempt from a new named or persistent commander. A castle whose native level is `village` remains a castle and still requires one. Promotions and branch conversions require a new audit. Military source coverage remains required everywhere.

The exact BASIC650/towns2 source has 1,610 exempt villages and three non-village sites. London has Alan as a named source actor, without historical or native-role certification. York and Rouen retain ordinary generals and remain two persistent-role gaps. The 61 named actors at village markers and the three off-marker named actors are preserved for separate placement review. No optional higher-quality unit or TWME conversion is implemented.

The full workspace audit reproduces Campaigns' five result/receipt files against its exact 137-input source readset. This checkout includes the companion and its focused tests, not that entire local fixture chain. Run the companion with an explicitly supplied pinned `--inputs` file and a new `--output-new` directory; do not infer portable full-fixture replay from the synthetic tests alone.

## Faction ID interfaces

The original catalogue covers 93 native slots and 526 separate pool records. Its aliases change authoring spelling only. Engine keys and pool research identities stay intact. The native alias context is `declared_1180_catalogue_v1`, which applies only to this declared catalogue, not automatically to donor campaigns or other dates.

Both adopted interfaces require this exact binding in a new, self-describing input format:

```json
{
  "namespace": "project",
  "context": "declared_1180_catalogue_v1",
  "catalogue": {
    "repository_path": "config/faction-id-aliases-v1.json",
    "bytes": 976536,
    "sha256": "4f2bf52bc3efcb5b49881dd7cfbcc079cee3c6f308f5af63547ddd421ecec964"
  }
}
```

`namespace` may be `project` or `native`. The exact catalogue and its five original source pins must match before resolution. No case folding, label lookup, guessed fallback or pool-to-native allocation is provided. A future change to a pinned naming input requires a scoped catalogue rebase; it must not be accepted by silently refreshing the pins.

### Registry/editor reference links

`tools/import_registry.py` accepts the existing native-keyed list unchanged. The new envelope has `schema: "dlva-editor-reference-links/2"`, a `faction_ids` binding as above, and a `links` list of the same sourced reference-link rows. Each row's `editor_faction_ids` uses the declared namespace. Historical `DLVA-xxxx` entity IDs, source IDs, review qualifications and non-ID fields are not normalized.

The importer resolves the submitted IDs to native keys before its existing roster/coverage checks and crosswalk serialization. Namespace, context and catalogue binding are part of the hashed input bytes. The envelope is validated before any idempotent cache return, so a stale import cannot silently reinterpret `spain` or another overlapping token.

The pinned inputs include `historical-registry/faction-registry.json`. A successful import that changes that registry can therefore invalidate the catalogue's original source binding, including for the next cache check. Rebase the catalogue against reviewed changed records before another version 2 import; do not disable source verification or refresh its hashes automatically to hide that change.

### 1180 faction classifications

`tools/review_1180_campaign_content.py` retains native-keyed `schema_version: 1` documents. Version 2 adds the same `faction_ids` binding; its `classes` keys use that namespace. The other required fields remain `campaign_id`, `source_commit` and `owner`. Bind the actual selected source commit, not a guessed later identity.

Resolution precedes the existing exact native-actor coverage and major/minor/unknown checks. `tools/review_1180_faction_acceptance.py` reuses that same function and therefore supports the same versioned input. Returned classifications, exclusions and native selection serialization retain the original native keys and bytes.

For example, native `spain` identifies Castile, while project `spain` identifies the distinct formed-Spain slot. Project `castile` resolves to native `spain`. Equivalent namespace collisions for `russia` and `timurids` remain explicit; no global search-and-replace is safe.

## Interfaces left unchanged

Campaign builders, AI/profile mappings, map owner fields, native scripts, external editor dropdowns, historical entity IDs and pool allocations are not globally converted. The commander audit consumes native scene/ledger keys. Existing native-keyed inputs stay supported; consumers outside the two versioned interfaces need their own explicit adoption and preservation tests.

Yorkshire's later Ranulf de Glanvill proposal, the 504-type York/Rouen tier successor, commander experiments, minimap rendering, compiled localization and native gameplay qualification remain separate. This source increment does not update the installed `6e58ef194624e24693e39f740a6935cfce3ea05533f2048b0d906d3bf41a4b40` checkpoint, inspect its saves, publish or authorize cleanup.

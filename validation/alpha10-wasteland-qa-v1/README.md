# Wasteland-only source localization QA

Review base `2d20676e20f20d507ce82625e42cc7b79613b60a`, tree `213e8d80dbca9ca111170e2c86c791e9b7d77b31`. This is one read-only Map control, distinct from Integration's patch executor. Read `integration/alpha09-alpha10-candidate-v1/PLAN.md`; only the already-reviewed two distinct Wasteland suffixes are prospective native changes. This control performs no transformation, write, log access, instrumentation or native execution.

Run from an authorized source receiver, substituting its exact reviewed ref:

```sh
python3 -B tools/check_wasteland_localization_qa.py --git-repo . --ref 2d20676e20f20d507ce82625e42cc7b79613b60a
DLVA_WASTELAND_QA_GIT_REPO=. python3 -B -m unittest discover -s tests -p test_wasteland_localization_qa.py -v
```

The Git reader reads existing objects only; it never fetches or hydrates. A later source ref can be checked only while its414-native-file Git/LFS subtree, metadata binding, CW, distinct-provider component and40-route provider file remain exact Alpha06. The output identifies the actual source commit/tree examined. Native geometry is unchanged at source identity level; no raster sampling or physical runtime readback is claimed.

Root table: 488708 bytes / SHA256 `73acc459a574a790c1495e9a11230dedbad598c76b9c20bcb6efc6ba1aa018bd` becomes488750 / `041722ba2f5180ff623d2aa45241bfaddc43f3073bfc8f414d0990356dfbae37`. English:488120 / `f4129d4b8a0b01ab1cac2ee5b4e3be327e794ac3241e5e99b9bac33cb6faec0e` becomes488162 / `337ee8d41b944c7f2d7d692107545eb3c22705db0ce3f74a467415f98e253080`. Both retain their exact distinct source witness prefix and append42 UTF16LE bytes without a second BOM. The generic header/prefix, LF endings and lowercase settlement lookup remain intact.

Expected case-sensitive source values in each postimage are exactly `Wasteland -> Wasteland` (region) and `wasteland -> wasteland` (settlement). Neither key substitutes for the other. Duplicate/third-case keys, changed display values, swapped providers, missing suffixes, byte drift or changed source routing refuse. Source declaration remains `Wasteland`, `wasteland`, RGB122/201/141. Source resolution is not compiled-string loading, effective language/provider precedence or native display proof.

Optional human observation only: if the Wasteland label is already accessible in the normal view during the separately approved milestone run, note whether it displays `Wasteland`; otherwise mark NOT_OBSERVED and skip. Do not travel, move units, navigate to a special test site, use a console or add a new milestone step to reach it. There is no new five-step requirement. Integration's PLAN and Systems' reviewed worksheet govern the owner's same-build launch/fresh-campaign/save/end-turn/reload capabilities; this optional label note cannot grant or block that smoke by itself.

No installed file, game, save or cache is inspected or changed. Donor table bodies stay local and are excluded from the handoff. The real loader's lookup and provider precedence remain unobserved. Current Alpha05 installed remains untouched. Select or omit these three code/documentation additions through Integration only; the inverse removes just those additions if exact. No native rollback occurs here. Wait for cycle closure before another task.

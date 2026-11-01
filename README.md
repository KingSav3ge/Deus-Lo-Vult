# Deus Lo Vult: Ascendance — Source Edition 2026.10.31.5

**This branch is the English faction-naming candidate based on the confirmed editor-testing main `e39441e`. Read [the naming review](docs/FACTION-NAMING-REVIEW.md) before synchronization. Main is the authoritative hydrated source. This is source/editor work; native playability and current Windows tool qualification remain unverified.**

Use this repository checkout directly. ZIP delivery is retired at Ian’s request. Existing completed archives and receipts are historical; a second compressed source copy is not needed.

```sh
git clone --branch main https://github.com/KingSav3ge/Deus-Lo-Vult.git
cd Deus-Lo-Vult
git status --short
git lfs pull --exclude="downloads/**,**/*.zip"
```

For an existing checkout, inspect its status and current handoff before changing branches or files. Preserve local work and synchronize against the exact reviewed main commit; do not reset/clean the legacy57bf donor checkout. This private repository requires existing authorized access and GitLFS for actual image/height assets. Generic GitHub source exports can contain pointer text.

Read [OPEN-IN-EDITOR.txt](OPEN-IN-EDITOR.txt), [included/excluded sources](integration/coordinator/UNIFIED-SOURCE-MANIFEST.json), [Windows status](docs/WINDOWS-VALIDATION-STATUS.md), and [current source verification](downloads/dlva-source-only-2026.10.31.5.qualification.json).

The Windows task reports the repaired Steam `mods\Deus-Lo-Vult-main\data` matches all391native hashes, all98TGAs decode, and the signedHGT is finite. Select that **data** folder and campaign **Ascendance_Editing** in the editor, preserving unsaved work. The old `C:\Modding\...\Medieval II Total War EX` screenshot path is now reported absent. Ian reports the repaired older .3 map opened; this is user-reported success. The new source has no observed render yet. He saved and closed; the Windows owner confirms no editor processes. Asset integrity alone does not establish GUI loading.

This source reconciles user main merges, PR16 capture-label diagnostics, and confirmed UTF-8/portable receipt-path corrections. Actual source tests and byte bindings are recorded separately; simulations are not Windows execution. The earlier Windows467-test run failed5/43 and its archive validation failed. The measured Windows ctime mismatch has a focused source correction; current Windows verification and the symlink capability gate remain pending; no legacy desktop cutover, game launch or install/config/cache change is performed by this repository update.

This isolated naming candidate changes only the two native faction-localization files. The other 389 native files, including every map raster and scenario, remain exact baseline61422607177de62a4ea4b076778196146d21be43. J04 remains OPTIONAL REVIEW, promotable=false, exact-baseline-once-only, never applied or stacked on this source. Its completed archive may remain an unhydrated historical reference; editor data and other required assets must be real bytes. The unqualified receipt guard remains held outside active tooling. Nine dates/seasons and54starting-state fields stay null; dependency_closure_verified=false and native APIs remain untested.

The source-library candidate can be assessed after current tasks finish; no donor/private content is imported here. Existing owner history, failed evidence and prior source artifacts remain preserved. Cloud-environment publication is separate and is not performed.

> Current successor scope: the c3 naming candidate passed Windows source/file checks and Ian’s “Map and English labels load correctly” review. Benni safely synchronizes the final published main and existing launcher after a fresh process guard. The prior candidate recipe below is provenance; do not assume a moving branch or a loaded Windows source is already updated. The canonical target remains Documents\DLVA\Deus-Lo-Vult\data; campaign Ascendance_Editing.

# Stable source and existing Campaign Editor

The sole Windows owner reuses the hydrated staging clone. Preserve the legacy donor checkout and its untracked originals until the guarded cutover is verified. The editor source is the selected clone's **data** subfolder and campaign **Ascendance_Editing**. The global faction definitions remain at **data/descr_sm_factions.txt**.

## Candidate verification before main promotion

Use the exact candidate commit supplied in the source qualification receipt, not an assumed moving main. Inspect status before updating the staging clone. Fetch the candidate, verify its full SHA and ancestry, and fast-forward only from a clean, preserved staging source. Do not reset/clean the legacy tree. Required binary assets must be hydrated; historical archives are excluded:

```powershell
$env:GIT_LFS_SKIP_SMUDGE = '1'
git -C $Stage fetch origin dlva/integration/source-sync-20261031-5
git -C $Stage status --short --branch
# The Windows owner verifies the expected full candidate SHA and clean stage before this fast-forward.
git -C $Stage merge --ff-only $Pin
git -C $Stage lfs pull --exclude='downloads/**,**/*.zip'
```

Here `$Stage`, `$Pin`, `$Python` and `$Editor` are explicit existing paths/full source identity supplied by the Windows owner. This guide does not execute a checkout or close an editor. No current ZIP is required. Generic GitHub source exports may contain pointer text and are not editor-ready assets.

Run the preflight against the source root (the directory containing **data**, not data itself):

```powershell
& $Python -B "$Stage\tools\preflight_editor_source.py" --root $Stage --expected-commit $Pin
```

This read-only check requires all 391 native files with exact declared hashes and sizes, required editor definitions/scenario, valid TGA headers and signed-HGT dimensions/length. It rejects pointers, links, unexpected/missing native files and mismatched/dirty Git source. It does not certify historical content, editor rendering, gameplay or freedom from all concurrent changes. Optional `--output` must name a new report outside the source tree.

Open the explicitly selected existing editor only after preflight passes:

```powershell
& "$Stage\tools\editor-diagnostics\Open-ExistingCampaignEditor.ps1" -SourceRoot $Stage -PythonExe $Python -EditorExe $Editor -ExpectedCommit $Pin -Launch
```

The launcher passes no editor command-line arguments. If that executable is already running it leaves the process alone; preserve unsaved work and change the selection manually. The last reported executable is `C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\RTW-M2TW-Campaign-Editor.exe`; verify it exists before selecting it. The launcher does not install tools, configure the editor, control its UI or launch the game.

In the editor, Browse to **$Stage\data**, select **Ascendance_Editing**, and click **Load**. Record the fully resolved path, source SHA, preflight result and whether the map actually renders. If the faction tab still reports missing definitions while the top-level file matches, retain the exact lookup/settings evidence; do not duplicate definitions into campaign folders without an established lookup contract.

Ian reports the older repaired Steam .3 map opened. That is user-reported older-source success. This candidate's Windows tests and editor render remain pending. The Windows symlink fixtures can fail with WinError1314 before exercising rejection; report that unsupported gate separately and do not change privileges/security or silently mark those tests passed. Runtime identity checks now normalize the measured Windows stat/fstat ctime semantics but retain the documented pre-open ChangeTime limitation. No native game qualification is implied.

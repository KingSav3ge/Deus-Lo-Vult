> This isolated branch adds an [offline allegiance prototype](prototypes/political_allegiance/README.md). Canonical Main remains `c8881a316448547b57436c8ca2e889a7af652ec4`; the qualified native/editor payload below is unchanged. This branch is not a new source edition or native activation.

# Deus Lo Vult: Ascendance — Source Edition 2026.10.31.6

**Qualified English faction-name source. Ian observed “Map and English labels load correctly” at naming candidate `c3c65620efc9f6dae44c2a634983bab413c43160`. This edition preserves that exact native/editor payload; it does not certify gameplay.**

The current source is one hydrated Git checkout on main. No new ZIP is produced. Existing archives are historical.

```sh
git clone --branch main https://github.com/KingSav3ge/Deus-Lo-Vult.git
cd Deus-Lo-Vult
git status --short
git lfs pull --exclude="downloads/**,**/*.zip"
```

Inspect local changes before updating an existing checkout. Preserve work; do not reset/clean the legacy donor tree. Generic GitHub source exports may contain LFS pointers. Required map/image/height files must contain actual bytes.

Read [OPEN-IN-EDITOR.txt](OPEN-IN-EDITOR.txt), [naming review and consumer limits](docs/FACTION-NAMING-REVIEW.md), [65 exceptions/title holds](validation/faction-naming/review-list.csv), [scoped Windows evidence](docs/WINDOWS-VALIDATION-STATUS.md), [included sources](integration/coordinator/UNIFIED-SOURCE-MANIFEST.json), and [final source qualification](downloads/dlva-source-only-2026.10.31.6.qualification.json).

The roster/registry display is **England - Kingdom of England**; native primary value is **Kingdom of England**, with short `ST_` value **England**. This avoids double composition in the key-prefixed editor. Technical keys remain immutable: it may display `spain - Kingdom of Castile`, `timurids - Kingdom of Georgia` or `dlva_*` IDs. Former displays remain typed legacy search aliases, not attested official historical names. There are28 reviewed conventional titles and65 documented exceptions/holds; canonical366-record research data remains unchanged.

Windows owner verification at `c3c65620efc9f6dae44c2a634983bab413c43160` passed19 naming tests,25 source checks,5 naming checks,6 editor asset checks and8+18 map reconstruction checks. Independent before/after audit and post-render preflight passed. Ian’s direct confirmation covers map and English labels in that isolated source; it is user-observed, not cloud/tool-observed rendering. The final `.6` source at `c8881a316448547b57436c8ca2e889a7af652ec4` subsequently passed25 Windows source checks,6 editor checks,5 naming checks and19 naming tests; the sole Windows owner completed clean desktop/launcher parity at01:30:09UTC. Its exact final-folder GUI was not rerun; all391 native files and the overlay match the user-confirmed c3 payload. No full Windows suite or native gameplay qualification is claimed.

The canonical Windows source `C:\Users\ian_c\Documents\DLVA\Deus-Lo-Vult` was safely cut over to `.5` at `e39441e0552e20cfdfa2eb29151af509b75e2e60` with the entire legacy57bf checkout and12untracked originals retained externally. That `.5` source passed24 source/6 editor checks,27 focused Windows tests with one unsupported WinError1314 symlink fixture, and Ian confirmed “Map and factions load.” It remains a fallback. The Windows owner subsequently repinned the canonical source/launcher to c888 after a fresh process/dirty guard, preserving `.5` in a backup branch and external replaced-file/launcher backup. This prototype branch is not synchronized to Windows; do not overwrite a loaded source.

Exactly two native localization files change relative to `.5`; other389 native files, every raster/height/ownership/scenario and all93 slots remain unchanged. J04 stays OPTIONAL REVIEW, promotable=false and exact-baseline-once-only, never applied here. The held receipt guard and terrain experiments remain inactive. Native gameplay,54 starting-state fields and9 actual dates/seasons remain unresolved; dependency_closure_verified=false.

The accepted campaign plan is now1066/1096/1185/1220/1280/1337/1378/**1428**/1444. Existing imported campaign inputs still contain1415; preserve that research until the active campaign owner supplies its exact1428 successor for review. [Pending owner deliveries](integration/coordinator/PENDING-OWNER-DELIVERIES.json) makes this mismatch explicit. This naming publication does not relabel1415 evidence or invent starts. The separately authorized allegiance prototype is excluded from this publication. No game launch, installation/config/cache change, source-library import or Forge upgrade is included.

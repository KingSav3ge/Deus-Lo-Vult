# Plain-English faction-naming candidate

Branch `dlva/factions/display-names-20261101`; sealed source `645d39b44ddb2a2be695c89458b511926670a20c`; baseline `e39441e0552e20cfdfa2eb29151af509b75e2e60`. The later evidence commit changes only downloads receipts and retains the exact tested source payload.

Source qualification: 530/530 Linux tests, 25 source checks, five naming checks, six exact-clean-Git editor asset checks. Independent control passes; eight adversarial probes reject. All 2,078 required files match Git/LFS identities, including 99 unchanged hydrated assets. Only two native localization files change; the other 389 native files and every map/height/ownership/scenario byte remain unchanged.

Read `docs/FACTION-NAMING-REVIEW.md` and `validation/faction-naming/review-list.csv`. 28 reviewed conventional English polity titles are used; 65 documented complete-name/descriptive exceptions or unresolved titles retain null formal fields. Canonical 366-record research JSON/CSV/crosswalk/workbook inputs stay byte-identical. Former labels are typed legacy display/search aliases, not attested historical official names. Native IDs, localization key sequences, source aliases and all counts are preserved.

Consumer example: roster/registry `England - Kingdom of England`; native primary `Kingdom of England`; ST short `England`. This prevents an inferred key-prefixed editor from displaying `england - England - Kingdom of England`. Technical IDs remain visible if the editor emits them: `spain - Kingdom of Castile`, `timurids - Kingdom of Georgia`, and possible `dlva_*` prefixes. This writer did not inspect the supplied image or editor implementation. No successor GUI or gameplay claim is made.

Main and the currently opened Windows source remain frozen at e39441e. The Windows owner controls a later safe saved/closed synchronization and successor checks; do not overwrite/reload the opened source. This task branch is not a new combined main edition. No new ZIP, Forge/source-library work, geography activation or native game launch is included.

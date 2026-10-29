# Current development status — V8

The repository's current tree is the V8 editor checkpoint with current supporting data and documentation. Older split source archives, the standalone AI overlay, older-version catalogues and copied legacy provenance directories are absent from `main`. The previous tree remains in Git history; reference branches remain available.

The active dataset is byte-exact to the validated V8 delivery: 377 active data files, a 2762 × 1520 canvas, 93 faction entries, 109 personality profiles, 1801 region definitions, 1779 city markers, 547 assignments and 608 physical ports. There are 480 geographic districts in the new catalogue.

The standalone package is repackaged from this clean tree. Its checksum differs from the earlier V8 archive because packaging and documentation changed; active gameplay/editor data did not change.

Forty source data checks and sixteen original source-package checks passed. The current repository/package has its own portable verifier. Windows GUI, M2EX capacity, game loading, units/buildings and long-term movement balance remain untested.

Major-content cutoff: 1780. Limited event-support scope: January 1, 1800. Continued play is intended. The four round-number dates are registry research snapshots; future playable bookmarks will be selected around significant events. The modular event simulation remains development work.

Workstream ownership, retained feature requirements, feasibility gates and the Anatolia–Byzantine prototype plan are in [DLVA_PROJECT_HANDOFF.md](DLVA_PROJECT_HANDOFF.md). Machine-readable routing and requirements are in `config/project-workstreams.json` and `config/dlva-feature-backlog.json`.

The historical registry is now 0.2.0: 351 records, 21 added stable IDs, 33 behavioural phases, 89 sources and explicit field-level review. The 377 gameplay/editor files and 109 current profiles remain exact V8 data. See `historical-registry/import-receipt.json` and the registry README.

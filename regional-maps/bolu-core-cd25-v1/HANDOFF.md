# Bolu core candidate — current-baseline review

Branch: `dlva/map/bolu-core-cd25-candidate`, based directly on
`cd25dcbf4a99e652f0adf759a3afed986041047a`. Publication pin is the Git commit
containing this packet, supplied in the owner handoff. Main/active native remain
cd25. No archive, edition, location/ownership move or terrain/river change.

Fresh recipe computation changes64Eregli347→Bithynium756cells,192native bytes
inside `[3414,796,3432,812)`. Areas2061→1997 and77→141. All other crosswalk
fields and CRLF formatting remain exact; both raster and crosswalk roll back to
current raw bytes. Candidate TGA SHA256:
`3852c7d2e70c39e2340f7afe086235b3bb647ed0dc9bd6715f65c04ed1ce1d53`.
It matches the old recipe's image result, but carries **new cd25 source bindings
and fresh tests**; the old `.5` packet is not applied or relabeled.

Actual local Linux results:28candidate checks;24area checks;24regressions
(11candidate/7area/6route);16candidate physical;18+8baseline reconstruction;
fresh cold builder→28consumer and area replay→24consumer. Cold native TGA,
crosswalk, ledger and manifest byte-match here; all8area arrays match and4reports
pass unchanged1e-5 numeric policy. Each output's strict inventory passes.
PNG cross-platform comparison is decoded pixels, not encoded byte identity.
Windows on **this exact successor** is not yet qualified. Earlier source failure
and initial captures remain preserved; see DEVELOPMENT-CHECKPOINTS and logs.

The semantic annex is independently authored at `0ecaa4914b05b7d2b574847f873e69e53595ddbb`,
`historical-registry/research/anatolian-place-identities-v1`. Exact9-file scope
was read, not merged. It supports Bolu locality attribution only; final owner
counts15/11 are distinct from initialc14014/10. Independent Windows qualification
of final0ecaa remains pending. No frontier, corridor shape, distant town marker,
coastal port identity or historical town–port pairing is certified.

Area bounds, fine/raw selectors, original reports and masks, before/after and
coarse/fine figures travel in this packet. Regional Heraclea reference agrees
with native; fineNE10's eight adjacent shoreline cells remain provisional.
Kızılırmak intersections are held physical-geography diagnostics; no river,
bridge/ford, crossing or port-link candidate is included. A dated pre-impoundment
reach reference is still needed before a coherent river experiment.

First run `verify_packet.py --packet regional-maps/bolu-core-cd25-v1` after the
exact Git/LFS hydration in [README](README.md). Then run README's four supplied
consumer/regression commands and four **NEW-directory** cold commands. They need
only existing NumPy/Pillow/SciPy/pyproj; no Matplotlib or installation. Full output
schemas/counts and the optional Pillow figure command are documented there.

Next owner: existing independent Windows QA, then sole integration writer
01a18d26. This file is a review handoff, not a direct chat dispatch or integration.
Geography/region acceptance→local locations→territory remains the order. Whole-map
readiness, native compilation/editor/navigation/gameplay remain unqualified.

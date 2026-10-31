# Leader and succession source audit

Baseline: `KingSav3ge/Deus-Lo-Vult`, integration branch `main`,
commit `72bd500173a0ba7ca828a62d027c1e27ee9acbf6`,
Source Edition `2026.10.30.2` (`source_editor_checkpoint`).
Task branch: `dlva/personalities/leader-succession-audit`.

This implements the Personalities work order in
`docs/work-orders/2026.10.30.2.md`. The prior matrix delivery
`6e8fdf2c19b95cc04fa11e03b5b51ffd356e601d` is already integrated.
Live GitHub refs and the combined handoff identify `main` as authoritative;
`dlva/main` is absent. No `AGENTS.md` was present in the selected repository
tree or the inspected local ancestor directories.

## Source observations

- All 93 actors agree across the canonical roster, both scenarios, and canonical
  and effective faction definitions. The 92 non-rebel mappings and rebel label
  resolve; all 109 profiles and the canonical/pack AI XML are preserved.
- The provisional runtime scenario has 65 named characters, each a starting
  leader, and zero explicit heirs. The canonical editor fixture has no starting
  characters. Neither scenario contains active relative/relationship declarations
  within the audited record vocabulary. This says nothing about engine-generated
  succession, other scripts, or historical ruler validity.
- Effective family-tree settings are `yes` for 91 actors and `no` for
  `papal_states` and `slave`.
- Canonical faction definitions contain lifecycle flags on 57 actors; the
  recorded runtime overlay retains flags on 11. The 46 differences remove
  `spawned_on_event`. These are existing source differences, not changes made
  by this task. Actor-level settings and source line references are in
  `audit.json` and `actors.csv`.
- The runtime scenario retains 27 completely empty non-rebel actors. The source
  observations agree with the published coordinator inventory. No crash cause
  or missing historical faction is inferred from an empty actor.

## Reproduce

From the repository root, using Python 3.10 or later:

```sh
python -B Ascendance_AI/audit_lifecycle.py --root . --baseline-sha 72bd500173a0ba7ca828a62d027c1e27ee9acbf6 --output Ascendance_AI/audits/lifecycle-current
python -B -m unittest discover -s tests -p test_ai_lifecycle.py -v
python -B Ascendance_AI/validate.py
```

The audit fingerprints its inputs and parser dependencies with byte lengths,
SHA-256 and Git blob SHA-1. The baseline argument records the caller-selected
commit; it is not a remote-HEAD attestation. This run used an isolated text-source
snapshot fetched from that immutable GitHub commit, with baseline input bytes
checked against the returned Git tree. Only the two overlay inputs read by this
audit are verified against `OVERLAY.json`; this is not a new full 41-file overlay
validation. `validation.json` records the actual commands and outcomes.

## Workstream handoff

**Systems / QA:** use the actor evidence while investigating faction status.
No new native mutation or experiment is proposed by this audit. The existing
dormant-declaration experiment remains an untested coordinator-owned hypothesis
under `docs/FACTION_STATUS_TEST_HANDOFF.md`; it was not prepared, installed, or
run here. Native campaign start, battle, movement/end-turn and save/reload remain
unrun by this task. Missing heirs or relatives do not establish the crash cause.

**Map and Registry:** no rasters, region identities, ownership, research records,
or historical phases changed. The summer-1180 fixture is not certified as a
historical bookmark. Registry phase implementation, runtime personality
switching, and broader era/fallback coverage remain future work.

No native, overlay, profile, matrix, current-build metadata, or distribution
archive was edited. This delivery adds audit tools, tests and evidence only;
combined packaging and release qualification remain with Systems / QA.

## Execution limits

The original local checkout at `57bf674a` and its unrelated uncommitted work
were preserved. Direct Git networking failed with
`Could not resolve host: github.com`; connected GitHub access supplies source
and task-branch publication. Cloud Environment's skill was read, but its managed
status/execution tools are unavailable in this session, so no managed-environment
readiness, supervision, configuration change, or publication is claimed.

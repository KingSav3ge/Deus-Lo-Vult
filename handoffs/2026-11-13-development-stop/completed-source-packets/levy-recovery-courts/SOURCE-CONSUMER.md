# 1180 levy casualty-repair experiment

The current sealed BASIC650/towns2 scene contains five newly authored regional BASIC levy types with no active recruitment or retraining entry in its bound EDB. This experiment adds repair-only entries for those existing types. It gives no fresh recruitment, additional army, starting cash, free upkeep, stat discount, historical identity or new artwork.

The exact seven-target cumulative component retains the prior six all-site targets byte-for-byte and adds one EDB target. All five existing civil core levels receive the same five entries so a core upgrade does not remove the source route. No castle route is selected. All actual affected starts currently have a supported civil core. Construction/governor conditions, recruitment slots and all original pools remain unchanged.

Selected parameters are provisional gameplay choices: initial pool 1, replenishment 0.25 per campaign turn, capacity 1, experience 0. These are not measured native repair charges or strength fractions. Four unmodified turns to one nominal pool is not a qualified annual cadence; the actual source still uses timescale 0.50. The requested four turns per year remains a separate native gate.

M2EX's maintainer documents `retrain_pool` for M2TW and warns that a matching `recruit_pool` permits new recruitment. The producer checks that none of the five exact types has an existing active pool anywhere in the bound EDB. EE Peasants is deliberately excluded because its existing recruitment routes and predicates require a separate decision. Bodyguards, unit conversion and equipment upgrades are outside this experiment.

Sources:

- [M2EX 18/04 release](https://github.com/Pannoniae/rex/releases/tag/18/04)
- [Maintainer's exact keyword confirmation](https://github.com/Pannoniae/rex/issues/27#issuecomment-5308335506)
- [Later retraining fixes](https://github.com/Pannoniae/rex/releases/tag/17/08)

These establish documented format, not support on the protected executable. No gameplay launch or engine probe was performed. The component is **experimental and native-unqualified**. It must not enter the installed game through an unreviewed copy or a relaxed old production guard. Sole Integrator must admit a distinct finite seven-target source profile before any later designated test. Preserve the installed 503-type candidate and its protected user saves.

Reproduce the source audit with the supplied exact input contract and a new output directory:

```powershell
& 'C:\Users\ian_c\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' -I -B .\build_1180_levy_recovery.py --inputs C:\Review\INPUTS.json --output-new C:\Review\new-source-result
```

Run focused tests using `test_1180_levy_recovery.py --inputs <the same INPUTS.json>`. Inputs pin the exact sealed plan, captured EDB, current scene/EDU, unchanged parent, ledger and frozen merger. The producer writes only beneath a new output directory. It verifies forward and inverse bytes, actual frozen-merger composition, original pool retention, exact unit ownership/cost/size and actual 633-site coverage before publishing its source receipt.

Native acceptance later must compare the current candidate with this single-variable EDB derivative: same difficulty, scale, ownership, cash, unit experience/upgrades and unit strength. Observe a damaged eligible unit, repair availability and cost, absence of fresh recruitment, queue/pool debit, completion and refill across turns, insufficient pool/cash, wrong owner/core, capture, AI use, and full restart/save/reload. Do not damage a protected user save for the test. No unit needs a fabricated commander for this repair policy.

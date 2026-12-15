# Commander name support and explicit remaining choices

The missing source-name dependency is implemented: **Ranulf**, **de_Glanvill** and **fitz_Ralph** now have a bounded, reversible source component covering the English name pool and both pinned localization text sources. This is a concrete three-file increment. It changes no actor, army, bodyguard, family, script, faction ID or installed file.

## Exact source and delivery

The source basis remains the selected BASIC650/towns2 plan `22ddfbad8e6620729015d872cd02f83fb000bd86ecc694b3e56e42f762e5ceeb`. The base English pool is 336,715 bytes / `3f724aacfa2cc84bd820eaa8c96833b50de8caa71fc2c58935f647b1d11adece`. Both names localization paths have the same captured 618,554-byte base / `8448a077609696c80354882476df4665de43098d6fa4fe8d82ecf4c196dbd83d`. Every file is bound to the selected plan; no live installed provider was read.

`proposal/COMPONENT.json` uses the existing `dlva-byte-component/1` source format and declares exactly three targets and four insertion spans. The component is not registered in the current finite runtime profile and is not an installation plan. `COMMANDER-NAME-SUPPORT.patch` is the equivalent 1,329-byte source patch, SHA-256 `3b7e45127b42ad1c7721f336027f4645e057fa128e3032c77f6ac33900310373`.

| Target | Result |
| --- | --- |
| `data/descr_names.txt` | Add one English given-name entry, Ranulf, and two surname entries, de Glanvill and fitz Ralph. |
| `data/text/english/names.txt` | Add the three localized keys with readable values. |
| `data/text/names.txt` | Add the identical three localized keys for the pinned root provider. |

Native full-name candidates therefore have text support as `Ranulf de_Glanvill` and `William fitz_Ralph`. William already exists as an English given name. The multiword surname/key convention follows the already present source pattern, including `of Normandy` / `of_Normandy`; fresh native parsing and display remain unqualified.

The postimage English pool is 336,753 bytes / `d3f4d761cc28ebbe0c6e5f28e73ea85260385933466c1619797a27b2e5f7205a`. Both localization postimages are 618,690 bytes / `e3fb181100e9bf1da75454a5d2e851e5c0225057d196e24c4e593c49a319ef22`. Original UTF-16 bytes and BOM, existing keys, duplicate-key order, weighted name entries, female names and all other faction blocks remain exact.

The English generated-name pool may also select the new entries in future. A matching name alone must never grant the historical `person_id` or office. This is name support, not automatic biography recognition.

## Age and host choices

`INITIALIZATION-CHOICES.json` separates simulation values from historical facts. Henry II retains evidenced age 47 and the prior isolated London proposal. For a future reviewed implementation I propose **60 for Ranulf** and **55 for William**, explicitly as revisable game-design estimates. Neither value is asserted by the research, neither produces a birth date, and neither is serialized into an actor here. The historical birth/exact-age fields remain null. The values are not claimed to establish engine age bounds or lifespan behavior.

Ranulf's Sheriff of Yorkshire title and the user's county-office representative at York remain supported as previously recorded. For William, a Normandy regional representative hosted at Rouen is now an explicit proposed gameplay abstraction; local castellanship and exact opening residence remain unresolved. It does not make him Duke or Count of Rouen. `inputs/prior-ACTOR-ROWS.json` and `inputs/prior-SOURCES.json` preserve the earlier dated evidence and qualifications without rewriting that sealed work.

These choices make the source decisions reviewable rather than leaving unspecified integers or silently recycling age 30. They do not authorize new named actors, fictional royal kinship, new families, bodyguards, automatic heir changes or a repeat of a failed ordinary-general/bodyguard permutation. `DEPENDENCY-STATUS.json` distinguishes each completed source condition from the remaining gates.

## Mechanical gate and later observation

The unresolved question is the engine's representation of a persistent commander. A military army captain, a governor/overseer, an attested historical officeholder and a succession-eligible noble are different claims. CAP01/CAP03 rejected their tested authored-general attachment arrangements but did not measure every implicit army captain. CAP02 established named-overseer persistence but failed the dynastic boundary.

`LATER-OBSERVATION-REQUEST.json` therefore specifies a later observation of the existing York/Rouen garrisons before another actor-class trial. An actual army-commander UI identity/role must be measured independently of “No overseer”, through the relevant lifecycle phases. A generic captain would not automatically be Ranulf or William. Missing or unexposed evidence remains UNKNOWN. No console retry, API mutation, new pilot seal or native command is prepared or executed here. Tests remain deferred.

The text files alone do not establish compiled/localized-name display. The two nominated `names.strings.bin` paths are absent from the selected manifest, and no matching compiler tool name was present in the nominated source tools directory. That bounded read is not proof that runtime compilation or another provider is absent. `LOCALIZATION-GATE.json` records the exact limit. No cache path is guessed, compiled output invented, or cache deleted.

## Checks and integration

**16 focused methods pass.** They verify category placement, every original weighted entry and other faction block, UTF-16/BOM/duplicate preservation, exactly three added keys per provider, matching root/English outputs, source pins, inverse spans, complete no-op behavior, and rejection of partial, changed or malformed states. They also guard against treating the proposed ages as researched birth facts or an observation request as executed evidence.

Git apply/check and reverse replay in a fresh temporary source directory reproduce all three postimages and restore every original byte. `PATCH-REPLAY.json` records that separately from the source suite. Archive replay repeats the same methods and checks delivered postimages; it is not a new set of tests or native qualification. All seven original captured inputs remain unchanged.

From this packet directory:

```powershell
& 'C:\Users\ian_c\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' -I -B test_name_support.py
& 'C:\Users\ian_c\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' -I -B verify_patch.py
```

`build_name_support.py --out NEW_DIRECTORY` reproduces the component and refuses existing output. Composition is in memory; it accepts exactly all three beforeimages or all three complete postimages as an explicit no-op, rejecting mixed states. No receiver or game directory is discovered.

Integrator must review this under a distinct source profile/component/plan rather than refresh the frozen BASIC650/towns2 receipt. The prior London header patch, village policy and faction-ID resolver remain separate; none was changed. This packet supplies no installed apply, no save migration and no test launch. Native capacity, physical role, garrison quality/budget and succession must still be qualified before any named-commander implementation is admitted.

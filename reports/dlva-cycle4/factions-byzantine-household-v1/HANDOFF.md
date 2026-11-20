# Byzantine household binding feasibility

Cycle 4 evidence-only review on Alpha 1.3 `15c717beca42acafc4f2a7b1f1126d73d89587dd`, tree `7b040f183e1e13959ffb4ef2cbceb5252ef4d768`. Factions owns these three new review paths. Integration owns the combined receiver. The accepted native scene is Summer 1180, timescale 0.50. April 14, 1180 Julian is the historical design opening. [Exact source revision](https://github.com/KingSav3ge/Deus-Lo-Vult/commit/15c717beca42acafc4f2a7b1f1126d73d89587dd)

| Role | Historical person | Exact source disposition |
|---|---|---|
| Incumbent | Manuel I Komnenos, 61 in April | One optional carrier at Byzantine line 1581, byte 18930. It currently reads Adrianos (35). The prior `Manouil Komnenos` projection reproduces the exact 536,298-byte postimage and inverse in memory. Serbia's distinct Adrianos, line 30515, makes a name-only match unsafe. |
| Historical heir | Alexios II Komnenos, 10 under the September 1169 convention and 11 under the 1168 alternative | No child, family link or explicit heir present. `Aleksios Komnenos` is a proposed token pair. The existing age-20 Byzantine Aleksios, line 1593, is a different source actor. `Alexios` is absent from the selected male pool. |
| Later regent | Maria of Antioch, Manuel’s consort and Alexios’s mother | No source family or regency binding. `Maria` exists in the female pool. The retained dictionary has 15 rows with three spellings, and `of_Antioch` is absent. Age 35 is an authoring convention. Historical regency follows Manuel’s September 24 death. |

The minimum pedigree is Manuel–Maria spouses, Manuel–Alexios father and son, and Maria–Alexios mother and son. Maria Komnene, Manuel’s older daughter, and the adult Alexios Komnenos who advised the regency are separate historical people. The three-person fixture neither equates existing actors with those people nor represents the full imperial household. [Niketas Choniates on marriage and birth](https://www.pallasweb.com/deesis/marriage-and-birth-of-alexios.html) · [BnF authority record for Manuel I](https://catalogue.bnf.fr/ark:/12148/cb12355806g) · [Gabby Storey on Maria of Antioch](https://teamqueens.org/maria-of-antioch/)

The selected Byzantine block has 73 actor headers, one leader, zero explicit heirs, zero `character_record` rows and zero `relative` rows, despite its faction declaration enabling a family tree. The selected script has zero direct matching transition tokens in the checked vocabulary. This scan is limited to that exact starting script. Both retained name dictionaries matched byte for byte. Their effective loose, packed or compiled precedence is unresolved. The recovered Norway example proves source grammar for an off-map spouse, minor child and pedigree without an explicit heir. Its minor uses `never_a_leader`, so the example supplies no evidence that a minor can occupy the succession slot, persist or hand control to a regent. The fixture leaves all three runtime targets, native family serialization and transition effects empty.

## Receiving checks

From an exact hydrated Alpha 1.3 source root, use the existing authorized retained UTF-16LE names reference and recovered original Teutonic campaign scene. Their exact SHA-256s appear in the receipt. The donor bytes stay with their original provider.

```sh
p=reports/dlva-cycle4/factions-byzantine-household-v1
python3 -B "$p/verify.py" --root . --retained-names EXACT_RETAINED_NAMES --donor EXACT_TEUTONIC_SCENE --compare "$p/FEASIBILITY.json" --self-test
```

Six Alpha 1.3 Git blobs match the selected inputs, and the checker pins two separate reference bodies. The exact source replay, carrier inverse and 13 rejection checks pass. The initial parser rejected an unrelated duplicate `rum` name-pool heading. The final checker verifies uniqueness in the requested Byzantine pool only. The add-only patch reverses with `git apply --reverse` in a clean receiver. The prior standalone AI patch keeps SHA-256 `049317ab0f58d2efcad1651ecae38029e17e1f6e31b6a591464d171041215417` and remains a separate proposal.

The next receiver must select the exact Manuel carrier and establish the effective name provider before considering a household-only candidate. Display and relationship persistence, minor eligibility, and transfer to a regency require distinct evidence. No active character, ownership, AI, event or runtime changes and no native run.

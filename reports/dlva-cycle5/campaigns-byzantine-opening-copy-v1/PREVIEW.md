# April 1180 Byzantine opening and notice preview

## Campaign selection

### Byzantine Empire

Spring 1180 · 14 April 1180 (Julian)

Manuel I Komnenos governs the empire. His son Alexios II, about ten years old, is already junior co-emperor and the designated heir.

## Notices in the compatible, fully confirmed case

### The Death of Manuel I

Emperor Manuel I Komnenos died on 24 September 1180. His designated heir, Alexios II, is still a child.

`byzantium.manuel_i_death`

### Alexios II Succeeds Manuel

Alexios II Komnenos, already junior co-emperor, succeeds his father Manuel as senior emperor. He is still a minor.

`byzantium.alexios_ii_succession`

### Maria of Antioch Governs as Regent

Maria of Antioch governs as regent for her son, Emperor Alexios II. She is assisted by the protosebastos Alexios Komnenos, a nephew of the late Manuel.

`byzantium.maria_of_antioch_regency`

## Offline timing and refusal checks

Manuel’s death is dated 24 September 1180 in the historical evidence. The 1 October boundary marks the earliest review point after two completed rounds. The succession and regency have separate confirmation requirements and no assigned day or round.

| Cycle 4 case | Completed rounds | Death | Succession | Regency | Notices rendered |
|---|---:|---|---|---|---|
| opening manuel alive | 0 | HOLD | HOLD | HOLD | None |
| premature confirmations cannot advance april quarter | 1 | HOLD | HOLD | HOLD | None |
| boundary alone does not confirm death | 2 | HOLD | HOLD | HOLD | None |
| death confirmed successor pending | 2 | ELIGIBLE_FOR_REVIEW | HOLD | HOLD | The Death of Manuel I |
| succession confirmed regency pending | 2 | ELIGIBLE_FOR_REVIEW | ELIGIBLE_FOR_REVIEW | HOLD | The Death of Manuel I, Alexios II Succeeds Manuel |
| distinct confirmations can be reviewed in one round | 2 | ELIGIBLE_FOR_REVIEW | ELIGIBLE_FOR_REVIEW | ELIGIBLE_FOR_REVIEW | The Death of Manuel I, Alexios II Succeeds Manuel, Maria of Antioch Governs as Regent |
| late compatible confirmation | 3 | ELIGIBLE_FOR_REVIEW | ELIGIBLE_FOR_REVIEW | ELIGIBLE_FOR_REVIEW | The Death of Manuel I, Alexios II Succeeds Manuel, Maria of Antioch Governs as Regent |
| alternate death or displaced ruler | 2 | SUPPRESS | SUPPRESS | SUPPRESS | None |
| incompatible minor successor | 2 | ELIGIBLE_FOR_REVIEW | SUPPRESS | SUPPRESS | The Death of Manuel I |

Offline preview. The live Summer 1180 selector, dates, actors, localization, and effects remain unchanged.

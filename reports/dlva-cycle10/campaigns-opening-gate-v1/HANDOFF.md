# Alpha 1.9 campaign opening gate

| Input | What the gate checks |
| --- | --- |
| April design | 14 April 1180 Julian opens the offline preview. Its first partial quarter is 78 days and ends at the 1 July boundary. 14 July lies inside the next interval. |
| Haddington | The 30 March 1180 judgment is already resolved at opening. It supplies context about possession and use rights. Both date lookups refuse a pre-opening date, and the case admits no notice, runtime effect, new owner, or sovereignty change. |
| June control | The historical reference stays 14 June 1180, with a Summer 1180 label and no native day or turn binding. |
| Selected campaign | The exact `imperial_campaign` source has one `start_date 1180 summer`, one `end_date 9999 winter`, and one `timescale 0.50`. Its selected source and provider pins agree. The full scene is byte-identical to Alpha 1.0. |

Run the gate on a Git repository that contains the pinned Alpha 1.9 commit and its Alpha 1.0 ancestor.

```sh
python3 -I -S -B reports/dlva-cycle10/campaigns-opening-gate-v1/verify.py --repo . --self-test
```

The script reads exact Git blobs. A source pass qualifies these pins and assertions. A deployment using different inputs needs its own readback. The fixture makes no native clock, notice delivery, installation, or save claim. A missing pin or invalid state exits nonzero. The 15 in-memory refusal controls cover changed dates, early or unreviewed Haddington notices, effects, duplicate directives, ambiguous routing, and scene drift.

The prior native observation is separate. Integration's pinned Alpha 1.1 freeze checkpoint attributes to Root one Alpha 1.0 M2EX 1.5.3.0 run with a fresh England Summer 1180 opening, one turn to Winter 1180, and reload of the pre-turn Summer save. That custody note lives outside Alpha 1.9 ancestry and is a provenance locator, independent of the gate's required inputs.

The delivery patch only adds this directory to the exact Alpha 1.9 baseline. Apply the inverse against the resulting tree to restore the baseline. Height and subsequent native qualification remain outside this gate.

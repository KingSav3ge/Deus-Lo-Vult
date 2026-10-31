Batch028 counterexamples and rejection probes

The before-known-false-success directory preserves the old guard’s actual false-success reports and exact emitted SUCCESS bytes,renamed known-false-SUCCESS.json to identify failed acceptance evidence. Their original status fields are deliberately unedited. RESULTS.json and CLASSIFICATION.json explain that these are known false positives,not qualified successes.

The after-final-guard directory uses the same probe bytes against the final guard blob. Both parent exits are1 and neither generates SUCCESS.json. The shadow probe runs the real failing test; the forged-result worker exits0 but lacks a completion transcript and its file is quarantined as untrusted. Fixture commits are local test objects,not remote branch implementations. Final fixture-tree guard hashes match the exact tested implementation.

Exact coordinator snippets were not accessible; these are equivalent owner reproductions,not an exact independent replay. See PR9request6540185153. The committed CLI regressions independently regenerate these paths plus other cases. No native or historical qualification follows.

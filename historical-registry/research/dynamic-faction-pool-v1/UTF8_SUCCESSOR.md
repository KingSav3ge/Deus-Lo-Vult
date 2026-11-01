# Full-verifier excerpt decoding correction

PR20 remains pinned at `484ee7e4a421f5c1cdcfc9b4ec180c91706c6bf2`.
The successor changes one read in `verify_pool.verify()` to explicit UTF-8.
No quote, claim, evidence, source snapshot, workbook or generated research export
is rewritten or fetched again.

The Windows QA relay reports that Python 3.12.14 with cp1252 as its default text
encoding passed the twelve semantic tests but failed the full verifier, 32/33.
Only `source_excerpt_consistency` failed. Claim FPR-C03 contains the preserved
UTF-8 text `comprò l’autonomia`; an implicit cp1252 decode changes those characters.
The earlier Linux 33/33 result did not cover that platform default.

Original failure evidence is retained by the Windows owner at
`C:\Users\ian_c\Documents\Codex\2026-10-30\task-2\registry-loader-qa-484ee7e\WINDOWS-UTF8-EXCERPT-DEFECT.json`,
reported SHA-256 `6a89a22ff971accb31bce5b916c5c4563c8c3f24b1fac75f46367f6607f8b159`.
This Linux session has not retrieved or independently hashed that Windows file.
The relay's in-memory UTF-8 counterfactual is diagnostic evidence, not a pass of
corrected source. Its separate loader/output-equivalence passes remain separate.

Run from this directory:

```sh
python -B verify_pool.py
python -B -m unittest discover -s . -p 'test_pool*.py' -v
```

The two new tests call the full `verify()` entrypoint, including immutable input,
CSV/JSON and workbook-cell checks. They simulate cp1252 only for unspecified
`Path.read_text` encodings and respect explicit encodings. The positive test
requires 33/33 and unchanged excerpt bytes. The negative test supplies a mutated
excerpt in memory and requires exactly the excerpt check to fail, 32/33; no
repository evidence is altered. This is portable Python regression coverage,
not execution on Windows or a native game test.

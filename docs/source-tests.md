# Reproducible source tests

From the repository root, use an isolated Python environment with the pinned audit dependencies:

```text
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements-audit.txt
.venv/Scripts/python.exe -B -m unittest discover -s tests -p "test_*.py"
.venv/Scripts/python.exe -B tools/verify_current.py --root .
```

On Linux use `.venv/bin/python` instead of `.venv/Scripts/python.exe`.
No shell activation script or execution-policy change is required.

Calendar projection tests use the pinned calendar files in this checkout by default.
`DLVA_QUARTERLY_SOURCE` may explicitly select another source root; existing source
hash checks still apply and reject incompatible versions. These tests do not
activate a four-turn native calendar.

Some tests require optional external evidence or host capabilities and report
explicit skips. The runtime identity symlink test skips only Windows error1314
when this account lacks permission to create the fixture symlink. It does not
change security settings or treat the skipped behavior as verified. On a host
with symlink capability, the same rejection test runs normally.

`verify_current.py` checks the declared source inventory, not a launched game.
Native editor, campaign, movement, battle and persistence results remain scoped
to their own exact build receipts and cannot be inferred from a source-suite pass.

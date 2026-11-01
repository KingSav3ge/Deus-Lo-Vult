Independent source QA of exact UTF-8 successor `cd2011ff67c46c40a830a18b8b2270590b65c8a0` (`dlva/registry/faction-pool-utf8-v1`), direct child of PR20 head `484ee7e4a421f5c1cdcfc9b4ec180c91706c6bf2`:

The verifier correction clears: 33/33 checks and 14 pool/encoding tests pass. Mutating only the FPR-04 excerpt in memory makes `source_excerpt_consistency` fail, as expected. All 41 other preexisting files, including evidence and historical exports, remain unchanged. Windows owner separately attests the same verifier/tests pass on Python 3.12.14 with default cp1252.

**One bounded builder hold remains.** `build_pool.py:306` still calls `(ROOT / src['evidence_text']).read_text()` without UTF-8, whereas `verify_pool.py:155` is fixed. Executing the builder in a disposable copy with unspecified reads set to cp1252 exits 1 at line 307, `AssertionError: FPR-C03`. This is an executed simulated-locale reproduction, not a Windows builder run. It preserves explicit encodings and blocks workbook serialization so this fixture creates no archive.

Please correct the builder through this same owner, add a cold/full-builder non-ASCII/default-locale regression before archive serialization, preserve the quote bytes and original failed evidence, and return a pinned successor. No competing fix or Main integration has been made. Existing 93-actor loader output equivalence remains separately cleared; this hold concerns the research builder.

Save the following as `reproduce_builder_cp1252.py` outside the source checkout and pass the exact research subtree as its argument. Expected fixed behavior: the FPR-C03 excerpt assertion succeeds and this safety fixture reaches its intentional `Unexpected workbook serialization` stop. Current actual behavior: earlier `AssertionError: FPR-C03`.

```python
"""Read an isolated source snapshot; reproduce the builder fault in a disposable copy."""
from pathlib import Path
from unittest.mock import patch
import importlib.util
import shutil
import sys
import tempfile

source = Path(sys.argv[1]).resolve()
original_read_text = Path.read_text


def cp1252_default(path, encoding=None, errors=None):
    return original_read_text(path, encoding=encoding or 'cp1252', errors=errors)


with tempfile.TemporaryDirectory(prefix='builder-cp1252-', dir=None) as tmp:
    root = Path(tmp) / 'research-copy'
    shutil.copytree(source, root)
    spec = importlib.util.spec_from_file_location('copied_builder', root / 'build_pool.py')
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    # Reaching workbook serialization is unexpected and must never create an archive.
    with patch.object(Path, 'read_text', cp1252_default), patch.object(
            builder.Workbook, 'save', side_effect=RuntimeError('Unexpected workbook serialization')):
        builder.build()
```

Example: `python -B reproduce_builder_cp1252.py /path/to/exact-cd201/historical-registry/research/dynamic-faction-pool-v1` (existing openpyxl dependency required). Canonical Main remains `c8881a316448547b57436c8ca2e889a7af652ec4`; no native files, source-library content, archives or runtime were changed by QA.

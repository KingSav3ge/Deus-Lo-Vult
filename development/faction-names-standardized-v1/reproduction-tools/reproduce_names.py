"""Reproduce the frozen naming delivery using explicit, read-only input/profile paths.

This adapter does not fetch Git, capture a live checkout, activate names, or write
the supplied input/profile trees. The copied four original drivers stay exact.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import shutil
import sys
import unittest

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, required=True, help="Captured32-file input tree plus SOURCE-RECEIPT.json")
    parser.add_argument("--profile", type=Path, required=True, help="Exact delivered26-file profile, not its parent")
    parser.add_argument("--output", type=Path, required=True, help="New private scratch directory; must not exist")
    args = parser.parse_args()
    inputs, profile, output = args.inputs.resolve(), args.profile.resolve(), args.output.resolve()
    assert inputs.is_dir() and profile.is_dir()
    assert not output.exists(), "Refuse to overwrite an existing output"
    assert not any(output == p or output.is_relative_to(p) or p.is_relative_to(output) for p in (inputs, profile, HERE))
    packet = load(HERE / "REPRODUCTION-TOOLS-MANIFEST.json")
    source_hashes = {f["path"]: sha(HERE / f["path"]) for f in packet["copied_files"]}
    assert all(source_hashes[f["path"]] == f["sha256"] for f in packet["copied_files"])
    assert sha(inputs / "SOURCE-RECEIPT.json") == packet["required_captured_receipt_sha256"]
    manifest = load(HERE / "DELIVERY-MANIFEST.json")
    assert len(manifest["files"]) == 26
    stage = Path("development/faction-names-standardized-v1")
    original = {}
    for f in manifest["files"]:
        rel = Path(f["path"]).relative_to(stage)
        assert (profile / rel).stat().st_size == f["bytes"] and sha(profile / rel) == f["sha256"]
        original[rel.as_posix()] = f["sha256"]
    receipt = load(inputs / "SOURCE-RECEIPT.json")
    assert len(receipt["files"]) == 32
    captured_hashes = {f["input"]: sha(inputs / f["input"]) for f in receipt["files"]}
    assert all(captured_hashes[f["input"]] == f["sha256"] for f in receipt["files"])
    output.mkdir(parents=True)
    builder = module("copied_names_builder", HERE / "build_standard_names.py")
    builder.INPUT = inputs
    generated = builder.build(output / "rebuilt")
    generated_files = sorted(p.relative_to(generated).as_posix() for p in generated.rglob("*") if p.is_file())
    assert len(generated_files) == 23
    assert all(sha(generated / rel) == original[rel] for rel in generated_files)
    # These three delivered files are not produced by the original builder.
    manual = [".gitattributes", "README.md", "VALIDATION.json"]
    assert set(original) - set(generated_files) == set(manual)
    for rel in manual:
        shutil.copyfile(profile / rel, generated / rel)
    verifier = module("copied_names_verifier", HERE / "verify_standard_names.py")
    report = verifier.verify(generated, inputs)
    assert report["status"] == "PASS" and len(report["checks"]) == 11 and all(report["checks"].values()), report
    tests = module("copied_names_tests", HERE / "test_standard_names.py")
    temp_root = output / "faction-names"
    temp_root.mkdir()
    tests.HERE = output
    tests.names.DEFAULT = generated
    original_verify = tests.names.verify
    tests.names.verify = lambda root=generated: original_verify(root, inputs)
    teardown = tests.NamesTests.tearDown

    def safe_teardown(self):
        target = Path(self.temp.name).resolve()
        assert target.is_relative_to(temp_root.resolve()) and target != temp_root.resolve()
        teardown(self)

    tests.NamesTests.tearDown = safe_teardown
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(tests.NamesTests))
    (output / "REGRESSIONS.log").write_text(stream.getvalue(), encoding="utf-8")
    assert result.testsRun == 11 and result.wasSuccessful() and not result.skipped, stream.getvalue()
    assert original == {rel: sha(profile / rel) for rel in original}
    assert source_hashes == {f["path"]: sha(HERE / f["path"]) for f in packet["copied_files"]}
    assert captured_hashes == {f["input"]: sha(inputs / f["input"]) for f in receipt["files"]}
    actors = load(generated / "EDITOR-NAMES.json")
    holds = [a["canonical_id"] for a in actors if a["proposal_review_status"] == "REQUIRES_IDENTITY_OR_DATE_RESEARCH"]
    assert len(holds) == 34
    final = {
        "utc": datetime.now(timezone.utc).isoformat(), "status": "PASS_REPRODUCTION_ONLY",
        "input_root": str(inputs), "source_profile": str(profile), "rebuilt_profile": str(generated),
        "adapter_sha256": sha(Path(__file__)), "copied_driver_files_exact": source_hashes,
        "captured_files_exact_before_after": 32, "builder_generated_files_exact": 23,
        "delivered_non_generated_files_copied_exact": manual, "complete_postimages_exact": len(original),
        "corpus_validation": report, "regression_tests_run": result.testsRun, "failures": len(result.failures),
        "errors": len(result.errors), "skipped": len(result.skipped), "identity_date_hold_actor_ids": holds,
        "native_activation": False, "UI_or_runtime_test": "UNRUN", "canonical_or_candidate_writes": [],
        "portability": "Path-parameterized adapter, but the32 captured files, captured receipt and26 delivered postimages are still external readsets. No Git/live capture operation or implicit transfer is performed.",
    }
    dest = output / "REPRODUCTION-RESULT.json"
    dest.write_text(json.dumps(final, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"result": str(dest), "sha256": sha(dest), "status": final["status"],
                      "postimages": len(original), "corpus_checks": len(report["checks"]), "regressions": result.testsRun,
                      "identity_date_holds": len(holds)}, indent=2))


if __name__ == "__main__":
    main()

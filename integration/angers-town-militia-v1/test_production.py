import copy
import os
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

import production as prod
import replay


def put(path, body):
    if not isinstance(body, bytes):
        body = prod.encode(body)
    path.write_bytes(body)
    return prod.digest(body)


class GateTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.inputs = Path(os.environ["ANGERS_TEST_INPUT"])
        self.native, self.epoch, self.epoch_sha, self.reviewer = prod.materials(
            self.inputs / "native", self.inputs / "native")
        self.main = self.epoch["main"]
        self.baseline = {"scene": {"sha256": prod.BASE_SCENE}, "saves": {str(i): {} for i in range(5)}}
        self.approval_path = self.root / "APPROVAL.json"
        self.approval = dict(schema="dlva-angers-production-approval/1",
                             decision="ACCEPT_MATCHED_ANGERS_B", both_panels_reviewed=True,
                             london_control_unchanged=True)
        self.pair()

    def pair(self, caux=False):
        self.approval.update(main=self.main, epoch_sha256=self.epoch_sha)
        a_sha = self.arm("A", 44, 1, None, caux)
        self.arm("B", 45, 2, a_sha, caux)

    def arm(self, arm, pid, day, approved_a, caux, scale="Large"):
        folder = self.root / ("run-A-angers1601" if arm == "A" else "run-B-synthetic")
        folder.mkdir(exist_ok=True)
        digest = prod.BASE_SCENE if arm == "A" else prod.B_SCENE
        epoch_fields = {"receiver_epoch": self.epoch_sha} if caux else {}
        a_start = f"2026-11-0{day}T00:00:00+00:00"
        a_end = f"2026-11-0{day}T00:01:00+00:00"
        before = copy.deepcopy(self.baseline)
        if arm == "B" and hasattr(self, "foreign_before"):
            before["saves"]["0"] = {"different": True}
        intent = put(folder / "INTENT.json", dict(
            main=self.main, arm=arm, candidate=digest, approved_a=approved_a,
            profile="fixed", owned_cache_before_absent=True, before=before, **epoch_fields))
        closure = put(folder / "CLOSED.json", dict(
            main=self.main, arm=arm, status="RESTORED", restored_exact=True,
            owned_window_seen=True, issues=[], candidate=digest, approved_a=approved_a, **epoch_fields))
        process = put(folder / "PROCESS.json", dict(arm=arm, pid=pid, start_utc=a_start))
        log = put(folder / "system.log.txt", b"synthetic operator log")
        cache = self.cache if caux else [388194735, prod.BASE_CACHE]
        outputs = put(folder / "OWNED-OUTPUTS.json", dict(
            pid=pid, start=a_start, exit=a_end, small={"system.log.txt": {"sha256": log}},
            cache={"bytes": cache[0], "sha256": cache[1]}))
        images = {name: put(folder / name, b"\x89PNG\r\n\x1a\n" + name.encode())
                  for name in ("angers-roster.png", "angers-info.png", "london-roster.png")}
        witness = put(folder / "OPERATOR.json", dict(
            main=self.main, arm=arm, pid=pid, closure_sha256=closure,
            process_sha256=process, outputs_sha256=outputs,
            campaign=["imperial_campaign", "england", "Spring 1180"], fresh=True,
            orders=0, turns=0, saves=0, unit_scale=scale, images=images,
            london_units={"NE Bodyguard": 1, "Spear Militia": 2, "Archer Militia": 2,
                          "Peasants": 1, "Town Militia": 1},
            angers=dict(xy=[2347, 1057], region=453, owner="england", tier="village",
                        population=400, wooden_palisade=True,
                        companies=["Peasants" if arm == "A" else "Town Militia"])))
        prefix = arm.lower()
        self.approval.update({f"{prefix}_dir": folder.name, f"{prefix}_operator_sha256": witness,
                              f"{prefix}_closure_sha256": closure, f"{prefix}_intent_sha256": intent})
        return witness

    def verify(self, main=None, digest=None, allow_synthetic_a=True):
        sha = put(self.approval_path, self.approval)
        args = (self.root, self.epoch, self.epoch_sha, self.reviewer,
                self.approval_path, digest or sha, main or self.main)
        if self.main == prod.BASE_MAIN and allow_synthetic_a:
            with patch.multiple(prod, BASE_A=self.approval["a_operator_sha256"],
                                BASE_A_CLOSED=self.approval["a_closure_sha256"]):
                return prod.validate_pair(*args)
        return prod.validate_pair(*args)

    def caux(self, installed=True, path=prod.GROUND):
        ledger = {"input_pins": {prod.GROUND: {"bytes": 1234, "sha256": "a" * 64}}}
        ledger_sha = put(self.root / "CAUX-CANDIDATE.json", ledger)
        patched = patch.object(prod, "CAUX_LEDGER", ledger_sha)
        patched.start()
        self.addCleanup(patched.stop)
        self.cache = [388194735, "f" * 64]
        self.main = "ba" * 20
        data = {kind: put(self.root / f"CAUX-{name}.json", {"synthetic": True})
                for kind, name in (("source_review_sha256", "SOURCE"),
                                   ("install_receipt_sha256", "INSTALL"),
                                   ("compiled_receipt_sha256", "CACHE"))}
        seal = dict(schema="dlva-caux-angers-rebind/1", main=self.main, parent=prod.BASE_MAIN,
                    decision="INDEPENDENT_PRODUCTION_READBACK_ACCEPTED" if installed else "A_B_COMPARISON_ONLY",
                    words=4, only_installed_change=path, other_receiver_pins_unchanged=True,
                    cache_before=[388194735, prod.BASE_CACHE], cache_after=self.cache,
                    ground_before=[1234, "a" * 64], ground_after=[1234, "b" * 64],
                    scene_sha256=prod.BASE_SCENE, **data)
        source = self.root / "CAUX-REBIND.json"
        sha = put(source, seal)
        validated = prod.validate_caux(self.root, source, sha)
        runner, raw, self.reviewer = prod.rebound(prod.base_files(self.inputs / "native"), validated, sha)
        put(self.root / "Invoke-Angers.ps1", runner.encode())
        put(self.root / "EPOCH.json", raw)
        put(self.root / "review.py", self.reviewer.encode())
        self.epoch, self.epoch_sha = prod.decode(raw), prod.digest(raw)
        prod.materials(self.inputs / "native", self.root, sha)
        return sha

    def test_matched_pair(self):
        self.assertEqual(self.verify(), self.baseline)

    def test_rejects_unpinned_a_and_unsigned_b(self):
        with self.assertRaisesRegex(ValueError, "exact accepted Angers A"):
            self.verify(allow_synthetic_a=False)
        with self.assertRaisesRegex(ValueError, "digest differs"):
            self.verify(digest="0" * 64)
        self.approval["both_panels_reviewed"] = False
        with self.assertRaisesRegex(ValueError, "visual approval"):
            self.verify()

    def test_rejects_stale_main_or_epoch(self):
        with self.assertRaisesRegex(ValueError, "different epoch"):
            self.verify(main="c" * 40)
        self.approval["epoch_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "different epoch"):
            self.verify()

    def test_rejects_tampered_b_intent(self):
        (self.root / "run-B-synthetic" / "INTENT.json").write_text("{}")
        with self.assertRaisesRegex(ValueError, "digest differs"):
            self.verify()

    def test_rejects_mismatched_receiver(self):
        self.foreign_before = True
        self.arm("B", 45, 2, self.approval["a_operator_sha256"], False)
        with self.assertRaisesRegex(ValueError, "different receiver snapshots"):
            self.verify()

    def test_rejects_wrong_a_and_nonsequential_pair(self):
        self.arm("B", 45, 2, "a" * 64, False)
        with self.assertRaisesRegex(ValueError, "does not bind"):
            self.verify()
        self.arm("B", 45, 1, self.approval["a_operator_sha256"], False)
        with self.assertRaisesRegex(ValueError, "order or scale"):
            self.verify()

    def test_caux_comparison_or_foreign_path_refused(self):
        with self.assertRaisesRegex(ValueError, "comparison alone"):
            self.caux(installed=False)
        with self.assertRaisesRegex(ValueError, "preserve the Angers receiver"):
            self.caux(path=prod.SCENE)

    def test_caux_replay_requires_fresh_bound_receipts(self):
        self.caux()
        with self.assertRaisesRegex(ValueError, "different epoch"):
            self.verify()
        self.pair(caux=True)
        self.assertEqual(self.verify(), self.baseline)
        self.arm("B", 45, 2, self.approval["a_operator_sha256"], True)
        path = self.root / "run-B-synthetic" / "INTENT.json"
        unbound = prod.decode(path.read_bytes())
        unbound["receiver_epoch"] = prod.BASE_EPOCH
        self.approval["b_intent_sha256"] = put(path, unbound)
        with self.assertRaisesRegex(ValueError, "new Caux receiver"):
            self.verify()

    def test_caux_tampered_production_proof_refused(self):
        sha = self.caux()
        (self.root / "CAUX-INSTALL.json").write_text("{}")
        with self.assertRaisesRegex(ValueError, "digest differs"):
            prod.materials(self.inputs / "native", self.root, sha)

    def test_one_exact_line_and_composed_inverse(self):
        raw = (self.inputs / "scene").read_bytes()
        leicester = runpy.run_path(str(self.inputs / "leicester.py"))
        shrewsbury = runpy.run_path(str(self.inputs / "shrewsbury.py"))
        prior = shrewsbury["replay"](leicester["replay"](raw), "authoring-after-leicester")
        for profile, data in (("authoring", raw), ("authoring-composed", prior)):
            out = replay.replay(data, profile)
            diff = [i for i, (a, b) in enumerate(zip(data.splitlines(), out.splitlines()), 1) if a != b]
            self.assertEqual(diff, [2844])
            self.assertEqual(len(data.splitlines()), len(out.splitlines()))
            self.assertEqual(replay.replay(out, profile, inverse=True), data)
            with self.assertRaisesRegex(ValueError, "preimage"):
                replay.replay(data + b"\n", profile)
        for span in (b"John, general", b"Roger, general"):
            self.assertEqual(prior.count(span), replay.replay(prior, "authoring-composed").count(span))

    def test_production_source_has_no_launch_hooks(self):
        source = Path(prod.__file__).parent
        generated = prod.make_operator(self.native, "a" * 64, "b" * 64,
                                       (source / "operator.ps1.in").read_text(), self.epoch_sha).decode()
        for hook in ("Start-DevonCapture", "Wait-Window", "ProcessStartInfo", "Start-Process"):
            self.assertNotIn(hook, generated)
        self.assertEqual(generated.count("Put-Exact $scene"), 2)
        self.assertLess(generated.index("Stage-Body $candidate $roundTrip -Inverse"),
                        generated.index("Put-Exact $scene"))
        self.assertLess(generated.index("if ($Mode -eq 'Plan') {"), generated.index("New-Item "))

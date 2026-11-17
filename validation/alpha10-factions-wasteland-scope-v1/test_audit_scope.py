"""Synthetic refusal probes; actual-byte readset/selector replay is separate."""
import copy
import importlib.util
import json
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("scope_under_test", HERE / "audit_scope.py")
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)
C = json.loads((HERE / "contract.json").read_bytes())


def routes():
    old = {"targets": [{"runtime_target_path": "retained/" + str(i), "after": {"unchanged": i}} for i in range(38)]}
    new = copy.deepcopy(old)
    for row in C["allowed_runtime_delta"]:
        new["targets"].append({"runtime_target_path": row["runtime_target"], "after": row["after"],
                               "before_minimum": row["before"], "canonical_authoring_path": "authoring/current-source36/" + row["runtime_target"]})
    comp = {"targets": copy.deepcopy(C["allowed_runtime_delta"]),
            "append": {"bytes": 42, "sha256": api.pin(api.ATOM)["sha256"], "hex": api.ATOM.hex()}}
    return old, new, comp


class ScopeTests(unittest.TestCase):
    def scope(self, a, b, c):
        return api.provider_scope(a, b, c, C["allowed_runtime_delta"])

    def test_two_distinct_prefixes_forward_and_inverse(self):
        prefixes = ["\ufeff{North}one\r\n".encode("utf-16-le"), "\ufeff{South}two\n".encode("utf-16-le")]
        self.assertEqual(len(api.ATOM), 42)
        self.assertEqual(api.ATOM.decode("utf-16-le"), "{Wasteland}Wasteland\n")
        for before in prefixes:
            after = before + api.ATOM
            api.append_pair(before, after, {"runtime_target": "synthetic", "before": api.pin(before), "after": api.pin(after)})
        self.assertNotEqual(prefixes[0], prefixes[1])

    def test_cross_copied_prefix_refused_even_if_postimage_pin_changed(self):
        before, wrong = b"own\x00", b"other\x00" + api.ATOM
        with self.assertRaisesRegex(ValueError, "EXACT_OWN_PREFIX"):
            api.append_pair(before, wrong, {"runtime_target": "synthetic", "before": api.pin(before), "after": api.pin(wrong)})

    def test_repeat_append_and_extra_bom_refused(self):
        before = b"\xff\xfeA\x00"
        for after in (before + api.ATOM * 2, before + b"\xff\xfe" + api.ATOM):
            with self.subTest(after=api.pin(after)), self.assertRaisesRegex(ValueError, "EXACT_OWN_PREFIX"):
                api.append_pair(before, after, {"runtime_target": "synthetic", "before": api.pin(before), "after": api.pin(after)})

    def test_exact_route_extension(self):
        self.assertEqual(len(self.scope(*routes())), 40)

    def test_retained_faction_or_scene_route_change_refused(self):
        a, b, c = routes()
        b["targets"][0]["after"] = {"changed": "scene or faction"}
        with self.assertRaisesRegex(ValueError, "RETAINED_PROVIDER_CHANGED"):
            self.scope(a, b, c)

    def test_widened_target_refused(self):
        a, b, c = routes()
        b["targets"][-1]["runtime_target_path"] = "data/descr_names.txt"
        with self.assertRaisesRegex(ValueError, "WIDENED_SCOPE"):
            self.scope(a, b, c)

    def test_duplicate_provider_refused(self):
        a, b, c = routes()
        b["targets"][1] = copy.deepcopy(b["targets"][0])
        with self.assertRaisesRegex(ValueError, "DUPLICATE_PROVIDER"):
            self.scope(a, b, c)

    def test_component_extra_target_and_wrong_atom_refused(self):
        for mutate, error in ((lambda c: c["targets"].append(copy.deepcopy(c["targets"][0])), "COMPONENT_TARGETS"),
                              (lambda c: c["append"].update(hex="fffe" + api.ATOM.hex()), "APPEND_ATOM")):
            a, b, c = routes()
            mutate(c)
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                self.scope(a, b, c)

    def test_reserved_public_engine_bijection_and_epoch(self):
        rows = [{"public": "f" + str(i), "engine": "f" + str(i)} for i in range(92)] + [{"public": "independents", "engine": "slave"}]
        owner = {"ordered_public_to_engine": rows, "source_epoch": "typed", "public_faction_epoch": "public"}
        selector = {"expected_native_declarations": [r["engine"] for r in rows], "source_epoch": "typed", "public_faction_epoch": "public"}
        api.reserved(owner, selector, C["reserved"])
        wrong = copy.deepcopy(owner)
        wrong["ordered_public_to_engine"][-1]["engine"] = "independents"
        with self.assertRaisesRegex(ValueError, "RESERVED_MAPPING"):
            api.reserved(wrong, selector, C["reserved"])
        wrong = copy.deepcopy(owner)
        wrong["source_epoch"] = "mixed"
        with self.assertRaisesRegex(ValueError, "IDENTITY_EPOCH"):
            api.reserved(wrong, selector, C["reserved"])

    def test_caption_unique_exact_source_values(self):
        text = "{SLAVE}Independent Sovereignties\r\n{ST_SLAVE}\tIndependent Sovereignties\r\n"
        api.captions(text.encode("utf-16"), C["reserved"]["caption"])
        for wrong in (text.replace("Sovereignties", "sovereignties", 1), text + "{SLAVE}Independent Sovereignties\n"):
            with self.subTest(text=wrong), self.assertRaisesRegex(ValueError, "PUBLIC_CAPTION"):
                api.captions(wrong.encode("utf-16"), C["reserved"]["caption"])

    def test_contract_keeps_held_native_and_family_scope(self):
        self.assertEqual(C["runtime_scope"]["scene_or_date_or_actor_or_sound_or_geometry_changes"], 0)
        self.assertEqual(C["england"]["explicit_heirs"], 0)
        self.assertEqual(C["england"]["offmap_family_records"], 0)
        self.assertEqual(C["review_base"]["commit"], "2d20676e20f20d507ce82625e42cc7b79613b60a")


if __name__ == "__main__":
    unittest.main()

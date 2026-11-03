"""Inert Pecs source semantics on tiny explicit fixtures; no native/runtime reads.

Only this imported fixture instance changes dimensions/expected marker counts.
Production code has no flag/environment/argument to override these anchors or
the portable/native activation hold. Existing geography producers are never weakened.
"""
from contextlib import ExitStack, redirect_stderr, redirect_stdout
import copy
import io
import itertools
import json
from pathlib import Path
import struct
import tempfile
from types import ModuleType
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]


def module(name):
    path = ROOT / "tools" / name
    result = ModuleType("_test_site_" + path.stem)
    result.__file__ = str(path)
    exec(compile(path.read_bytes(), str(path), "exec"), result.__dict__)
    return result


site, builder = module("current_1180_sites.py"), module("build_current_1180.py")
MODEL = "data/unit_models/battle_models.modeldb"


def tga(w, h, pixel):
    return bytes([0, 0, 2]) + bytes(9) + struct.pack("<HHBB", w, h, 24, 0) + bytes(pixel) * (w*h)


class SiteRepairTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="dlva-held-site-fixture-")
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name) / "repo"
        self.repo.mkdir()
        self.plan_path = self.repo / "profiles/1180-observed/BUILD-INPUTS.json"
        self.plan_path.parent.mkdir(parents=True)
        changes = {"W": 12, "H": 8, "HW": 25, "HH": 17, "RW": 24, "RH": 16,
                   "OLD": (5, 3), "NEW": (6, 3), "TRICCIANA": (3, 3), "MARKER_COUNTS": (2, 1)}
        self.scope = ExitStack()
        self.addCleanup(self.scope.close)
        for name, value in changes.items():
            self.scope.enter_context(mock.patch.object(site, name, value))
        self.map_edits = [{"offset": 18+3*(3*12+5), "before": "000000", "after": "6b284d"},
                          {"offset": 18+3*(3*12+6), "before": "6b284d", "after": "000000"}]
        self.scope.enter_context(mock.patch.object(site, "MAP_EDITS", self.map_edits))
        row = {"index": 239, "region": "Pecs_Province", "settlement": "Pecs", "rgb": [77, 40, 107],
               "active": True, "candidate_tiles": 169, "city_game_xy": [5, 3], "ports_game_xy": [[10, 6]], "owner": ""}
        self.rows = [row, {"index": 833, "region": "Tricciana_Province", "active": True,
                           "city_game_xy": [3, 3], "ports_game_xy": [], "owner": "hungary"},
                     {"index": 9, "active": False, "candidate_tiles": 19},
                     {"index": 1254, "active": False, "candidate_tiles": 156}]
        cw = json.dumps(self.rows, indent=2).encode()
        position = cw.index(b'"city_game_xy": [\n      5,') + len(b'"city_game_xy": [\n      ')
        self.cw_edits = [{"offset": position, "before": "35", "after": "36"}]
        region_map = bytearray(tga(12, 8, bytes.fromhex("6b284d")))
        for x, y in ((5, 3), (3, 3)):
            offset = 18+3*(y*12+x)
            region_map[offset:offset+3] = bytes(3)
        offset = 18+3*(6*12+10)
        region_map[offset:offset+3] = bytes([255]*3)
        self.raw = {site.MAP: bytes(region_map), site.CW: cw,
                    site.HGT: struct.pack("<II", 25, 17) + struct.pack("<f", site.LEVEL) * (25*17),
                    site.HEIGHT: tga(25, 17, [5, 5, 5]), site.ROUGH: tga(24, 16, [6, 6, 6]),
                    site.GROUND: tga(25, 17, [0, 128, 0]), site.CLIMATE: tga(25, 17, [75]*3),
                    site.FEATURE: tga(12, 8, [0]*3), site.REGIONS: b"Pecs_Province\nPecs\n",
                    site.IMPERIAL: b"settlement\n{\n region Pecs_Province\n}\ncharacter Test, named character, x 1, y 1\n",
                    site.EDITING: b"; partial Editing\n",
                    site.TERRAIN: b"dimensions 12 8\n", site.EVENTS: b"; no donor events\n",
                    site.CFG: b"[features]\r\nmod = mods/Historical\r\n[game]\r\nauto_save = false\r\n",
                    site.LAUNCHER: b"@echo off\r\nexit /b 3\r\n", MODEL: b"synthetic IRELAND modeldb fixture"}
        self.files = {n: self.spec("payload/" + n, raw) for n, raw in self.raw.items()}
        saved_raw = b"; partial saved Editing\n"
        saved = self.spec("saved/Editing.txt", saved_raw)
        self.plan = {"schema": builder.PLAN_SCHEMA, "files": self.files,
                     "observed_manifest_sha256": builder.OBSERVED_MANIFEST_SHA256,
                     "observed_file_map_sha256": builder.OBSERVED_FILE_MAP_SHA256,
                     "observed_target_token": builder.OBSERVED_TARGET_TOKEN,
                     "saved_user_edits": {"status": "experimental_unplayed", "files": {site.EDITING: saved}},
                     "engine": {"path": "M2EX.exe", **site.metadata(b"synthetic engine never executed")}}
        self.scope.enter_context(mock.patch.object(builder, "_expected_observed_targets", side_effect=lambda: builder.target_map_binding(self.files)[1]))
        self.contract = {"baseline": {}, "input_bindings": copy.deepcopy(self.files), "map_edits": self.map_edits,
                         "crosswalk_edits": self.cw_edits, "row239": row, "saved_editing_binding": saved,
                         "protected_pad_samples": {n: site.metadata(site.pad_samples(self.raw[n], n)) for n in site.PHYSICAL}}
        self.unions, compositions = {}, {}
        for flags in itertools.product((False, True), repeat=4):
            labels = tuple(n for n, enabled in zip(site.LABELS, flags) if enabled)
            union = {n: self.raw[n] for n in (site.MAP, site.CW, *site.PHYSICAL)}
            if "host5" in labels:
                value = bytearray(union[site.MAP]); value[18:21] = bytes([8]*3); union[site.MAP] = bytes(value)
                union[site.CW] = union[site.CW].replace(b'"candidate_tiles": 19', b'"candidate_tiles": 20')
            if "ometepe-rincon" in labels:
                value = bytearray(union[site.MAP]); value[21:24] = bytes([9]*3); union[site.MAP] = bytes(value)
                union[site.CW] = union[site.CW].replace(b'"candidate_tiles": 156', b'"candidate_tiles": 163')
                for n in (site.GROUND, site.CLIMATE):
                    value = bytearray(union[n]); value[18] += 1; union[n] = bytes(value)
            for label, off in (("etna", 0), ("eryri", 1)):
                if label in labels:
                    for n, header, width in ((site.HGT, 8, 4), (site.HEIGHT, 18, 3), (site.ROUGH, 18, 3)):
                        value = bytearray(union[n]); value[header+width*off] += 1; union[n] = bytes(value)
            before = {n: site.metadata(union[n]) for n in site.OUTPUTS}
            after = {site.MAP: site.metadata(site.apply(union[site.MAP], self.map_edits)),
                     site.CW: site.metadata(site.apply(union[site.CW], self.cw_edits))}
            compositions[labels] = {"before": before, "after": after, "pre_site_seven_files": {n: site.metadata(raw) for n, raw in union.items()}}
            self.unions[labels] = union
        self.references = {"schema": "dlva-private-finite-pecs-reference-assessment/1", "observed_profile": self.contract["baseline"],
                           "external_engine_declared_by_plan": self.plan["engine"],
                           "cfg_declaration": self.raw[site.CFG].decode(), "observed_launcher_declaration": self.raw[site.LAUNCHER].decode(),
                           "membership_queries": {"CURRENT-REGION-CROSSWALK.json": {"declared": False, "entry": None}},
                           "named_payload_reads": {}}
        for name in site.NAMED_READSET:
            binding = saved if name.startswith("saved:") else self.files[name]
            self.references["named_payload_reads"][name] = {"actual": {k: binding[k] for k in ("bytes", "sha256")}, "source": binding["source"]}
        self.context = {"selected": ["pecs-east"], "contract": self.contract, "compositions": compositions, "references": self.references}

    def spec(self, name, raw):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        return {"bytes": len(raw), "sha256": site.metadata(raw)["sha256"], "operation": "copy",
                "source": {"provider": "repository", "path": name, **site.metadata(raw)}}

    def specs(self, saved=False):
        self.plan_path.write_text(json.dumps(self.plan))
        plan, specs, roots, _ = builder.load_plan(self.plan_path, {"repository": self.repo})
        edits = builder.saved_user_specs(plan, {"repository": self.repo}, roots, specs) if saved else []
        return specs, edits

    def prepared(self, labels=(), ireland=False):
        union = self.unions[tuple(n for n in site.LABELS if n in labels)]
        repairs = {"selected": (["host5"] if "host5" in labels else []) + (["ireland-model-case"] if ireland else []),
                   "outputs": {n: union[n] for n in site.OUTPUTS} if "host5" in labels and "ometepe-rincon" not in labels else {}, "reports": []}
        # A real prior stage returns its own pre-site postimages, never a partially mixed union.
        if "host5" in labels:
            repairs["outputs"] = {n: self.unions[("host5",)][n] for n in site.OUTPUTS}
        if ireland:
            # This fixture proves output disjointness; the inherited repair
            # suite separately runs the actual pinned case producer/texture guards.
            repairs["outputs"][MODEL] = self.raw[MODEL].replace(b"IRELAND", b"ireland")
        terrain = {"selected": [n for n in ("etna", "eryri") if n in labels], "outputs": {}, "report": None}
        if terrain["selected"]:
            terrain["outputs"] = {n: union[n] for n in (site.HGT, site.HEIGHT, site.ROUGH)}
        geography = {"selected": ["ometepe-rincon"] if "ometepe-rincon" in labels else [],
                     "outputs": dict(union) if "ometepe-rincon" in labels else {}, "report": None}
        return repairs, terrain, geography

    def prepare(self, labels=(), saved=False, ireland=False):
        specs, edits = self.specs(saved)
        def read(spec):
            out = io.BytesIO(); builder.transfer(spec, out); return out.getvalue()
        reference_specs = self.specs(True)[1]
        return site.prepare(self.plan, specs, self.context, *self.prepared(labels, ireland), read, edits, reference_specs)

    def test_64_finite_combinations_exact_pair_and_holds(self):
        count = 0
        for flags, saved, ireland in itertools.product(itertools.product((False, True), repeat=4), (False, True), (False, True)):
            labels = tuple(n for n, enabled in zip(site.LABELS, flags) if enabled)
            with self.subTest(labels=labels, saved=saved, ireland=ireland):
                result = self.prepare(labels, saved, ireland)
                self.assertEqual({n: site.metadata(raw) for n, raw in result["outputs"].items()}, self.context["compositions"][labels]["after"])
                self.assertEqual(result["report"]["activation"], "INERT_OBSERVED_CONTROLS_ONLY")
                self.assertEqual(result["report"]["native_tests"], "UNRUN")
                self.assertEqual(result["report"]["global_library_archive_consumers"], "NOT_IN_SCOPE")
                self.assertEqual(len(result["report"]["named_scenarios"]), 3)
                count += 1
        self.assertEqual(count, 64)

    def test_64_portable_output_flag_combinations_refuse_before_any_input_or_output(self):
        for flags in itertools.product((False, True), repeat=6):
            om, host, etna, eryri, ireland, saved = flags
            args = ["--repo-root", str(self.repo / "missing"), "--output-new", str(self.repo / "never"), "--site-repair", "pecs-east"]
            for name, yes, option in (("ometepe-rincon", om, "--map-component"), ("host5", host, "--repair"),
                                      ("ireland-model-case", ireland, "--repair"), ("etna", etna, "--terrain"), ("eryri", eryri, "--terrain")):
                if yes: args.extend((option, name))
            if saved: args.append("--saved-user-edits")
            with mock.patch.object(builder, "read_plan", side_effect=AssertionError("no plan read")), mock.patch.object(builder, "load_plan", side_effect=AssertionError("no provider access")):
                err = io.StringIO()
                with redirect_stderr(err): self.assertEqual(builder.main(args), 1)
            self.assertIn("HELD_PORTABLE_NATIVE_ACTIVATION", err.getvalue())
            self.assertFalse((self.repo / "never").exists())

    def test_direct_build_cannot_bypass_hold(self):
        args = builder.parser().parse_args(["--site-repair", "pecs-east"])
        with mock.patch.object(builder, "bind_resolved_specs", side_effect=AssertionError("no inputs")), self.assertRaisesRegex(builder.BuildError, "HELD_PORTABLE_NATIVE_ACTIVATION"):
            builder.build({}, [], {}, "", args)

    def test_default_selection_stays_off_and_duplicate_rejected(self):
        self.assertEqual(builder.parser().parse_args([]).site_repair, [])
        with self.assertRaisesRegex(builder.BuildError, "Duplicate"):
            builder.site_output_policy(["pecs-east", "pecs-east"], "observed", None, {})
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            site.selections(["pecs-east", "pecs-east"])

    def test_wrong_base_source_and_optional_saved_binding_rejected(self):
        for target in (site.MAP, site.CW, site.HGT, site.IMPERIAL):
            with self.subTest(target=target):
                old = self.files[target]
                self.files[target] = {**old, "source": {**old["source"], "path": "../escape"}}
                with self.assertRaisesRegex(ValueError, "original source"):
                    site.validate_bindings(self.plan, self.context)
                self.files[target] = old
        self.plan["saved_user_edits"]["files"][site.EDITING] = {"bytes": 0}
        with self.assertRaisesRegex(ValueError, "Saved Editing"):
            site.validate_bindings(self.plan, self.context, [site.EDITING])

    def test_actual_missing_or_stale_payload_rejected(self):
        path = self.repo / self.files[site.MAP]["source"]["path"]
        path.write_bytes(b"stale")
        with self.assertRaises(builder.BuildError): self.prepare()
        path.unlink()
        with self.assertRaises(builder.BuildError): self.prepare()

    def test_wrong_recipe_preimage_overlap_and_bool_offset_rejected(self):
        for edits in ([self.map_edits[0], self.map_edits[0]], [{"offset": True, "before": "00", "after": "01"}],
                      [{"offset": 0, "before": "ff", "after": "00"}]):
            with self.subTest(edits=edits), self.assertRaises(ValueError): site.apply(self.raw[site.MAP], edits)

    def test_wrong_posthash_and_missing_resolved_spec_rejected(self):
        self.context["compositions"][()]["after"][site.MAP]["sha256"] = "0"*64
        with self.assertRaisesRegex(ValueError, "postimage"): self.prepare()
        specs, _ = self.specs()
        with self.assertRaisesRegex(ValueError, "resolved site inputs"):
            site.prepare(self.plan, [s for s in specs if s["name"] != site.MAP], self.context, *self.prepared(), lambda spec: b"")

    def test_mixed_map_crosswalk_or_incomplete_dependency_pair_rejected(self):
        specs, _ = self.specs()
        def read(s): return self.raw[s["name"]]
        for mode in ("mixed", "missing", "geography"):
            r, t, g = self.prepared(("host5",))
            if mode == "mixed": r["outputs"][site.CW] = self.raw[site.CW]
            elif mode == "missing": r["outputs"].pop(site.CW)
            else: g = {"selected": ["ometepe-rincon"], "outputs": {site.MAP: self.raw[site.MAP]}}
            with self.subTest(mode=mode), self.assertRaises(ValueError): site.prepare(self.plan, specs, self.context, r, t, g, read)

    def test_only_city_field_changes_all_other_cw_fields_rejected(self):
        after = site.apply(self.raw[site.CW], self.cw_edits)
        for field, value in (("owner", "hungary"), ("candidate_tiles", 170), ("ports_game_xy", [[10, 5]]), ("region", "wrong"), ("index", 240)):
            rows = json.loads(after); rows[0][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "other than239"):
                site.crosswalk_check(self.raw[site.CW], json.dumps(rows).encode(), self.rows[0])

    def test_second_town_port_or_region_pixel_edit_rejected(self):
        after = bytearray(site.apply(self.raw[site.MAP], self.map_edits))
        for offset in (18+3*(3*12+3), 18+3*(6*12+10), 18):
            candidate = bytearray(after); candidate[offset] ^= 1
            with self.subTest(offset=offset), self.assertRaisesRegex(ValueError, "outside the exact"):
                site.marker_check(self.raw[site.MAP], bytes(candidate), self.rows, json.loads(site.apply(self.raw[site.CW], self.cw_edits)))

    def test_all_five_physical_pads_and_new_only_edge_protected(self):
        for name in site.PHYSICAL:
            current = dict(self.raw)
            # New-only right edge of the combined pad: image x15, y9.
            width, height, unit, header = (25, 17, 4, 8) if name == site.HGT else ((24, 16, 3, 18) if name == site.ROUGH else (25, 17, 3, 18))
            offset = header+unit*((height-1-9)*width+15)
            value = bytearray(current[name]); value[offset] ^= 1; current[name] = bytes(value)
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "protected pad"):
                site.physical_check(self.raw, current, self.contract)

    def test_platform_pair_and_feature_guards(self):
        raw = dict(self.raw)
        value = bytearray(raw[site.FEATURE]); value[18+3*(3*12+6)] = 1; raw[site.FEATURE] = bytes(value)
        with self.assertRaisesRegex(ValueError, "feature"): site.physical_check(raw, raw, self.contract)
        # Alter both baseline/current samples and refresh test-only pad anchor:
        # the independent exact3x3 platform rule must still reject the pair.
        raw = dict(self.raw); value = bytearray(raw[site.HEIGHT]); value[18+3*(6*25+12)] = 6; raw[site.HEIGHT] = bytes(value)
        contract = copy.deepcopy(self.contract); contract["protected_pad_samples"][site.HEIGHT] = site.metadata(site.pad_samples(raw[site.HEIGHT], site.HEIGHT))
        with self.assertRaisesRegex(ValueError, "platform/pair"): site.physical_check(raw, raw, contract)

    def test_cache_case_alias_and_saved_physical_collision_rejected(self):
        for name in ("data/world/maps/base/MAP.RWM", "MAP.RWM"):
            self.files[name] = self.files[site.MAP]
            with self.assertRaisesRegex(ValueError, "fresh cache"): site.validate_bindings(self.plan, self.context)
            self.files.pop(name)
        self.files[site.MAP.upper()] = self.files[site.MAP]
        with self.assertRaisesRegex(ValueError, "case collision"): site.validate_bindings(self.plan, self.context)
        self.files.pop(site.MAP.upper())
        with self.assertRaisesRegex(ValueError, "Saved edit overlaps"): site.validate_bindings(self.plan, self.context, [site.HGT])

    def test_duplicate_and_nonfinite_json_rejected(self):
        for raw in (b'{"a":1,"a":2}', b'{"a":NaN}'):
            with self.assertRaises(ValueError): site.decode(raw)

    def test_named_scope_cannot_silently_gain_coordinate_or_region_reference(self):
        with self.assertRaisesRegex(ValueError, "x literal"): site.named_scenario_check(b"character A, x 2616, y 1033", 0)
        with self.assertRaisesRegex(ValueError, "region-key"): site.named_scenario_check(b"region Pecs_Province\n", 0)

    def test_malformed_named_readset_and_membership_rejected(self):
        for mode in ("missing", "extra", "stale", "source", "ambiguous", "boolean", "membership"):
            references = copy.deepcopy(self.references)
            if mode == "missing": references["named_payload_reads"].pop(site.LAUNCHER)
            elif mode == "extra": references["named_payload_reads"]["unnamed-script.txt"] = {}
            elif mode == "stale": references["named_payload_reads"][site.CFG]["actual"]["sha256"] = "0"*64
            elif mode == "source": references["named_payload_reads"][site.CFG]["source"]["path"] = "../escape"
            elif mode == "ambiguous": references["named_payload_reads"][site.CFG]["sourcefile"] = {}
            elif mode == "boolean": references["named_payload_reads"][site.CFG]["actual"]["bytes"] = True
            else: references["membership_queries"]["CURRENT-REGION-CROSSWALK.json"]["declared"] = 0
            with self.subTest(mode=mode), self.assertRaises(ValueError): site.validate_references(self.contract, references)

    def test_unselected_saved_reference_still_requires_exact_payload(self):
        binding = self.contract["saved_editing_binding"]
        (self.repo / binding["source"]["path"]).write_bytes(b"stale unselected reference")
        with self.assertRaises(builder.BuildError): self.prepare(saved=False)

    def test_live_game_and_source_outputs_refused_without_inventory(self):
        for index, name in enumerate(("M2EX.exe", "medieval2.exe", "m2ex.EXE")):
            game = Path(self.temp.name) / ("synthetic-game-" + str(index))
            (game / "mods").mkdir(parents=True)
            (game / name).write_bytes(b"synthetic sentinel; never executed")
            args = ["--repo-root", str(self.repo), "--site-repair", "pecs-east", "--controls", "observed", "--output-new", str(game / "mods" / "new-source")]
            with mock.patch.object(builder, "load_plan", side_effect=AssertionError("no provider access")), mock.patch.object(Path, "rglob", side_effect=AssertionError("no broad inventory")), mock.patch.object(Path, "iterdir", side_effect=AssertionError("no directory listing")):
                err = io.StringIO()
                with redirect_stderr(err): code = builder.main(args)
            self.assertEqual(code, 1)
            self.assertIn("existing game installation", err.getvalue())
            self.assertFalse((game / "mods/new-source").exists())
        with self.assertRaisesRegex(builder.BuildError, "source/provider"):
            builder.site_output_policy(["pecs-east"], "observed", self.repo / "new-source", {"repository": self.repo})
        with self.assertRaisesRegex(builder.BuildError, "source/provider"):
            builder.site_output_policy(["pecs-east"], "observed", ROOT / "new-source", {})

    def test_existing_destination_and_missing_parent_are_rejected(self):
        with self.assertRaisesRegex(builder.BuildError, "nonexistent"):
            builder.site_output_policy(["pecs-east"], "observed", self.repo, {"repository": self.repo})
        with self.assertRaises(OSError):
            builder.site_output_policy(["pecs-east"], "observed", Path(self.temp.name) / "absent-parent/new", {})

    def test_64_inert_builds_keep_observed_proof_and_write_shared_targets_once(self):
        def components(plan, names, saved_names=()):
            if not names: return None, None
            site.selections(names); site.validate_bindings(plan, self.context, saved_names); return site, self.context
        for index, flags in enumerate(itertools.product((False, True), repeat=6)):
            om, host, etna, eryri, ireland, saved = flags
            labels = tuple(n for n, enabled in zip(site.LABELS, (om, host, etna, eryri)) if enabled)
            r, t, g = self.prepared(labels, ireland)
            args = ["--repo-root", str(self.repo), "--site-repair", "pecs-east", "--controls", "observed"]
            for option, names in (("--repair", r["selected"]), ("--terrain", t["selected"]), ("--map-component", g["selected"])):
                for name in names: args.extend((option, name))
            if saved: args.append("--saved-user-edits")
            output = Path(self.temp.name) / ("inert-source-" + str(index))
            args.extend(("--output-new", str(output)))
            self.plan_path.write_text(json.dumps(self.plan))
            writes, proof = {}, []
            real_write, real_verify = Path.write_bytes, builder.verify_output
            def observed(folder, expected, receipt_present=False):
                result = real_verify(folder, expected, receipt_present)
                proof.append(True)
                return result
            def write(path, raw):
                if path.is_relative_to(output) and path.relative_to(output).as_posix() in site.OUTPUTS:
                    self.assertTrue(proof)
                    name = path.relative_to(output).as_posix(); writes[name] = writes.get(name, 0) + 1
                return real_write(path, raw)
            with ExitStack() as stack:
                stack.enter_context(mock.patch.object(builder, "site_components", side_effect=components))
                for name, value in (("preflight_repairs", r), ("preflight_terrain", t), ("preflight_map_components", g)):
                    stack.enter_context(mock.patch.object(builder, name, return_value=value))
                stack.enter_context(mock.patch.object(Path, "write_bytes", new=write))
                stack.enter_context(mock.patch.object(builder, "verify_output", side_effect=observed))
                out, err = io.StringIO(), io.StringIO()
                with redirect_stdout(out), redirect_stderr(err): code = builder.main(args)
            self.assertEqual((code, err.getvalue()), (0, ""))
            self.assertEqual(writes, {n: 1 for n in site.OUTPUTS})
            receipt = json.loads((output / builder.RECEIPT_NAME).read_bytes())
            self.assertTrue(receipt["exact_observed_replay"]["passed"])
            self.assertTrue(receipt["derived_profile"])
            self.assertEqual(receipt["candidate_class"], "STATIC_SOURCE_CANDIDATE")
            self.assertEqual(receipt["native_activation"], "HELD")
            self.assertEqual(receipt["native_tests"], "UNRUN")
            self.assertEqual(receipt["global_library_archive_consumers"], "NOT_IN_SCOPE")
            self.assertEqual(receipt["implicit_M2EX_runtime_loading"], "UNCLAIMED")
            for name, expected in receipt["final_manifest"].items(): self.assertEqual(site.metadata((output / name).read_bytes()), expected)
            for name, expected in self.context["compositions"][labels]["after"].items(): self.assertEqual(site.metadata((output / name).read_bytes()), expected)
            self.assertEqual((output / site.LAUNCHER).read_bytes(), self.raw[site.LAUNCHER])
            self.assertEqual((output / site.CFG).read_bytes(), self.raw[site.CFG])
            self.assertEqual((output / MODEL).read_bytes(), self.raw[MODEL].replace(b"IRELAND", b"ireland") if ireland else self.raw[MODEL])


    def test_128_schema_and_128_verify_dispatches_preserve_inert_scope(self):
        def components(plan, names, saved_names=()):
            if not names: return None, None
            site.selections(names); site.validate_bindings(plan, self.context, saved_names); return site, self.context
        for flags in itertools.product((False, True), repeat=7):
            om, host, etna, eryri, ireland, saved, portable = flags
            labels = tuple(n for n, enabled in zip(site.LABELS, (om, host, etna, eryri)) if enabled)
            r, t, g = self.prepared(labels, ireland)
            args = ["--repo-root", str(self.repo), "--site-repair", "pecs-east", "--controls", "portable" if portable else "observed"]
            for option, names in (("--repair", r["selected"]), ("--terrain", t["selected"]), ("--map-component", g["selected"])):
                for name in names: args.extend((option, name))
            if saved: args.append("--saved-user-edits")
            self.plan_path.write_text(json.dumps(self.plan))
            with ExitStack() as stack:
                stack.enter_context(mock.patch.object(builder, "site_components", side_effect=components))
                for name in ("repair_components", "terrain_components", "map_components"):
                    stack.enter_context(mock.patch.object(builder, name, return_value=(None, None if name != "repair_components" else {})))
                for name, value in (("preflight_repairs", r), ("preflight_terrain", t), ("preflight_map_components", g)):
                    stack.enter_context(mock.patch.object(builder, name, return_value=value))
                for schema in (False, True):
                    out, err = io.StringIO(), io.StringIO()
                    if schema:
                        with mock.patch.object(builder, "existing_root", side_effect=AssertionError("schema cannot resolve payload")), mock.patch.object(builder, "preflight", side_effect=AssertionError("schema cannot read payload")), redirect_stdout(out), redirect_stderr(err):
                            code = builder.main(args + ["--schema-only"])
                    else:
                        with redirect_stdout(out), redirect_stderr(err): code = builder.main(args)
                    self.assertEqual((code, err.getvalue()), (0, ""))
                    result = json.loads(out.getvalue()); self.assertEqual(result["site_activation"], "INERT_OBSERVED_CONTROLS_ONLY")
                    self.assertEqual(result["writes"], 0)
                    if not schema: self.assertEqual(result["site_repair_validation"]["native_tests"], "UNRUN")


class ProductionSiteBindingTests(unittest.TestCase):
    def test_observed_pecs_output_cannot_bypass_complete_production_binding(self):
        repo = Path(r"C:\Users\ian_c\Documents\DLVA\Deus-Lo-Vult")
        plan = json.loads((repo / "profiles/1180-observed/BUILD-INPUTS.json").read_bytes())
        plan["files"].pop("data/export_descr_unit.txt")
        with tempfile.TemporaryDirectory(prefix="dlva-inert-site-production-binding-") as folder:
            folder = Path(folder)
            source = folder / "incomplete-plan.json"
            source.write_text(json.dumps(plan))
            output = folder / "never-created-inert-source"
            args = ["--repo-root", str(repo), "--plan", str(source), "--site-repair", "pecs-east", "--controls", "observed", "--output-new", str(output)]
            with ExitStack() as guards:
                for name in ("existing_root", "transfer", "preflight", "output_destination"):
                    guards.enter_context(mock.patch.object(builder, name, side_effect=AssertionError("incomplete profile precedes provider/payload/output access")))
                err = io.StringIO()
                with redirect_stderr(err): code = builder.main(args)
            self.assertEqual(code, 1)
            self.assertIn("Observed target-map binding differs", err.getvalue())
            self.assertFalse(output.exists())



if __name__ == "__main__":
    unittest.main()

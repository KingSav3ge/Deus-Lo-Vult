from pathlib import Path
import copy
import importlib.util
import json
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT/'tools/preview_duplicate_port_receipt.py'
DATA = ROOT/'validation/alpha08-port-receipt-preview-v1'
spec = importlib.util.spec_from_file_location('port_receipt_preview', TOOL)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class PreviewChecks(unittest.TestCase):
    def setUp(self):
        self.routes = m.parse_json((DATA/'ROUTES.json').read_text())
        self.approval = m.parse_json((DATA/'SYNTHETIC-APPROVAL.json').read_text())
        self.receipt = m.parse_json((DATA/'SYNTHETIC-RECEIPT.json').read_text())
    def run_preview(self): return m.preview(self.receipt, self.approval, self.routes)
    def rebind_approval(self):
        self.receipt['approval_sha256'] = m.digest(self.approval)
        for section in ('source','engine','method','cache'):
            self.receipt[section]['identity'] = copy.deepcopy(self.approval[section])
    def select_route(self, row, reverse=False):
        event = self.receipt['event']; name = row['foreign_region']
        event['host']['native_region'] = name
        self.receipt['bindings'][0]['native_region'] = name
        pair = [row['foreign_port_game_xy'], row['ambiguous_port_game_xy']]
        if reverse: pair.reverse()
        event['existing_port']['xy'], event['attempted_port']['xy'] = copy.deepcopy(pair)
    def test_all13_routes_and_both_event_orders(self):
        for row in self.routes['routes']:
            for reverse in (False,True):
                with self.subTest(route=row['route_id'], reverse=reverse):
                    self.select_route(row,reverse)
                    self.assertEqual(self.run_preview()['matched_route_id'],row['route_id'])
    def test_result_never_qualifies_native_or_authenticates_approval(self):
        r=self.run_preview()
        for key in ('approval_authenticated','actual_engine_host_rule_established','native_qualified','source_change_selected'):self.assertIs(r[key],False)
        self.assertEqual((r['evidence_bodies_read'],r['native_operations']),(0,0))
    def test_required_top_level_fields(self):
        original=copy.deepcopy(self.receipt)
        for key in original:
            self.receipt=copy.deepcopy(original);del self.receipt[key]
            with self.subTest(key=key),self.assertRaises(m.Refusal):self.run_preview()
    def test_required_nested_fields(self):
        original=copy.deepcopy(self.receipt)
        for section in ('source','engine','cache','method','log','event'):
            for key in original[section]:
                self.receipt=copy.deepcopy(original);del self.receipt[section][key]
                with self.subTest(section=section,key=key),self.assertRaises(m.Refusal):self.run_preview()
    def test_null_engine_identity_refused(self):
        self.approval['engine']['executable']=None;self.rebind_approval()
        with self.assertRaises(m.Refusal):self.run_preview()
    def test_engine_hash_prefix_refused(self):
        self.approval['engine']['executable']['sha256']='891b2436';self.rebind_approval()
        with self.assertRaises(m.Refusal):self.run_preview()
    def test_engine_identity_mismatch_refused(self):
        self.receipt['engine']['identity']['executable']['sha256']='a'*64
        with self.assertRaises(m.Refusal):self.run_preview()
    def test_dependency_identity_missing_refused(self):
        del self.approval['engine']['dependencies'];self.rebind_approval()
        with self.assertRaises(m.Refusal):self.run_preview()
    def test_wrong_review_epoch_refused(self):
        self.approval['review_base']['commit']='1'*40;self.rebind_approval()
        with self.assertRaises(m.Refusal):self.run_preview()
    def test_wrong_native_epoch_refused(self):
        self.approval['source']['native_epoch']='Alpha 0.7';self.rebind_approval()
        with self.assertRaises(m.Refusal):self.run_preview()
    def test_wrong_map_pin_refused(self):
        self.approval['source']['input_pins']['map']['sha256']='1'*64;self.rebind_approval()
        with self.assertRaises(m.Refusal):self.run_preview()
    def test_wrong_source_commit_vs_approval_refused(self):
        self.receipt['source']['identity']['commit']='1'*40
        with self.assertRaises(m.Refusal):self.run_preview()
    def test_full_assembly_identity_missing_refused(self):
        del self.approval['source']['assembly'];self.rebind_approval()
        with self.assertRaises(m.Refusal):self.run_preview()
    def test_cache_identity_mismatch_refused(self):
        self.receipt['cache']['identity']['generated']['sha256']='1'*64
        with self.assertRaises(m.Refusal):self.run_preview()
    def test_warm_cache_branch_refused(self):
        self.approval['cache']['branch']='LOAD_EXISTING';self.rebind_approval()
        with self.assertRaises(m.Refusal):self.run_preview()
    def test_present_preexisting_cache_refused(self):
        self.approval['cache']['before']={'state':'PRESENT','identity':self.approval['cache']['generated']};self.rebind_approval()
        with self.assertRaises(m.Refusal):self.run_preview()
    def test_bad_cache_order_refused(self):
        self.receipt['cache']['save_line']=50
        with self.assertRaises(m.Refusal):self.run_preview()
    def test_open_log_refused(self):
        self.receipt['log']['closed']=False
        with self.assertRaises(m.Refusal):self.run_preview()
    def test_line_outside_log_refused(self):
        self.receipt['event']['assertion']['line']=501
        with self.assertRaises(m.Refusal):self.run_preview()
    def test_mixed_run_section_receipts_refused(self):
        original=copy.deepcopy(self.receipt)
        for section in ('source','engine','method','cache','log','event'):
            self.receipt=copy.deepcopy(original);self.receipt[section]['run_id']='OTHER-RUN'
            with self.subTest(section=section),self.assertRaises(m.Refusal):self.run_preview()
    def test_mixed_run_port_or_binding_refused(self):
        original=copy.deepcopy(self.receipt)
        for port in ('existing_port','attempted_port'):
            self.receipt=copy.deepcopy(original);self.receipt['event'][port]['run_id']='OTHER-RUN'
            with self.subTest(port=port),self.assertRaises(m.Refusal):self.run_preview()
        self.receipt=copy.deepcopy(original);self.receipt['bindings'][0]['run_id']='OTHER-RUN'
        with self.assertRaises(m.Refusal):self.run_preview()
    def test_approval_digest_mismatch_refused(self):
        self.receipt['approval_sha256']='0'*64
        with self.assertRaises(m.Refusal):self.run_preview()
    def test_missing_explicit_binding_refused(self):
        self.receipt['bindings']=[]
        with self.assertRaises(m.Refusal):self.run_preview()
    def test_wrong_engine_id_binding_refused(self):
        self.receipt['bindings'][0]['engine_region_id']+=1
        with self.assertRaises(m.Refusal):self.run_preview()
    def test_duplicate_bindings_refused(self):
        self.receipt['bindings']*=2
        with self.assertRaises(m.Refusal):self.run_preview()
    def test_engine_id_reassigned_refused(self):
        b=copy.deepcopy(self.receipt['bindings'][0]);b['native_region']='Other_Province';self.receipt['bindings'].append(b)
        with self.assertRaises(m.Refusal):self.run_preview()
    def test_name_has_multiple_engine_ids_refused(self):
        b=copy.deepcopy(self.receipt['bindings'][0]);b['engine_region_id']+=1;self.receipt['bindings'].append(b)
        with self.assertRaises(m.Refusal):self.run_preview()
    def test_two_ports_not_on_same_host_refused(self):
        self.receipt['event']['attempted_port']['engine_region_id']+=1
        with self.assertRaises(m.Refusal):self.run_preview()
    def test_identical_existing_and_attempted_refused(self):
        self.receipt['event']['attempted_port']['xy']=self.receipt['event']['existing_port']['xy']
        with self.assertRaises(m.Refusal):self.run_preview()
    def test_top_left_frame_refused(self):
        self.receipt['event']['coordinate_frame']='IMAGE_TOP_LEFT'
        with self.assertRaises(m.Refusal):self.run_preview()
    def test_xy_bounds_and_bool_refused(self):
        original=copy.deepcopy(self.receipt)
        for xy in ([3400,1],[1,1540],[-1,1],[True,1],[1.0,1]):
            self.receipt=copy.deepcopy(original);self.receipt['event']['attempted_port']['xy']=xy
            with self.subTest(xy=xy),self.assertRaises(m.Refusal):self.run_preview()
    def test_different_error_is_not_joinable(self):
        self.receipt['event']['assertion']['message']='different error'
        with self.assertRaises(m.Refusal):self.run_preview()
    def test_unmodeled_pair_is_held(self):
        self.receipt['event']['attempted_port']['xy']=[1,1]
        with self.assertRaisesRegex(m.Refusal,'UNMODELED_ROUTE_NO_MATCH'):self.run_preview()
    def test_wrong_host_name_is_held(self):
        self.receipt['event']['host']['native_region']='Unmodeled_Province';self.receipt['bindings'][0]['native_region']='Unmodeled_Province'
        with self.assertRaisesRegex(m.Refusal,'UNMODELED_ROUTE_NO_MATCH'):self.run_preview()
    def test_nonunique_route_join_refused(self):
        row=self.routes['routes'][0]
        with self.assertRaisesRegex(m.Refusal,'NONUNIQUE_ROUTE_MATCH'):
            m.unique_join([row,row],row['foreign_region'],row['foreign_port_game_xy'],row['ambiguous_port_game_xy'])
    def test_route_contract_tampering_refused(self):
        self.routes['routes'].append(self.routes['routes'][0])
        with self.assertRaisesRegex(m.Refusal,'ROUTE_CONTRACT_PIN_MISMATCH'):self.run_preview()
    def test_engine_ids_need_not_equal_source_ids_or_persist_across_runs(self):
        value=81234
        self.receipt['bindings'][0]['engine_region_id']=value
        self.receipt['event']['host']['engine_region_id']=value
        for name in ('existing_port','attempted_port'):self.receipt['event'][name]['engine_region_id']=value
        self.assertEqual(self.run_preview()['compiled_host_declared_in_fixture']['engine_region_id'],value)
    def test_no_self_elevation_to_actual_receipts(self):
        self.receipt['synthetic']=False
        with self.assertRaises(m.Refusal):self.run_preview()
    def test_no_self_elevation_to_actual_approval(self):
        self.approval['synthetic']=False;self.rebind_approval()
        with self.assertRaises(m.Refusal):self.run_preview()
    def test_missing_method_documentation_refused(self):
        del self.approval['method']['documentation'];self.rebind_approval()
        with self.assertRaises(m.Refusal):self.run_preview()
    def test_port_order_refused(self):
        self.receipt['event']['existing_port']['line']=195
        with self.assertRaises(m.Refusal):self.run_preview()
    def test_bool_bytes_refused(self):
        self.approval['engine']['executable']['bytes']=True;self.rebind_approval()
        with self.assertRaises(m.Refusal):self.run_preview()
    def test_extra_unknown_field_refused(self):
        self.receipt['native_qualified']=True
        with self.assertRaises(m.Refusal):self.run_preview()
    def test_duplicate_json_key_refused(self):
        with self.assertRaises(m.Refusal):m.parse_json('{"run_id":"A","run_id":"B"}')
    def test_nonfinite_json_refused(self):
        with self.assertRaises(m.Refusal):m.parse_json('{"bytes":NaN}')
    def test_cli_positive_is_synthetic_only(self):
        result=subprocess.run([sys.executable,'-B',str(TOOL),'--receipt',str(DATA/'SYNTHETIC-RECEIPT.json'),'--approval',str(DATA/'SYNTHETIC-APPROVAL.json'),'--routes',str(DATA/'ROUTES.json')],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        output=json.loads(result.stdout);self.assertFalse(output['native_qualified']);self.assertEqual(output['matched_route_id'],'R01')
    def test_cli_refuses_same_input_file(self):
        result=subprocess.run([sys.executable,'-B',str(TOOL),'--receipt',str(DATA/'SYNTHETIC-RECEIPT.json'),'--approval',str(DATA/'SYNTHETIC-RECEIPT.json'),'--routes',str(DATA/'ROUTES.json')],capture_output=True,text=True)
        self.assertEqual(result.returncode,2);self.assertEqual(json.loads(result.stdout)['status'],'REFUSED_PREVIEW')

if __name__ == '__main__': unittest.main(verbosity=2)

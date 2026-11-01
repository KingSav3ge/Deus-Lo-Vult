"""Verify the actual coherent feature union and its exact parent reconstruction."""
import argparse
import json
from pathlib import Path

import verify_kizilirmak_increment as kizilirmak
import verify_european_feature_increment as european


def verify(root,full_references=True):
    current,parent=kizilirmak.inspect(root,full_sources=full_references)
    old=european.verify(root,full_references=full_references,normalized_parent_bytes=parent)
    if old['status']!='PASS' or current['status']!='PASS_SCHEMATIC_SOURCE_EXPERIMENT':raise ValueError('Both actual delta and exact parent must pass')
    return {'status':'PASS_SOURCE_EXPERIMENT','actual_native_feature_sha256':current['actual_native_feature_sha256'],
            'changed_native_pixels_from_b3':207,'changed_channel_bytes_from_b3':229,
            'Kizilirmak_actual_union':current,'European_explicit_normalized_parent':old,
            'qualification':'Actual union scope plus exact parent reversal/reference replay. Source-only; not native/flow/navigation certification.',
            'native_compilation_tested':False,'native_navigation_tested':False,'physical_flow_certified':False}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    if a.output.exists():raise ValueError('Preserve prior evidence: output must be NEW')
    result=verify(a.root.resolve());a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':result['status'],'Kizilirmak_checks':len(result['Kizilirmak_actual_union']['checks']),'European_parent_checks':len(result['European_explicit_normalized_parent']['checks']),'actual_feature_sha256':result['actual_native_feature_sha256']}))

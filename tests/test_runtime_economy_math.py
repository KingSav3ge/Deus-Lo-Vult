"""Cross-language arithmetic parity on the pinned standalone Squirrel VM.

This executes only our pure arithmetic source. It is not M2EX binding evidence.
"""
import hashlib
import json
import os
from pathlib import Path
import random
import subprocess
import tempfile
import unittest

import dlva_treasury_inflation as inflation

ROOT=Path(__file__).resolve().parents[1]
COMPILER=Path(os.environ.get('DLVA_SQUIRREL','/workspace/dlva-squirrel-compiler-20261113-01/bin/dlva-sq'))
COMPILER_SHA='5e38f2147d3a999eed7aa9989c50d7dea7d07828448d38589071090e5afd3052'


@unittest.skipUnless(COMPILER.is_file(),'Explicit pinned standalone Squirrel compiler required; native engine is never used')
class RuntimeMathTests(unittest.TestCase):
    def test_runtime_arithmetic_matches_exact_reference_vectors(self):
        self.assertEqual(hashlib.sha256(COMPILER.read_bytes()).hexdigest(),COMPILER_SHA)
        cases=[];expected=[]
        def add(row,result):cases.append(row);expected.append(result)
        for n in [0,1,2,3,4,7,1001,503,2147483647]:
            for tpy in [1,2,4]:
                for carry in range(tpy):
                    q,r=divmod(n+carry,tpy);add(['accrue',n,carry,tpy],f'A|{q}|{r}')
        for row in [['accrue',1,4,4],['accrue',-1,0,4],['accrue',True,0,4],['accrue',1,0,3]]:add(row,'E')
        for n in [-2147483648,-1,0,9999,10000,19999,20000,29999,30000,39999,40000,49999,50000,59999,60000,2147483647]:
            add(['band',n],f'B|{inflation.band_percent(n)}')
        for n in [True,1.5,None]:add(['band',n],'E')
        rng=random.Random(1180)
        amounts=[None,-2147483648,-1,0,1,50,51,100,1001,2147483647]+[rng.randrange(0,2147483648) for _ in range(100)]
        for n in amounts:
            for pct in [0,5,10,15,20,25,30]:
                try:result=inflation.scale_cost(n,pct);expect='C|null' if result is None else f'C|{result}'
                except ValueError:expect='E'
                add(['cost',n,pct],expect)
        for row in [['cost',True,5],['cost',1.5,5],['cost',100,7],['cost',100,-5]]:add(row,'E')
        for q in range(1,5):
            warm=int(q in [2,3]);add(['phase',q],f'P|{warm}|{warm}|{1-warm}')
        for q in [0,5,True,1.5]:add(['phase',q],'E')
        wrapper='local m = dofile('+json.dumps(str(ROOT/'runtime/dlva_economy_math.nut'))+');\nlocal cases = '+json.dumps(cases)+';\n'
        wrapper+='''foreach (c in cases) {
    try {
        if (c[0] == "accrue") { local r=m.accrue(c[1],c[2],c[3]); print("A|"+r.amount+"|"+r.carry+"\\n"); }
        else if (c[0] == "band") print("B|"+m.band(c[1])+"\\n");
        else if (c[0] == "cost") { local r=m.cost(c[1],c[2]); print("C|"+(r==null?"null":r.tostring())+"\\n"); }
        else { local r=m.phase(c[1]); print("P|"+r.season_counter+"|"+r.kivals_summer+"|"+r.kivals_winter+"\\n"); }
    } catch (e) { print("E\\n"); }
}
'''
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'pure-economy-parity.nut';p.write_text(wrapper)
            result=subprocess.run([str(COMPILER),str(p)],capture_output=True,text=True,timeout=30)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stderr,'')
        self.assertEqual(result.stdout.splitlines(),expected)
        print(json.dumps({'standalone_vectors':len(cases),'selected_engine_binding_verified':False}))


if __name__=='__main__':unittest.main()

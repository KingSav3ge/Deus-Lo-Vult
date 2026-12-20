"""Build holy_war variants: python3 -I holy_variants.py OUTDIR name=edge,build_pri,cross_pri,same_pri,buildup ..."""
import sys, os
sys.path.insert(0, '/home/user/tools'); sys.path.insert(0, '/home/user/twex/src')
import presets_build as pb
from twex.ai import cai, cai_eval
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
lr, rels = pb.label_religions('/home/user/work/final')
pb.PRESETS = {'holy_war': pb.PRESETS['holy_war']}
for spec in sys.argv[2:]:
    name, v = spec.split('=')
    e, b, c, s, u = v.split(',')
    pb.HOLY.update(edge=float(e), build_pri=int(b), cross_pri=int(c), same_pri=int(s), buildup=u == '1')
    text, changed, stats = pb.build('/home/user/out/cai_fixed.xml', lr, rels)['holy_war']
    open(os.path.join(out, name + '.xml'), 'wb').write(text.encode('latin-1'))
    db = cai.read_text(text)
    print(name, changed, stats, 'unreachable', sum(len(cai_eval.shadowed(l.as_dict())) for l in db.labels))

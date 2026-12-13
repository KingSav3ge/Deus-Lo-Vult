"""Stage the battle-side modeldb fixes (12-09) on the live modeldb. Writes stage/data/unit_models/battle_models.modeldb,
PLAN.json. Then re-run check.py --modeldb stage/... to confirm.
1. Texture/attachment files that exist nowhere: repoint the entry to an existing file of a close faction (FIX below).
2. Sprites (.spr) that exist nowhere: repoint to the sprite another faction of the same model uses (file exists).
3. Owning factions with no texture entry in a model that has no merc fallback: copy the closest faction's entry
   (builds-audit modeldb_fix: same culture first, then most models in common)."""
import os, re, sys, json, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'claude-builds-audit-20261207', 'modeldb'))
import check as C, modeldb_fix as MF
LIVE = C.MDB
ST = os.path.join(HERE, 'stage', 'data', 'unit_models'); os.makedirs(ST, exist_ok=True)
OUT = os.path.join(ST, 'battle_models.modeldb')
FIX = {   # (model, faction, old path) -> new path
    ('latin_handgunners', 'knights_templar', 'unit_models/_Units/LN_3QPlate_HalfPlate/textures/mtw2_LN_halfplate_knights_templar.texture'):
        'unit_models/_Units/LN_3QPlate_HalfPlate/textures/mtw2_ln_halfplate_cruzad.texture',
    ('eastern_captain_early_flag', 'georgia', 'unit_models/AttachmentSets/final general_timurids_Early.texture'):
        'unit_models/AttachmentSets/final general_georgia_Early.texture',
    ('eastern_captain_early_flag', 'georgia', 'unit_models/AttachmentSets/final general_timurids_norm_Early.texture'):
        'unit_models/AttachmentSets/final general_georgia_norm_Early.texture',
    ('dismounted_mailed_knights', 'poland', 'unit_models/AttachmentSets/Final Kite_poland_diff.texture'):
        'unit_models/AttachmentSets/Final Kite_hre_diff.texture',
    ('dismounted_mailed_knights', 'poland', 'unit_models/AttachmentSets/Final Kite_poland_norm.texture'):
        'unit_models/AttachmentSets/Final Kite_hre_norm.texture',
    ('afarrr_camel_spearmens_ug1', 'merc', 'unit_models/_Units/ME_Burmous_Padded/textures/ME_burmous_mali.texture'):
        'unit_models/_Units/ME_Burmous_Padded/textures/ME_burmous_mercs.texture',
}
for f in ('slave', 'poland', 'pomerania'):
    FIX[('druzhina', f, 'unit_models/rus/attachments/rus_equipment_advans_reb.texture')] = 'unit_models/rus/attachments/rus_equipment_advans_kiy.texture'
for v in FIX.values(): assert C.has(v), v

t = open(LIVE, 'rb').read().decode('latin-1')
plan = {'repoint': [], 'sprites': [], 'textures_added': [], 'problems': []}
edits = []   # (start, end, replacement) on t
def entry_spans(md):
    """Positions of every 4-string entry of the model: yields (section, faction, [(start,end,value) x4])."""
    k = C.Tok(t, md['start']); k.st(); k.num(); nl = int(k.num())
    for _ in range(nl): k.st(); k.num()
    for sec in ('tex', 'att'):
        n = int(k.num())
        for _ in range(n):
            vals = []
            for _ in range(4):
                k.ws(); a = k.p; v = k.st(); vals.append((a, k.p, v))
            yield sec, vals[0][2], vals
tok = lambda v: '%d %s' % (len(v), v) if v else '0'
for mn in sorted(C.used_models):
    md = C.MODELS[mn]
    if not md.get('lods'): continue
    ents = list(entry_spans(md))
    good_spr = next((v[3][2] for s, f, v in ents if s == 'tex' and v[3][2] and C.has(v[3][2])), None)
    for sec, f, vals in ents:
        for i, (a, b, v) in enumerate(vals[1:], 1):
            new = FIX.get((mn, f.lower(), v))
            if new:
                edits.append((a, b, tok(new))); plan['repoint'].append({'model': md['name'], 'faction': f, 'section': sec, 'old': v, 'new': new})
            elif sec == 'tex' and i == 3 and v and not C.has(v):
                if good_spr: edits.append((a, b, tok(good_spr))); plan['sprites'].append({'model': md['name'], 'faction': f, 'old': v, 'new': good_spr})
                else: plan['problems'].append('no existing sprite in %s for %s' % (md['name'], f))
missed = [k for k in FIX if not any(r['model'].lower() == k[0] and r['faction'].lower() == k[1] and r['old'] == k[2] for r in plan['repoint'])]
if missed: sys.exit('fix entries not found: %s' % missed)
for a, b, rep in sorted(edits, reverse=True): t = t[:a] + rep + t[b:]
tmp = OUT + '.step1'; open(tmp, 'wb').write(t.encode('latin-1'))
# 3. missing faction textures where the model has no merc entry (modeldb_fix skips models with merc itself)
MF.edu_models_units = {m: C.MODEL_UNITS[m] for m in C.MODEL_UNITS}
gaps = {}
for m, owners in C.used_models.items():
    if m not in C.MODEL_UNITS: continue
    tf = {e[0].lower() for e in C.MODELS[m]['tex']}
    miss = {f for f in owners if f not in tf and f != 'slave' and f in C.fac}
    if miss and 'merc' not in tf: gaps[m] = set(owners)
p3, prob3 = MF.build(tmp, OUT, gaps, C.fac, C.EDU_OWN, C.has)
os.remove(tmp)
plan['textures_added'] = p3; plan['problems'] += prob3
json.dump(plan, open(os.path.join(HERE, 'PLAN.json'), 'w'), indent=1)
print('repointed %d texture/attachment paths | %d sprites | %d faction textures added | problems %d'
      % (len(plan['repoint']), len(plan['sprites']), len(p3), len(plan['problems'])))
for p in plan['problems'][:10]: print(' !', p)

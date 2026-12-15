#!/usr/bin/env python3
"""Build the staged dlva_ai_armies.nut from Builds and Units' army_templates.json + PLAYSTYLES.csv.

    py -3.13 -I -B build_armies.py --templates <army_templates.json> --playstyles <PLAYSTYLES.csv> --output stage
        [--edu <export_descr_unit.txt>] [--sm-factions <descr_sm_factions.txt>] [--reigns <dlva_ai_reigns.nut>]

Schema (schema_version 1): top level schema_version, eras [{name, from, to}], purposes, playstyle_tags, _about; every
other key is a faction -> [{id, kind core|quick|naval, era {name, from, to}, purpose, weight 0-1,
units [{type, count, role, fallback [...], min_building {building, level}}]}].
A unit or fallback counts as owned when EDU ownership names the faction or its culture (descr_sm_factions).
A main unit that is missing or not owned is a problem (refused); a fallback that is, is dropped with a note.
min_building is not carried into the nut: the module asks each settlement what it can recruit right now.
--edu defaults to the roster parity2 stage EDU (the templates assume its 125 new units); the receipt records the unit
names the build relied on, and install.py refuses unless the live EDU has every one of them.
Reads only; writes the stage folder.
"""
import argparse, collections, csv, hashlib, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = HERE.parent
GAME = Path(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War')
MOD = GAME / 'mods/Deus_Lo_Vult_Ascendance_Beta_1180'
PARITY_EDU = WORK / 'claude-roster-parity-20261207/parity2/stage/data/export_descr_unit.txt'
ROLES = ['general', 'spear', 'melee_inf', 'missile_inf', 'gunpowder', 'light_cav', 'shock_cav', 'missile_cav', 'siege', 'naval']
KINDS = ['core', 'quick', 'naval']
META = {'schema_version', 'eras', 'purposes', 'playstyle_tags'}

# design weights: how a personality leans toward a template's purpose (1.0 = neutral; missing = 1.0)
W_GROUP = {   # reigns type groups
    'crusading': {'shock': 1.4, 'field': 1.2, 'siege': 1.2},
    'jihad':     {'field': 1.3, 'shock': 1.2, 'siege': 1.2, 'raid': 1.1},
    'imperial':  {'field': 1.3, 'siege': 1.3, 'defence': 1.1},
    'steppe':    {'raid': 1.6, 'missile': 1.3, 'shock': 1.1, 'siege': 0.6, 'defence': 0.7},
    'sea':       {'naval': 1.5, 'defence': 1.2, 'missile': 1.1, 'siege': 0.8},
    'commune':   {'defence': 1.4, 'missile': 1.2, 'relief': 1.2, 'shock': 0.8},
    'restive':   {'raid': 1.3, 'field': 1.1},
    'small':     {'defence': 1.5, 'relief': 1.3, 'levy': 1.2, 'siege': 0.6, 'shock': 0.8, 'naval': 0.8},
}
W_TEMP = {    # reigns temperaments (from the v7.5 accessor dlva_reigns_state)
    'conqueror': {'field': 1.3, 'siege': 1.4}, 'warlord': {'shock': 1.4, 'field': 1.2}, 'hothead': {'shock': 1.5, 'defence': 0.7},
    'glory_seeker': {'shock': 1.4}, 'chivalric': {'shock': 1.3}, 'crusader_king': {'shock': 1.2, 'siege': 1.2},
    'pious_warrior': {'shock': 1.2, 'field': 1.1}, 'expansionist': {'field': 1.2, 'siege': 1.3},
    'horse_lord': {'raid': 1.3, 'missile': 1.2, 'shock': 1.2}, 'raider_king': {'raid': 1.6},
    'gambler': {'shock': 1.3, 'raid': 1.2}, 'grand_strategist': {'field': 1.2, 'siege': 1.2},
    'cautious': {'defence': 1.4, 'missile': 1.2, 'shock': 0.8}, 'castellan': {'defence': 1.6, 'relief': 1.3},
    'paranoid': {'defence': 1.4, 'relief': 1.3}, 'builder': {'defence': 1.2, 'siege': 0.8},
    'miser': {'levy': 1.3, 'defence': 1.2, 'shock': 0.8}, 'peacemaker': {'defence': 1.3, 'shock': 0.8},
    'seafarer': {'naval': 1.5}, 'shipwright': {'naval': 1.5}, 'mercenary_captain': {'field': 1.2, 'raid': 1.2},
    'tyrant': {'field': 1.2, 'levy': 1.2}, 'peoples_king': {'levy': 1.3, 'defence': 1.1},
}
W_TEMP_RESERVE = {   # multiplier on the money reserve
    'hothead': {'x': 0.6}, 'gambler': {'x': 0.5}, 'spendthrift': {'x': 0.5}, 'warlord': {'x': 0.7}, 'conqueror': {'x': 0.7},
    'cautious': {'x': 1.4}, 'miser': {'x': 1.8}, 'paranoid': {'x': 1.3}, 'builder': {'x': 1.3},
}
W_ERA = {     # reigns world eras (dlva6_era counter or the accessor)
    'crusade': {'shock': 1.2, 'siege': 1.1}, 'jihad': {'field': 1.2}, 'steppe': {'raid': 1.3, 'missile': 1.2},
    'iron': {'field': 1.2, 'siege': 1.2}, 'kings': {'field': 1.1, 'shock': 1.1}, 'peace': {'defence': 1.2, 'levy': 1.1},
    'fear': {'defence': 1.3, 'relief': 1.2}, 'sea': {'naval': 1.3}, 'treachery': {'raid': 1.2, 'relief': 1.1},
}
W_PLAY = {    # the 13 PLAYSTYLES tags, from Builds and Units' suggested weights (TEMPLATES.md)
    'heavy_shock': {'shock': 1.4, 'field': 1.1},
    'missile_line': {'missile': 1.3, 'field': 1.2, 'defence': 1.1},
    'horse_archer_mix': {'raid': 1.3, 'field': 1.2, 'missile': 1.2},
    'horde': {'raid': 1.5, 'shock': 1.2, 'siege': 0.7},
    'infantry_wall': {'defence': 1.3, 'field': 1.2},
    'heavy_infantry': {'field': 1.3, 'siege': 1.1},
    'skirmish': {'raid': 1.3, 'missile': 1.2, 'relief': 1.1},
    'raider_cavalry': {'raid': 1.5, 'relief': 1.2},
    'gunpowder': {'missile': 1.3, 'siege': 1.2},
    'levy_host': {'levy': 1.4, 'defence': 1.2},
    'elite_core': {'shock': 1.3, 'field': 1.2, 'levy': 0.7},
    'naval': {'naval': 1.5},
    'siege_train': {'siege': 1.4},
}
SETTINGS = {
    'enabled': True, 'dry_run': True,            # first install logs only
    'stick_turns': 8, 'quick_weight': 0.6, 'current_era_bonus': 1.25, 'old_era_factor': 0.5, 'min_gap': 0.05,
    'max_queue_faction': 2, 'max_queue_depth': 2, 'levy_below': 8, 'raid_chance': 0.12, 'raid_cap': 0.2,
    'reserve_frac': 0.35, 'reserve_floor': 800, 'naval_reserve_mult': 1.5, 'bias_strength': 0.5,
    # v2 (12-09)
    'floor_frac': 0.4,      # the fixed floor never takes more than this share of the turn-start treasury
    'spend_frac': 0.25,     # spend cap per faction-turn, share of the turn-start treasury
    'log_every': 5,         # skip reason logged at most once per faction per this many turns
    # v3 (12-09)
    'min_mix': 0.1,         # floor on the castle/city cover factor
    'start_bonus': 1.5,     # start templates (*_start_<type>) before start_until
    'start_until': 1200,
}
STYPES = ['either', 'castle', 'city']
FEAS_BEFORE = 1230          # templates starting before this year are weighted by what the 1180 start can recruit
FEAS_MIN = 0.35             # weight factor for a template none of whose land roles can be recruited by turn FEAS_TURNS
FEAS_TURNS = 6


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def edu_owners(path):
    own, cur = {}, None
    for line in Path(path).read_bytes().decode('latin-1').splitlines():
        s = line.split(';')[0].strip()
        if s.startswith('type ') or s.startswith('type\t'):
            cur = s.split(None, 1)[1].strip()
            own[cur] = set()
        elif cur and s.startswith('ownership'):
            own[cur] = {x.strip() for x in s.split(None, 1)[1].split(',') if x.strip()}
    return own


def cultures(path):
    out, cur = {}, None
    for line in Path(path).read_bytes().decode('latin-1').splitlines():
        w = line.split(';')[0].split()
        if len(w) >= 2 and w[0] == 'faction':
            cur = w[1].strip(',')
        elif len(w) >= 2 and w[0] == 'culture' and cur:
            out[cur] = w[1]
    return out


def reigns_data(path):
    L = Path(path).read_text(encoding='utf-8').splitlines()
    i = next(i for i, l in enumerate(L) if l.startswith('local DATA = {'))
    e = next(j for j in range(i, len(L)) if L[j] == '}')
    return json.loads('{' + '\n'.join(L[i + 1:e + 1]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--templates', type=Path, required=True)
    ap.add_argument('--playstyles', type=Path)
    ap.add_argument('--edu', type=Path, default=PARITY_EDU)
    ap.add_argument('--sm-factions', type=Path, default=MOD / 'data/descr_sm_factions.txt')
    ap.add_argument('--reigns', type=Path, default=GAME / 'script/modules/dlva_ai_reigns.nut')
    ap.add_argument('--mod-data', type=Path, default=MOD / 'data', help='descr_strat, EDB, descr_regions for start feasibility')
    ap.add_argument('--output', type=Path, required=True)
    a = ap.parse_args()
    own = edu_owners(a.edu)
    cult = cultures(a.sm_factions)
    rd = reigns_data(a.reigns)
    raw = json.loads(a.templates.read_text(encoding='utf-8'))
    sys.path.insert(0, str(HERE))
    from feasibility import start_recruitable
    start = start_recruitable(a.mod_data)
    utype = {}                                      # EDU category/class/attributes, for roles of units not in templates
    cur_t = None
    for line in a.edu.read_bytes().decode('latin-1').splitlines():
        s = line.split(';')[0].strip()
        w = s.split(None, 1)
        if not w:
            continue
        if w[0] == 'type' and len(w) > 1:
            cur_t = w[1].strip(); utype[cur_t] = {}
        elif cur_t and w[0] in ('category', 'class', 'attributes') and len(w) > 1:
            utype[cur_t][w[0]] = w[1].strip()
    tmpl_role = {}
    for f0, tps0 in raw.items():
        if f0.startswith('_') or f0 in META:
            continue
        for tp0 in tps0:
            for u0 in tp0.get('units', []):
                tmpl_role.setdefault(u0.get('type'), u0.get('role'))

    def role_of(n):                                 # as the module's role_of_type
        if n in tmpl_role:
            return tmpl_role[n]
        e = utype.get(n, {})
        c, k, at = e.get('category', ''), e.get('class', ''), e.get('attributes', '')
        if 'general_unit' in at: return 'general'
        if c == 'siege': return 'siege'
        if c == 'ship': return 'naval'
        if c in ('non_combatant', ''): return None
        if 'gunpowder_unit' in at: return 'gunpowder'
        if c == 'cavalry':
            return 'missile_cav' if k in ('missile', 'skirmish') else ('light_cav' if k == 'light' else 'shock_cav')
        return 'missile_inf' if k in ('missile', 'skirmish') else ('spear' if k == 'spearmen' else 'melee_inf')
    feas_roles = {f0: {role_of(u0) for u0, t0 in got.items() if t0 <= FEAS_TURNS} for f0, got in start.items()}
    feas_report = {}
    if raw.get('schema_version') != 1:
        raise SystemExit('schema_version %r (this builder reads 1)' % raw.get('schema_version'))
    eras = raw['eras']
    purposes = raw['purposes']
    tags = list(raw.get('playstyle_tags') or [])
    src = {k: v for k, v in raw.items() if not k.startswith('_') and k not in META}
    play = {}
    if a.playstyles and a.playstyles.exists():
        with a.playstyles.open(encoding='utf-8-sig') as fh:
            for row in csv.DictReader(fh):
                play[row['faction'].strip()] = ((row.get('tag') or '').strip() or None, (row.get('secondary_tag') or '').strip() or None)
    problems, notes = [], []
    for tg in tags:
        if tg not in W_PLAY:
            notes.append('playstyle tag %s has no weights (neutral)' % tg)
    units, uidx = [], {}

    def ui(n):
        if n not in uidx:
            uidx[n] = len(units); units.append(n)
        return uidx[n]

    def owned(t, f):
        o = own.get(t, set())
        return f in o or cult.get(f) in o

    factions, counts = {}, {'core': 0, 'quick': 0, 'naval': 0}
    counts_st = collections.Counter()
    for f, tps in sorted(src.items()):
        if f not in rd['factions']:
            problems.append('%s is not in the reigns DATA' % f)
            continue
        rows = []
        for tp in tps:
            tid, kind, era, purpose = tp.get('id'), tp.get('kind'), tp.get('era') or {}, tp.get('purpose')
            if kind not in KINDS:
                problems.append('%s/%s: kind %r' % (f, tid, kind)); continue
            if purpose not in purposes:
                problems.append('%s/%s: purpose %r not in the file\'s purposes' % (f, tid, purpose)); continue
            try:
                y0, y1 = int(era['from']), int(era['to'])
            except Exception:
                problems.append('%s/%s: era %r' % (f, tid, era)); continue
            w = float(tp.get('weight', 1.0))
            slots = []
            for u in tp.get('units', []):
                t, role = u.get('type'), u.get('role')
                if t not in own:
                    problems.append('%s/%s: %s is not an EDU type' % (f, tid, t)); continue
                if not owned(t, f):
                    problems.append('%s/%s: %s is not owned by %s or culture %s' % (f, tid, t, f, cult.get(f))); continue
                if role not in ROLES:
                    problems.append('%s/%s: %s role %r' % (f, tid, t, role)); continue
                if (role == 'naval') != (kind == 'naval'):
                    notes.append('%s/%s: %s role %s in a %s template' % (f, tid, t, role, kind))
                fb = []
                for x in u.get('fallback') or []:
                    if x in own and owned(x, f):
                        fb.append(ui(x))
                    else:
                        notes.append('%s/%s: fallback %s dropped (not an EDU type %s owns)' % (f, tid, x, f))
                c = int(u.get('count', 1))
                if c < 1:
                    problems.append('%s/%s: %s count %r' % (f, tid, t, u.get('count'))); continue
                slots.append([ui(t), c, ROLES.index(role), fb])
            if not slots:
                problems.append('%s/%s: no units' % (f, tid)); continue
            if kind == 'core' and y0 < FEAS_BEFORE:
                land = collections.Counter()
                for sl in slots:
                    if ROLES[sl[2]] not in ('general', 'naval'):
                        land[ROLES[sl[2]]] += sl[1]
                tot = sum(land.values())
                if tot:
                    share = sum(c for r, c in land.items() if r in feas_roles.get(f, set())) / tot
                    w = w * (FEAS_MIN + (1 - FEAS_MIN) * share)
                    feas_report.setdefault(f, {})[tid] = round(share, 2)
            st = tp.get('settlement_type') or 'either'
            if st not in STYPES:
                problems.append('%s/%s: settlement_type %r' % (f, tid, st)); continue
            cov = tp.get('settlement_cover') or {}
            cc = float(cov.get('castle', 0.0 if st == 'city' else 1.0))
            cy = float(cov.get('city', 0.0 if st == 'castle' else 1.0))
            counts_st[st] += 1
            rows.append([tid, KINDS.index(kind), y0, y1, purposes.index(purpose), round(w, 3), slots,
                         [STYPES.index(st), round(cc, 3), round(cy, 3), 1 if '_start_' in str(tid) else 0]])
            counts[kind] += 1
        if not any(r[1] == 0 for r in rows):
            notes.append('%s has no core template' % f)
        p1, p2 = play.get(f, (None, None))
        factions[f] = {'type': rd['factions'][f]['type'], 'play': p1, 'play2': p2, 't': rows}
    missing_f = sorted(set(rd['factions']) - set(factions))
    if missing_f:
        notes.append('%d reigns factions have no templates: %s' % (len(missing_f), ', '.join(missing_f)))
    if problems:
        raise SystemExit('%d problems:\n%s' % (len(problems), '\n'.join(problems[:60])))
    lv_types = {}
    chain = None
    for line in (a.mod_data / 'export_descr_buildings.txt').read_bytes().decode('latin-1').splitlines():
        s = line.split(';')[0].strip()
        if s.startswith('building '):
            chain = s.split()[1]; continue
        w0 = s.split()
        if chain and len(w0) > 1 and ('city' in w0[1:3] or 'castle' in w0[1:3]) and 'requires' in s:
            cur_lv = set(x for x in w0[1:3] if x in ('city', 'castle')); continue
        if s.startswith('recruit_pool') and chain:
            nm0 = s.split('"')[1]
            lv_types.setdefault(nm0, set()).update(cur_lv)
    castle_only = sorted(uidx[n] for n in units if lv_types.get(n) == {'castle'})
    data = {'castle_only': castle_only, 'settings': SETTINGS, 'units': units, 'roles': ROLES, 'kinds': KINDS, 'purposes': purposes, 'eras': eras,
            'factions': factions, 'type_groups': rd['type_groups'], 'world_eras': [e['key'] for e in rd['eras']],
            'w_group': W_GROUP, 'w_temp': W_TEMP, 'w_temp_reserve': W_TEMP_RESERVE, 'w_era': W_ERA, 'w_play': W_PLAY}
    body = json.dumps(data, ensure_ascii=False, separators=(',', ':'), sort_keys=True)
    body = body.replace('],[', '],\n[')      # line breaks so editors and the engine's error lines stay usable
    nut = (HERE / 'dlva_ai_armies_template.nut').read_text(encoding='utf-8').replace('@@DATA@@', body)
    a.output.mkdir(parents=True, exist_ok=True)
    out = a.output / 'dlva_ai_armies.nut'
    out.write_bytes(nut.encode('utf-8'))
    receipt = {'inputs': {'templates': [str(a.templates), sha(a.templates)], 'edu': [str(a.edu), sha(a.edu)],
                          'sm_factions': [str(a.sm_factions), sha(a.sm_factions)], 'reigns': [str(a.reigns), sha(a.reigns)],
                          'playstyles': [str(a.playstyles), sha(a.playstyles)] if a.playstyles and a.playstyles.exists() else None},
               'output': sha(out), 'bytes': out.stat().st_size, 'factions': len(factions), 'templates': counts,
               'units_required': units, 'notes': notes, 'mod_data': str(a.mod_data),
               'edb': sha(a.mod_data / 'export_descr_buildings.txt'), 'settlement_types': dict(counts_st),
               'castle_only_units': [units[i] for i in castle_only],
               'start_feasibility': {'before': FEAS_BEFORE, 'min': FEAS_MIN, 'turns': FEAS_TURNS,
                                     'factions_without_start_data': sorted(set(factions) - set(start)),
                                     'core_share_by_template': feas_report}}
    (a.output / 'RECEIPT.json').write_text(json.dumps(receipt, indent=1) + '\n', encoding='utf-8')
    print(json.dumps({k: receipt[k] for k in ('output', 'bytes', 'factions', 'templates', 'settlement_types')} |
                     {'castle_only_units': len(castle_only)} |
                     {'units_required': len(units), 'notes': len(notes), 'first_notes': notes[:12]}, indent=1))


if __name__ == '__main__':
    main()

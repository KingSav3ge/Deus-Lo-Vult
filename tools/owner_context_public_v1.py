"""Public repository ownership-context proof. Never applies a component.

Exact25 owner readset plus four protected-main witnesses. No consumer,
manifest, native, historical, quality or recruitment approval is emitted.
"""
import argparse
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_EPOCH = 'standard_1180_v2_three_owner_mail_prague_tunis622_kairouan620_context_v1'
NATIVE_EPOCH = 'standard_1180_v2'
SCENE = 'data/world/maps/campaign/imperial_campaign/descr_strat.txt'
CW = 'RUNTIME-REGION-CROSSWALK.json'
CONTRACT_SHA = 'bc769f8a7c16bbdb3de485375bffb42bb26a3369adaed1360aa0223e0ae6f6a0'
SITES = (
    (620, 'Kairouan_Province', 'Asad', (2556, 851)),
    (622, 'Tunis_Province', 'Asbat', (2550, 871)),
)


def need(ok, message):
    if not ok:
        raise ValueError(message)


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def unique_json(raw):
    def pairs(items):
        out = {}
        for k, v in items:
            need(k not in out, 'duplicate JSON key: ' + k)
            out[k] = v
        return out
    return json.loads(raw, object_pairs_hook=pairs)


def contract():
    b = (ROOT / 'validation/current-source36/owner-context-public-v1/INPUTS.json').read_bytes()
    need(pin(b)['sha256'] == CONTRACT_SHA, 'contract pin mismatch')
    return unique_json(b)


def references():
    # All code and report bodies below were already published in the pinned baseline.
    c = contract()
    for row in c['references'].values():
        need(pin((ROOT / row['path']).read_bytes()) == row['pin'], 'published predecessor reference changed')
    row = c['references']['prior-prague_context.py']
    spec = importlib.util.spec_from_file_location('public_owner_frozen_prague', ROOT / row['path'])
    prior = importlib.util.module_from_spec(spec); spec.loader.exec_module(prior)
    old = unique_json((ROOT / c['references']['prior-PRAGUE-CONTEXT.json']['path']).read_bytes())
    return prior, old


def exact_inputs(data, expected, label):
    need(set(data) == set(expected) and len(data) == 25, label + ': exact25 readset required')
    for n, p in expected.items():
        need(type(data[n]) is bytes and pin(data[n]) == p, label + ': mixed or changed input: ' + n)


def verify_field_projection(edu, descriptors, catalogue, published):
    """Reparse the source fields exposed by the published report, without an external parser.

    Header byte ranges are kept verbatim. Only declared field values are projected;
    no historical, recruitment, rendering or engine interpretation is introduced.
    """
    def live(line):
        quoted=False
        for offset,char in enumerate(line):
            if char=='"':quoted=not quoted
            elif char==';' and not quoted:return line[:offset]
        return line
    def blocks(raw, keyword):
        lines=raw.decode('latin1').splitlines(keepends=True);heads=[]
        for at,line in enumerate(lines):
            fields=live(line).split(None,1)
            if len(fields)==2 and fields[0]==keyword:heads.append((at,fields[1].strip()))
        need(heads,'no source records')
        result={}
        for index,(start,name) in enumerate(heads):
            need(name not in result,'duplicate source record')
            stop=heads[index+1][0] if index+1<len(heads)else len(lines)
            result[name]=''.join(lines[start:stop]).encode('latin1')
        return result
    def fields(raw):
        rows={}
        for line in raw.decode('latin1').splitlines():
            tokens=live(line).split(None,1)
            if len(tokens)==2:rows.setdefault(tokens[0],[]).append(tokens[1].strip())
        return rows
    def single(rows,name,optional=False):
        values=rows.get(name,[])
        need(len(values)==1 or (optional and not values),'missing/duplicate source field: '+name)
        return values[0] if values else ''
    def members(value,unique=True):
        values=[x.strip()for x in value.split(',')if x.strip()]
        need(not unique or len(values)==len(set(values)),'duplicate source membership')
        return values
    definitions={}
    for name,body in blocks(edu,'type').items():
        values=fields(body);category=single(values,'category');attrs=members(single(values,'attributes',True),False)
        need(category in {'infantry','cavalry','siege','ship'},'unknown source category')
        era={}
        for row in values.get('era',[]):
            tokens=row.split(None,1);need(len(tokens)==2 and tokens[0]in{'0','1','2'}and tokens[0]not in era,'unknown/duplicate source era')
            era[tokens[0]]=members(tokens[1])
        group=({'ship':'ships','siege':'siege_and_other'}.get(category)or
               ('bodyguard_units'if 'general_unit'in attrs else 'mercenary_land_units'if 'mercenary_unit'in attrs else 'ordinary_regular_land_units'))
        definitions[name]={'definition_pin':pin(body),'category':category,'unit_class':single(values,'class'),
            'attributes':attrs,'definition_group':group,'ownership':members(single(values,'ownership')),'era':era,
            'stat_mental':single(values,'stat_mental'),'stat_cost':single(values,'stat_cost'),
            'soldier':single(values,'soldier'),'dictionary':single(values,'dictionary'),
            'period_suitability':'NOT_ASSESSED','art_provider_and_native_suitability':'NOT_ASSESSED'}
    need(len(definitions)==504 and definitions==published['units'],'source definition projection differs')
    contexts={}
    for header,body in blocks(descriptors,'faction').items():
        actor=header.split(',',1)[0].strip();need(actor not in contexts,'duplicate descriptor actor')
        values=fields(body);contexts[actor]={k:single(values,k)for k in ('culture','religion')}
    pairs={row['legacy_native_id']:row['native_id']for row in catalogue['factions']}
    need(len(pairs)==len(catalogue['factions'])==len(set(pairs.values()))==93,'typed actor mapping collision')
    need({a:b for a,b in pairs.items()if a!=b}==catalogue['mapping'],'typed catalogue map differs')
    need(set(contexts)==set(pairs.values())and contexts==published['actor_contexts'],'source actor projection differs')
    return definitions,contexts


def protect_main(data):
    expected = contract()['protected_main']
    need(set(data) == set(expected), 'exact four protected-main witnesses required')
    for n, p in expected.items():
        need(type(data[n]) is bytes and pin(data[n]) == p, 'protected main input changed: ' + n)


def header(name, xy):
    return ('character\tsub_faction almohads, ' + name + ', general, male, age 20, x ' +
            str(xy[0]) + ', y ' + str(xy[1]) + '\n').encode()


def transfer_proof(before, after, cw_before, cw_after, prior):
    """Semantic conservation independent of producer spans or its accounting."""
    old, new = prior.scene_snapshot(before), prior.scene_snapshot(after)
    need(len(before) == len(after), 'scene length changed')
    need(list(old['factions']) == list(new['factions']) and len(new['factions']) == 93, 'faction set/order drift')
    need(set(old['sites']) == set(new['sites']) and len(new['sites']) == 1613, 'settlement set drift')
    need(len(old['forces']) == len(new['forces']) == 1616, 'actor count drift')
    need(len(old['units']) == len(new['units']) == 1628, 'unit count drift')
    need(old['treasuries'] == new['treasuries'], 'treasury bytes/order drift')
    normalized = {'before': dict(old['factions']), 'after': dict(new['factions'])}
    moved_old, moved_new, transfers = [], [], []
    for site_id, region, name, xy in SITES:
        a, b = old['sites'][region], new['sites'][region]
        need(a['owner'] == 'independents' and b['owner'] == 'almohads', 'wrong settlement transfer owner')
        need(a['raw'] == b['raw'], 'settlement body changed')
        need((b['kind'], b['level'], b['core_chain'], b['core_level'], b['population']) ==
             ('city', 'village', 'core_building', 'wooden_pallisade', 400), 'settlement tier/population drift')
        h = header(name, xy)
        old_key, new_key = ('independents', h), ('almohads', h)
        need(old_key in old['forces'] and new_key in new['forces'], 'exact typed actor transfer missing')
        need(new_key not in old['forces'] and old_key not in new['forces'], 'partial/duplicate actor transfer')
        f, g = old['forces'][old_key], new['forces'][new_key]
        need(f['raw'] == g['raw'] and f['xy'] == g['xy'] == list(xy), 'actor body/coordinate drift')
        need(len(g['units']) == 1 and g['units'][0]['unit'] == 'ME Peasants' and
             (g['units'][0]['experience'], g['units'][0]['armour'], g['units'][0]['weapon_lvl']) == (0, 0, 0),
             'retained ordinary company changed')
        town = a['raw'] + b'\n\n'
        for stage, owner in [('before', 'independents'), ('after', 'almohads')]:
            for raw in (town, f['raw']):
                block = normalized[stage][owner]
                need(block.count(raw) == 1, 'ambiguous record envelope')
                normalized[stage][owner] = block.replace(raw, b'', 1)
        moved_old.append(old_key); moved_new.append(new_key)
        transfers.append({'site_id': site_id, 'region': region,
                          'from_actor': {'type': 'native_faction', 'epoch': NATIVE_EPOCH, 'value': 'independents'},
                          'to_actor': {'type': 'native_faction', 'epoch': NATIVE_EPOCH, 'value': 'almohads'},
                          'commander_header': h.decode().rstrip('\n'), 'commander_header_pin': pin(h),
                          'actor_body_pin': pin(f['raw']), 'town_body_pin': pin(a['raw']),
                          'coordinates': list(xy), 'unit': 'ME Peasants',
                          'historical_person_or_actor_identity_admitted': False})
    need(normalized['before'] == normalized['after'], 'bytes changed outside four moved records')
    need([k for k in old['forces'] if k not in moved_old] ==
         [k for k in new['forces'] if k not in moved_new], 'other actor order/owner drift')
    for k in old['forces']:
        if k not in moved_old:
            need(k in new['forces'] and old['forces'][k]['raw'] == new['forces'][k]['raw'], 'other actor body drift')
    for region, a in old['sites'].items():
        b = new['sites'][region]
        need(a['raw'] == b['raw'], 'some settlement body drift')
        if region not in {s[1] for s in SITES}:
            need(a['owner'] == b['owner'], 'other settlement owner drift')
    need(new['sites'][SITES[0][1]]['start'] < new['sites'][SITES[1][1]]['start'], 'town insertion order drift')
    need(new['forces'][moved_new[0]]['start'] < new['forces'][moved_new[1]]['start'], 'actor insertion order drift')
    # Every CW row and field is compared, including all port coordinates.
    oldcw, newcw = unique_json(cw_before), unique_json(cw_after)
    need(type(oldcw) is list and type(newcw) is list and len(oldcw) == len(newcw) == 1879, 'CW shape/count drift')
    need(len({r['index'] for r in oldcw}) == 1879, 'duplicate CW site ID')
    changed = []
    for a, b in zip(oldcw, newcw):
        expected = dict(a)
        if a['index'] in (620, 622):
            spec = next(x for x in SITES if x[0] == a['index'])
            need(a['owner'] == '' and a['region'] == spec[1] and a['city_game_xy'] == list(spec[3]), 'CW source identity drift')
            expected['owner'] = 'almohads'; changed.append(a['index'])
        need(b == expected, 'CW non-owner field, order or widened ownership change')
    need(changed == [620, 622], 'CW exact site pair absent')
    return old, new, moved_new, transfers


def reprove_prague(before, after, crosswalk, prior, old_report):
    """In-memory inverse diagnostic; no reconstructed source is saved."""
    at = old_report['scene_transition']['four_record_append']['tier_byte_offset']
    need(before[at:at + len(prior.APPEND)] == prior.APPEND, 'Prague append boundary drift')
    tier = before[:at] + before[at + len(prior.APPEND):]
    need(pin(tier) == prior.TIER_PIN, 'Prague tier inverse pin mismatch')
    site = prior.scene_snapshot(tier)['sites']['Prague_Province']
    body = site['raw']
    need(body.count(b'level large_town') == body.count(b'type core_building wooden_wall') == 1, 'Prague tier boundary ambiguous')
    original = body.replace(b'level large_town', b'level village', 1).replace(b'type core_building wooden_wall', b'type core_building wooden_pallisade', 1)
    pre = tier[:site['start']] + original + tier[site['end']:]
    need(pin(pre) == prior.BEFORE_PIN, 'Prague original inverse pin mismatch')
    prior.tier_and_append_proof(pre, tier, before, unique_json(crosswalk))
    a, b = prior.scene_snapshot(before), prior.scene_snapshot(after)
    need(a['factions']['bohemia'] == b['factions']['bohemia'], 'Prague faction context changed')
    return {'method': 'in-memory inverse derived from actual predecessor scene, checked against original stage pins; frozen strict proof rerun',
            'pre_tier': pin(pre), 'tier_only': pin(tier), 'prague_final': pin(before),
            'successor_Bohemia_faction_byte_exact': True, 'old_other_faction_assertion_unchanged': True}


def build(before, after, protected_main):
    c = contract(); exact_inputs(before, c['before'], 'before'); exact_inputs(after, c['after'], 'after'); protect_main(protected_main)
    prior, old_report = references()
    prior.verify_inputs(old_report, prior.SOURCE_EPOCH, NATIVE_EPOCH, before)
    refusals = {}
    for label, data in [('changed_scene_only', dict(before, **{SCENE: after[SCENE]})),
                        ('changed_CW_only', dict(before, **{CW: after[CW]})), ('coupled_successor', after)]:
        try:
            prior.verify_inputs(old_report, prior.SOURCE_EPOCH, NATIVE_EPOCH, data)
        except ValueError as e:
            refusals[label] = str(e)
        else:
            raise ValueError('old API accepted changed owner context')
    old, new, moved, transfers = transfer_proof(before[SCENE], after[SCENE], before[CW], after[CW], prior)
    prague_proof = reprove_prague(before[SCENE], after[SCENE], before[CW], prior, old_report)
    # Prove the old strict preservation claim still refuses the ownership union.
    at = old_report['scene_transition']['four_record_append']['tier_byte_offset']
    tier = before[SCENE][:at] + before[SCENE][at + len(prior.APPEND):]
    site = prior.scene_snapshot(tier)['sites']['Prague_Province']
    body = site['raw'].replace(b'level large_town', b'level village', 1).replace(b'type core_building wooden_wall', b'type core_building wooden_pallisade', 1)
    pre = tier[:site['start']] + body + tier[site['end']:]
    try:
        prior.tier_and_append_proof(pre, tier, after[SCENE], unique_json(before[CW]))
    except ValueError as e:
        refusals['frozen_strict_Prague_proof_on_union'] = str(e)
    else:
        raise ValueError('frozen Prague proof silently widened')
    # Reuse already-published field semantics only by exact complete source identity.
    # The frozen reader above verified every predecessor cohort pin. No new field parser
    # or private field witness is necessary when these complete source bodies are equal.
    for path in ('data/export_descr_unit.txt', 'data/descr_sm_factions.txt',
                 'config/faction-native-standard-v2.json'):
        need(after[path] == before[path], 'published definition/context reuse body drift: ' + path)
    definitions, actor_contexts = verify_field_projection(
        after['data/export_descr_unit.txt'], after['data/descr_sm_factions.txt'],
        unique_json(after['config/faction-native-standard-v2.json']), old_report)
    need(len(definitions) == 504 and len(actor_contexts) == 93, 'published definition/context scope')
    totals = []
    for scene in (old, new):
        d = {}
        for row in scene['units']:
            nom = prior.nominal_row(row, definitions, actor_contexts[row['owner']]['culture'])
            t = d.setdefault(row['owner'], dict(companies=0, nominal_men=0, replacement_value=0, nominal_upkeep=0))
            t['companies'] += 1
            for n in ('nominal_men', 'replacement_value', 'nominal_upkeep'):
                t[n] += nom[n]
        totals.append(d)
    def aggregate(d):
        return {n: sum(v[n] for v in d.values()) for n in ('companies', 'nominal_men', 'replacement_value', 'nominal_upkeep')}
    need(aggregate(totals[0]) == aggregate(totals[1]), 'global nominal accounting drift')
    placements = []
    prague_header_sha = old_report['Prague_placements'][0]['commander_ref']['pin']['sha256']
    keys = [k for k in new['forces'] if k[0] == 'bohemia' and pin(k[1])['sha256'] == prague_header_sha] + moved
    need(len(keys) == 3, 'reviewed force set ambiguous')
    for key in keys:
        force = new['forces'][key]
        reg = 'Prague_Province' if key[0] == 'bohemia' else next(s[1] for s in SITES if list(s[3]) == force['xy'])
        for row in force['units']:
            nom = prior.nominal_row(row, definitions, actor_contexts[key[0]]['culture'])
            placements.append({'actor_ref': {'type': 'native_faction', 'epoch': NATIVE_EPOCH, 'value': key[0]},
                               'region': reg, 'unit': row['unit'], 'commander_ref': {'type': 'source_character_header', 'pin': pin(force['header']),
                               'header': force['header'].decode().rstrip('\n'), 'historical_person_admission': False},
                               'record_ref': {'type': 'source_unit_record', 'scene_sha256': pin(after[SCENE])['sha256'],
                                              'byte_offset': row['byte_offset'], **pin(row['raw'])},
                               'experience': row['experience'], 'armour': row['armour'], 'weapon_lvl': row['weapon_lvl'], **nom})
    need(len(placements) == 7, 'wrong reviewed placement count')
    return {'schema': 'dlva-public-two-transfer-owner-context/1', 'status': 'EXACT_OWNER_CONTEXT_VERIFIED_ADMISSION_HELD',
            'source_epoch': SOURCE_EPOCH, 'native_faction_epoch': NATIVE_EPOCH,
            'baseline': c['baseline'], 'baseline_tree': c['tree'], 'cohort': c['after'],
            'protected_main': c['protected_main'], 'predecessor_source_epoch': prior.SOURCE_EPOCH,
            'predecessor': c['references'], 'inputs': {'schema': c['schema'], 'repository_inputs': c['repository_inputs'], 'proof_basis': c['proof_basis']}, 'actor_contexts': actor_contexts, 'units': definitions,
            'ownership_transfers': transfers, 'placements': placements,
            'preservation': {'unchanged_owner_bodies': 23, 'settlements': 1613, 'actors': 1616, 'units': 1628,
                             'definitions': 504, 'other_actor_bodies_owners_relative_order_exact': 1614,
                             'other_settlement_owners_exact': 1611, 'all_settlement_bodies_exact': True,
                             'other_faction_blocks_exact': 91, 'all_treasury_bytes_order_exact': True,
                             'all93_typed_actor_contexts_exact': True, 'all1628_definition_ownership_joins': True,
                             'CW_rows': 1879, 'CW_nonowner_fields_and_ports_exact': True},
            'Prague_proof': prague_proof, 'old_refusals_preserved': refusals,
            'nominal_accounting': {'global_before': aggregate(totals[0]), 'global_after': aggregate(totals[1]),
                                  'faction_before': {k: totals[0][k] for k in ('almohads', 'independents')},
                                  'faction_after': {k: totals[1][k] for k in ('almohads', 'independents')},
                                  'wages_measured_engine_charge_or_native_billing': None},
            'recruitment_context': {'unchanged_EDB_pin': pin(after['data/export_descr_buildings.txt']),
                                    'prior_evidence_retained_by_exact_identity': old_report['recruitment_context'],
                                    'conditions_evaluated': False},
            'authority_limits': ['Source ownership and observed placements only; source_character_header is not a historical-person ID.',
            'Existing named Asad/Asbat actors differ from exact transferred sub_faction headers; names and ordinals are not identity.',
            'No quality, history, recruitment, period-art, engine-precedence, native, runtime, save or admission approval.',
            'Optional EDU era lists remain informational, not a campaign placement rule.',
            'Current importer and both main description bytes pinned, not reviewed for historical correctness or edited.',
            'No source49/port/namespace migration, full runtime physical provider assembly or Factions consumer is selected.']}


def read_verified_report(path, expected_pin):
    b = Path(path).read_bytes(); need(pin(b) == expected_pin, 'report pin mismatch')
    r = unique_json(b); need(r['schema'] == 'dlva-public-two-transfer-owner-context/1', 'wrong report schema')
    return r


def verify_inputs(report, source_epoch, native_faction_epoch, receiving_bytes, protected_main):
    need(source_epoch == report['source_epoch'] == SOURCE_EPOCH, 'wrong source context epoch')
    need(native_faction_epoch == report['native_faction_epoch'] == NATIVE_EPOCH, 'wrong native faction epoch')
    need(report['cohort'] == contract()['after'], 'report cohort differs from owner contract')
    exact_inputs(receiving_bytes, contract()['after'], 'receiving'); protect_main(protected_main)


def definition_query(report, *, source_epoch, native_faction_epoch, receiving_bytes, protected_main, actor_type, actor_id, unit, purpose):
    verify_inputs(report, source_epoch, native_faction_epoch, receiving_bytes, protected_main)
    need(actor_type == 'native_faction', 'actor must be typed native_faction')
    need(purpose == 'definition_ownership', 'unsupported admission or eligibility purpose')
    need(actor_id in report['actor_contexts'] and unit in report['units'], 'unknown actor or unit; no implicit aliases')
    u = report['units'][unit]; culture = report['actor_contexts'][actor_id]['culture']
    basis = ([{'type': 'native_faction', 'value': actor_id}] if actor_id in u['ownership'] else []) + ([{'type': 'native_culture', 'value': culture}] if culture in u['ownership'] else [])
    need(bool(basis), 'definition not owned by actor/culture')
    return {'source_epoch': SOURCE_EPOCH, 'actor_ref': {'type': actor_type, 'epoch': NATIVE_EPOCH, 'value': actor_id},
            'unit': unit, 'definition_pin': u['definition_pin'], 'definition_group': u['definition_group'],
            'ownership_basis': basis, 'era0_declared_in_EDU': actor_id in u['era'].get('0', []) or culture in u['era'].get('0', []),
            'era_fields_are_campaign_placement_gate': False, 'quality_history_recruitment_native_admission': False}


def placement_query(report, *, source_epoch, native_faction_epoch, receiving_bytes, protected_main, actor_type, actor_id, region, commander_header_sha256, record_offset, unit, purpose):
    verify_inputs(report, source_epoch, native_faction_epoch, receiving_bytes, protected_main)
    need(actor_type == 'native_faction', 'actor must be typed native_faction')
    need(purpose == 'source_placement', 'unsupported admission or placement eligibility purpose')
    need(type(record_offset) is int, 'record offset must be integer')
    rows = [r for r in report['placements'] if r['actor_ref']['value'] == actor_id and r['region'] == region and r['commander_ref']['pin']['sha256'] == commander_header_sha256 and r['record_ref']['byte_offset'] == record_offset and r['unit'] == unit]
    need(len(rows) == 1, 'exact reviewed source locator/context required')
    return dict(rows[0], source_epoch=SOURCE_EPOCH, observed_in_exact_source=True, placement_or_quality_history_recruitment_native_admission=False)


def load_roots(before_root, after_root, main_root):
    def read(root, n):
        p = Path(root) / n
        need(p.is_file() and not p.is_symlink(), 'missing/nonregular input: ' + str(p))
        return p.read_bytes()
    c = contract()
    return ({n: read(before_root, n) for n in c['before']}, {n: read(after_root, n) for n in c['after']},
            {n: read(main_root, n) for n in c['protected_main']})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for n in ('before-root', 'after-root', 'protected-main-root', 'output-new'):
        p.add_argument('--' + n, required=True, type=Path)
    a = p.parse_args(); r = build(*load_roots(a.before_root, a.after_root, a.protected_main_root))
    with a.output_new.open('x') as f:
        json.dump(r, f, indent=2, ensure_ascii=False); f.write('\n')
    print(json.dumps({'status': r['status'], 'source_epoch': SOURCE_EPOCH, 'report_pin': pin(a.output_new.read_bytes())}))


if __name__ == '__main__':
    main()

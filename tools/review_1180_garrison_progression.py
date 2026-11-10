"""Deterministic tier/capital policy producer and full current-source audit.

This authoring tool emits plans and explicit holds, never native placements.
"""
import hashlib
import json
import re
import types
from collections import Counter
from pathlib import Path

PARENT_SHA = '409aa268d39c58081183d6d2a5727278a46cf43122f1b6bdd9b139dfb4cfb058'
BANDS = {'BASIC': 0, 'TRAINED': 1, 'ELITE': 2}
EMPTY_SHA256 = hashlib.sha256(b'').hexdigest()
QUALITY = {
    'Peasants': 'BASIC', 'Southern Peasants': 'BASIC', 'EE Peasants': 'BASIC', 'ME Peasants': 'BASIC',
    'Native Archers': 'TRAINED', 'Nubian Archers': 'TRAINED',
    'Sudanese Javelinmen': 'TRAINED', 'Nubian Spearmen': 'TRAINED'
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def meta(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def encoded(value):
    return (json.dumps(value, indent=2) + '\n').encode()


def checked_evidence_pin(pin, *, require_content=False):
    need(type(pin) is dict and set(pin) == {'path', 'bytes', 'sha256'}
         and type(pin['path']) is str and bool(pin['path'])
         and type(pin['bytes']) is int and pin['bytes'] >= 0
         and type(pin['sha256']) is str and re.fullmatch('[0-9a-f]{64}', pin['sha256'])
         and ((pin['bytes'] == 0) == (pin['sha256'] == EMPTY_SHA256)),
         'Exact typed evidence path/pin required; zero bytes require the empty SHA256')
    need(not require_content or pin['bytes'] > 0, 'Nonempty semantic evidence content required')
    return pin


def checked_source_fingerprint(pin):
    need(type(pin) is dict and set(pin) == {'bytes', 'sha256'}
         and type(pin['bytes']) is int and pin['bytes'] > 0
         and type(pin['sha256']) is str and re.fullmatch('[0-9a-f]{64}', pin['sha256'])
         and pin['sha256'] != EMPTY_SHA256,
         'Exact positive source fingerprint required')
    return pin


def recheck_inputs(held):
    for path, buffer in held.items():
        need(path.read_bytes() == buffer, 'Source changed during audit: ' + str(path))


IDENTITY_FIELDS = {'owner', 'region', 'unit', 'definition_sha256', 'band'}


def admission_key(row):
    need(IDENTITY_FIELDS <= set(row) and all(type(row[k]) is str and row[k] for k in IDENTITY_FIELDS)
         and row['band'] in BANDS and re.fullmatch('[0-9a-f]{64}', row['definition_sha256'])
         and row['definition_sha256'] != EMPTY_SHA256,
         'Exact scoped unit/quality identity required')
    return tuple(row[k] for k in ('owner', 'region', 'unit', 'definition_sha256', 'band'))


_ADMISSION_TOKEN = object()


class ValidatedAdmissions:
    """Finite metadata receipts, not an allocation or physical/native inspection."""
    def __init__(self, token, entries, roster_rows, provenance, context):
        need(token is _ADMISSION_TOKEN, 'Use the pinned admission loader')
        self._entries = types.MappingProxyType(dict(entries))
        self._roster = encoded(roster_rows)
        self.provenance = encoded(provenance)
        self._context = encoded(context)

    def roster(self):
        return json.loads(self._roster)

    def matches(self, context):
        return type(context) is dict and context == json.loads(self._context)

    def permits(self, row, owner, region, count, definitions, sizes):
        key = admission_key({**row, 'owner': owner, 'region': region})
        approved = self._entries.get(key)
        if approved is None:
            return False
        limit, recruit, upkeep, soldiers, binding = approved
        unit = definitions[row['unit']]
        return (type(count) is int and 0 < count <= limit
                and (unit['recruit_cost'], unit['nominal_upkeep'], sizes[row['unit']]) == (recruit, upkeep, soldiers)
                and tuple(row['physical_source_binding'][k] for k in ('path', 'bytes', 'sha256')) == binding)


def load_tier_admissions(pins, scene_pin, units_pin, definitions, sizes, held):
    """Consume only explicitly configured receipt bundles and exact scoped members.

    Each bundle pins three JSON receipts: physical role, design quality and budget.
    All receipts bind this scene/EDU and are rechecked in the final source readset.
    They are reviewed metadata from Assets/Campaigns, never provider-path discovery.
    """
    checked_source_fingerprint(scene_pin)
    checked_source_fingerprint(units_pin)
    need(type(pins) is list, 'Admission bundles must be an explicit finite list')
    entries, roster, provenance, quality_by_definition = {}, [], [], {}
    def document(pin, schema, extra=()):
        checked_evidence_pin(pin, require_content=True)
        doc = json.loads(read_bound(pin, held))
        need(type(doc) is dict and set(doc) == {'schema', 'status', 'scene', 'units', 'rows'} | set(extra)
             and doc['schema'] == schema and doc['status'] == 'ACCEPTED_SOURCE_ONLY'
             and doc['scene'] == scene_pin and doc['units'] == units_pin and type(doc['rows']) is list,
             'Admission receipt schema, status or source context differs')
        return doc
    for pin in pins:
        bundle = document(pin, 'dlva-tier-roster-admission/1', ('physical', 'quality', 'budget'))
        physical = document(bundle['physical'], 'dlva-tier-physical-role-admission/1')
        quality = document(bundle['quality'], 'dlva-tier-quality-admission/1')
        budget = document(bundle['budget'], 'dlva-tier-budget-admission/1')
        roles, budgets, bands = {}, {}, {}
        for row in physical['rows']:
            need(type(row) is dict and set(row) == IDENTITY_FIELDS | {'physical_source_accepted', 'dependency_manifest', 'readback_receipt'}
                 and row['physical_source_accepted'] is True, 'Explicit physical role acceptance required')
            for name in ('dependency_manifest', 'readback_receipt'):
                value = row[name]
                need(type(value) is dict and set(value) == {'bytes', 'sha256'}
                     and type(value['bytes']) is int and value['bytes'] > 0
                     and type(value['sha256']) is str and re.fullmatch('[0-9a-f]{64}', value['sha256'])
                     and value['sha256'] != EMPTY_SHA256,
                     'Physical role must retain exact dependency/readback receipt pins')
            key = admission_key(row)
            need(key not in roles, 'Duplicate physical role scope')
            roles[key] = row
        for row in quality['rows']:
            need(type(row) is dict and set(row) == {'unit', 'definition_sha256', 'band', 'decision_locator', 'variant_of'}
                 and type(row['unit']) is str and type(row['definition_sha256']) is str
                 and re.fullmatch('[0-9a-f]{64}', row['definition_sha256'])
                 and type(row['decision_locator']) is str and bool(row['decision_locator'])
                 and (row['variant_of'] is None or type(row['variant_of']) is str and bool(row['variant_of']))
                 and row['band'] in BANDS, 'Receipt-bound design quality decision required')
            key = (row['unit'], row['definition_sha256'])
            need(key not in bands and row['unit'] in definitions
                 and definitions[row['unit']]['sha256'] == row['definition_sha256'], 'Duplicate or stale quality definition')
            need(row['unit'] not in QUALITY or row['band'] == QUALITY[row['unit']], 'Known unit cannot be relabelled')
            need(key not in quality_by_definition or quality_by_definition[key] == row['band'], 'Conflicting variant quality receipts')
            bands[key] = row['band']; quality_by_definition[key] = row['band']
        for row in budget['rows']:
            need(type(row) is dict and set(row) == IDENTITY_FIELDS | {'max_companies', 'recruit_per_company', 'upkeep_per_company',
                 'nominal_soldiers', 'replacement_total_not_debited', 'nominal_upkeep_total'}, 'Exact scoped budget fields required')
            key = admission_key(row); unit = definitions.get(row['unit'])
            need(key not in budgets and unit is not None and row['unit'] in sizes and type(row['max_companies']) is int and row['max_companies'] > 0,
                 'Duplicate or invalid budget scope')
            need(all(type(row[k]) is int and row[k] >= 0 for k in ('recruit_per_company', 'upkeep_per_company',
                 'nominal_soldiers', 'replacement_total_not_debited', 'nominal_upkeep_total'))
                 and (row['recruit_per_company'], row['upkeep_per_company'], row['nominal_soldiers']) ==
                     (unit['recruit_cost'], unit['nominal_upkeep'], sizes[row['unit']])
                 and row['replacement_total_not_debited'] == row['max_companies'] * unit['recruit_cost']
                 and row['nominal_upkeep_total'] == row['max_companies'] * unit['nominal_upkeep'],
                 'Budget price, size or total drift; no discounts or generic override')
            budgets[key] = row
        requested = set()
        for row in bundle['rows']:
            need(type(row) is dict and set(row) == IDENTITY_FIELDS, 'Exact roster membership required')
            key = admission_key(row); name = row['unit']; unit = definitions.get(name)
            need(key not in requested and key not in entries and key in roles and key in budgets
                 and bands.get((name, row['definition_sha256'])) == row['band'], 'Unapproved, duplicate or conflicting roster scope')
            need(unit is not None and unit['sha256'] == row['definition_sha256'] and row['owner'] in unit['ownership']
                 and unit['category'] == 'infantry' and not {'general_unit', 'mercenary_unit', 'gunpowder_unit', 'gunmen'} & set(unit['attributes']),
                 'Admitted roster definition/owner/ordinary-foot eligibility differs')
            b = budgets[key]
            entries[key] = (b['max_companies'], b['recruit_per_company'], b['upkeep_per_company'], b['nominal_soldiers'],
                            tuple(bundle['physical'][k] for k in ('path', 'bytes', 'sha256')))
            roster.append({'owner': row['owner'], 'regions': [row['region']], 'unit': name, 'band': row['band'],
                           'definition_sha256': row['definition_sha256'], 'suitability': 'EXACT_EXISTING_LOCAL_SOURCE_ROLE',
                           'physical_source_binding': bundle['physical'], 'historical_local_uniform_claim': False})
            requested.add(key)
        need(requested == set(roles) == set(budgets)
             and {(k[2], k[3]) for k in requested} == set(bands), 'Receipt scopes differ or contain unrequested members')
        provenance.append({'bundle': pin, 'physical': bundle['physical'], 'quality': bundle['quality'], 'budget': bundle['budget']})
    return ValidatedAdmissions(_ADMISSION_TOKEN, entries, roster, provenance, {'scene': scene_pin, 'units': units_pin})


def preserve_original_characters(original, current, *, allow_reviewed_appends=False):
    """Preserve exact native state and full unit lines, including upgrades.

    Only empty lines and comment separators between records are ignored. New
    records/units need the caller's explicit reviewed-parent append authorization.
    """
    need(type(allow_reviewed_appends) is bool, 'Explicit reviewed append authorization must be boolean')
    def inventory(scene):
        result = {}; faction_matches = list(re.finditer(rb'(?m)^faction[ \t]+(\w+),', scene))
        for i, faction in enumerate(faction_matches):
            part = scene[faction.start():faction_matches[i + 1].start() if i + 1 < len(faction_matches) else len(scene)]
            chars = list(re.finditer(rb'(?m)^character[ \t]+[^\r\n]+', part))
            for k, char in enumerate(chars):
                block = part[char.start():chars[k + 1].start() if k + 1 < len(chars) else len(part)]
                boundary = re.search(rb'(?m)^(?:script[ \t]*\r?$|character_record[ \t]|relative[ \t]|settlement(?:[ \t]|\r?$)|diplomacy(?:[ \t]|\r?$))', block)
                if boundary:
                    block = block[:boundary.start()]
                header = char.group(); key = (faction[1], header)
                need(key not in result, 'Duplicate/ambiguous original character identity')
                lines = block.splitlines(keepends=True)
                unit_lines = Counter(line for line in lines if re.match(rb'^unit[ \t]', line))
                tokens = tuple(line for line in lines if line.strip() and not line.lstrip().startswith(b';'))
                state = tuple(line for line in tokens if not re.match(rb'^unit[ \t]', line))
                if unit_lines:
                    army = [i for i, line in enumerate(tokens) if line.strip() == b'army']
                    need(len(army) == 1 and all(i > army[0] for i, line in enumerate(tokens) if re.match(rb'^unit[ \t]', line)),
                         'Complete unit records require their one native army frame')
                result[key] = (state, unit_lines, tokens)
        return result
    before, after = inventory(original), inventory(current)
    for key, (state, units, tokens) in before.items():
        need(key in after and after[key][0] == state, 'Original character identity/state changed or moved')
        need(not units - after[key][1], 'Original complete unit record changed, removed or moved')
        need(after[key][2][:len(tokens)] == tokens, 'Original native record order/framing changed')
        need(allow_reviewed_appends or after[key][1] == units, 'Unreviewed unit append to original army')
    need(allow_reviewed_appends or set(before) == set(after), 'Unreviewed appended character')
    def families(scene):
        result = Counter(); owner = None
        for line in scene.splitlines(keepends=True):
            faction = re.match(rb'^faction[ \t]+(\w+),', line)
            if faction:
                owner = faction[1]
            if re.match(rb'^(?:character_record|relative)[ \t]', line):
                result[(owner, line)] += 1
        return result
    old_families, new_families = families(original), families(current)
    need(old_families == new_families, 'Family records and relations must remain exactly unchanged by garrison work')
    return {'original_characters': len(before), 'original_unit_records': sum(sum(v[1].values()) for v in before.values()),
            'exact_character_state_and_unit_lines_preserved': True,
            'reviewed_parent_append_authorization': allow_reviewed_appends}


def target(policy, site, capital):
    need(site.get('kind') in {'city', 'castle'} and site.get('level') in policy[site['kind']], 'Missing or unsupported settlement class/level')
    need(capital is None or type(capital) is bool, 'Capital status must be true, false or unknown')
    buildings = site.get('buildings')
    need(isinstance(buildings, list), 'Building-class evidence required')
    city_core = any(x.startswith('core_building ') for x in buildings)
    castle_core = any(x.startswith('core_castle_building ') for x in buildings)
    need(not (city_core and castle_core) and not (site['kind'] == 'city' and castle_core) and not (site['kind'] == 'castle' and city_core), 'Contradictory settlement/core class')
    rule = policy[site['kind']][site['level']]
    need(all(x in BANDS for x in rule['slots'] + rule['capital_extra']), 'Unknown quality band')
    slots = rule['slots'] + (rule['capital_extra'] if capital else [])
    if site['kind'] == 'city' and rule['tier'] == 1:
        need(policy['basic_only_level_one_city_includes_capitals'] is True and set(slots) == {'BASIC'}, 'Level-one city basic-only rule overrides capital quality')
    return {'tier': rule['tier'], 'slots': slots, 'capital': capital,
            'capital_authority_hold': capital is None, 'lower_bound_only': capital is None,
            'quality_ceiling': max(slots, key=BANDS.get)}


def capital_map(document, scene_pin, sites, held=None):
    checked_source_fingerprint(scene_pin)
    need(document['schema'] == 'dlva-explicit-capital-authority/1' and document['scene'] == scene_pin, 'Capital authority must bind this exact scene')
    owners = {s['owner'] for s in sites.values()}
    assigned = {}
    for row in document['assignments']:
        owner, region = row['owner'], row['region']
        need(owner in owners and owner not in assigned and region in sites and sites[region]['owner'] == owner, 'Duplicate, foreign or missing capital assignment')
        need(row['authority'] in {'accepted_campaign_metadata', 'pinned_native_observation'} and row.get('locator') and {'path', 'bytes', 'sha256'} <= set(row['evidence']), 'Explicit accepted capital evidence required')
        need(type(held) is dict, 'Capital evidence requires the shared held-input readset')
        checked_evidence_pin(row['evidence'], require_content=True)
        read_bound(row['evidence'], held)
        assigned[owner] = region
    return {region: (assigned[site['owner']] == region if site['owner'] in assigned else None) for region, site in sites.items()}


def choose(unit_band, owner, region, roster, definitions, admissions=None, sizes=None):
    need(unit_band in BANDS, 'Unknown requested band')
    choices = []
    for row in roster:
        if row['owner'] != owner or region not in row['regions'] or row['band'] != unit_band:
            continue
        need(row['suitability'] == 'EXACT_EXISTING_LOCAL_SOURCE_ROLE' and row['historical_local_uniform_claim'] is False, 'Explicit regional source suitability required')
        need(type(row['regions']) is list and row['regions'] == [region], 'Exact one-site roster scope required')
        checked_evidence_pin(row['physical_source_binding'], require_content=True)
        name = row['unit']
        need(name in definitions, 'Roster unit missing from actual EDU')
        need((name in QUALITY and row['band'] == QUALITY[name]) or
             (name not in QUALITY and isinstance(admissions, ValidatedAdmissions) and
              type(sizes) is dict and admissions.permits(row, owner, region, 1, definitions, sizes)),
             'Quality requires the fixed decision or an exact admitted variant')
        definition = definitions[name]
        need(definition['sha256'] == row['definition_sha256'] and owner in definition['ownership'], 'Roster definition/ownership differs')
        need(definition['category'] == 'infantry' and not {'general_unit', 'mercenary_unit', 'gunpowder_unit', 'gunmen'} & set(definition['attributes']), 'Unsuitable ordinary foot unit')
        choices.append(row)
    return min(choices, key=lambda r: (definitions[r['unit']]['nominal_upkeep'], definitions[r['unit']]['recruit_cost'], r['unit'])) if choices else None


def plan_site(policy, site, capital, original, added, roster, definitions, sizes, admissions=None, source_context=None):
    need(admissions is None or isinstance(admissions, ValidatedAdmissions), 'Use validated admission receipts, not caller assertions')
    spec = target(policy, site, capital)
    # Original strength is preserved and credited by quantity only. Unknown original
    # quality is explicitly not used as proof that a trained/elite requirement is met.
    credited = min(sum(original.values()), len(spec['slots']))
    remaining = sorted(spec['slots'], key=BANDS.get)[credited:]
    unresolved_original_quality = [band for band in spec['slots'] if band != 'BASIC'] if original else []
    desired, missing, selected = Counter(), [], {}
    for band in remaining:
        choice = choose(band, site['owner'], site['region'], roster, definitions, admissions, sizes)
        if choice:
            desired[choice['unit']] += 1
            selected[choice['unit']] = choice
        else:
            missing.append(band)
    admitted_bands = {r['unit']: r['band'] for r in admissions.roster() if r['owner'] == site['owner'] and site['region'] in r['regions']} if isinstance(admissions, ValidatedAdmissions) else {}
    bands = {**admitted_bands, **QUALITY}
    violations = [{'unit': name, 'companies': count, 'band': bands.get(name, 'UNCLASSIFIED')}
                  for name, count in sorted(added.items())
                  if name not in bands or BANDS[bands[name]] > BANDS[spec['quality_ceiling']]]
    admission_hold = not isinstance(admissions, ValidatedAdmissions) or not admissions.matches(source_context) or any(
        not admissions.permits(selected[name], site['owner'], site['region'], count, definitions, sizes)
        for name, count in desired.items())
    desired_cost = {key: sum(definitions[n][field] * count for n, count in desired.items())
                    for key, field in [('replacement_value_not_debited', 'recruit_cost'), ('nominal_upkeep_not_native_charges', 'nominal_upkeep')]}
    desired_cost['nominal_EDU_soldiers_not_native_unit_scale'] = sum(sizes[n] * count for n, count in desired.items())
    return {'region': site['region'], 'owner': site['owner'], 'xy': site['xy'],
            'authored_kind': site['kind'], 'authored_level': site['level'], **spec,
            'original_companies_preserved': dict(original), 'original_company_count': sum(original.values()),
            'original_strength_quality_not_certified_by_quantity_credit': bool(original),
            'original_quantity_credit': credited,
            'unresolved_original_quality_bands': unresolved_original_quality,
            'missing_roster_bands_are_complete_quality_requirements': not bool(original),
            'quality_evidence_requests_are_not_additional_army_grants': True,
            'role_and_budget_admission_hold': admission_hold,
            'current_added_companies': dict(added), 'current_added_company_count': sum(added.values()),
            'proposed_desired_added_companies': dict(desired), 'missing_exact_roster_bands': missing,
            'added_quality_violations': violations,
            'current_added_count_matches_target': sum(added.values()) == len(remaining),
            'quantity_difference_from_current_if_all_roles_supported': len(remaining) - sum(added.values()),
            'proposed_desired_added_economy': desired_cost,
            'capital_and_original_quality_holds': spec['capital_authority_hold'] or bool(original),
            'full_tiered_garrison_qualified': not (spec['capital_authority_hold'] or original or missing or violations or admission_hold) and Counter(added) == desired,
            'native_or_historical_qualification': False}


def read_bound(pin, held):
    checked_evidence_pin(pin)
    path = Path(pin['path'])
    raw = path.read_bytes()
    need(meta(raw) == {k: pin[k] for k in ['bytes', 'sha256']}, 'Bound source drift: ' + str(path))
    need(path not in held or held[path] == raw, 'Bound input changed between reads')
    held[path] = raw
    return raw


def produce(config_path):
    held = {config_path: config_path.read_bytes()}
    cfg = json.loads(held[config_path])
    need(cfg['schema'] == 'dlva-tiered-garrison-audit-inputs/1', 'Unknown inputs schema')
    raw = {key: read_bound(pin, held) for key, pin in cfg['inputs'].items()}
    need(meta(raw['component'])['sha256'] == PARENT_SHA, 'Exact current cumulative parent required')
    component_targets = {row['path']: row for row in json.loads(raw['component'])['targets']}
    need(component_targets['data/world/maps/campaign/imperial_campaign/descr_strat.txt']['after'] == meta(raw['scene'])
         and component_targets['data/export_descr_unit.txt']['after'] == meta(raw['units']),
         'Actual scene/EDU must be the fixed component postimages')
    parent_root = Path(cfg['inputs']['manifest']['path']).parent
    manifest = json.loads(raw['manifest'])
    for name, pin in manifest['files'].items():
        read_bound({'path': str(parent_root / name), **pin}, held)
    module = types.ModuleType('verified_tier_parent')
    module.__file__ = cfg['inputs']['parent_tool']['path']
    exec(compile(raw['parent_tool'], module.__file__, 'exec'), module.__dict__)
    data = module.load_inputs(Path(cfg['inputs']['parent_config']['path']))
    held.update(data['held'])
    m, b = data['m'], data['b']
    receipt = json.loads(raw['parent_receipt'])
    need(meta(raw['scene']) == receipt['final_scene'] and meta(raw['units']) == receipt['outputs']['export_descr_unit.txt'], 'Actual parent scene/EDU binding differs')
    policy = json.loads(raw['policy'])
    definitions, blocks = m.unit_definitions(raw['units']), b.edu_blocks(raw['units'])
    sizes = {}
    for name, block in blocks.items():
        size = re.search(rb'(?m)^soldier[ \t]+[^,\r\n]+,[ \t]*(\d+)', block)
        if size:
            sizes[name] = int(size[1])
    def armies(scene):
        forces = {}
        for owner, faction in m.faction_blocks(scene).items():
            for char in m.character_records(faction['raw']):
                location = (owner, tuple(char['xy']))
                counter = forces.setdefault(location, Counter())
                for line in char['unit_records']:
                    name = re.split(r'\s+exp\s', line, 1)[0].strip()
                    need(name in definitions and name in sizes, 'Source army unit/size missing')
                    counter[name] += 1
        return forces
    preservation = preserve_original_characters(data['base'][b.SCENE], raw['scene'], allow_reviewed_appends=True)
    original, current = armies(data['base'][b.SCENE]), armies(raw['scene'])
    for location, force in original.items():
        need(not force - current.get(location, Counter()), 'Original army unit removed or moved')
    sites = {}
    for owner, faction in m.faction_blocks(raw['scene']).items():
        for row in m.settlements(faction['raw']):
            need(row['region'] not in sites, 'Duplicate settlement region')
            sites[row['region']] = {k: row[k] for k in ['region', 'kind', 'level', 'buildings']}
            sites[row['region']]['owner'] = owner
    inv = m.inventory({**data['refs'], 'scene': raw['scene'], 'units': raw['units']})
    for site in inv['sites']:
        sites[site['region']]['xy'] = site['xy']
    need(len(sites) == 1613 and inv['counts']['covered'] == 1222, 'Actual scene scope differs')
    caps = capital_map(json.loads(raw['capitals']), meta(raw['scene']), sites, held)
    admissions = load_tier_admissions(cfg.get('tier_roster_admissions', []), meta(raw['scene']), meta(raw['units']), definitions, sizes, held)
    admitted_rows = admissions.roster()
    admitted_by_scope = {(r['owner'], r['regions'][0], r['unit']): r for r in admitted_rows}
    roster = []
    for region, site in sites.items():
        location = (site['owner'], tuple(site['xy']))
        for name in current.get(location, Counter()) - original.get(location, Counter()):
            admitted = admitted_by_scope.get((site['owner'], region, name))
            need(name in QUALITY or admitted is not None, 'Unclassified added company requires an explicit quality receipt')
            if admitted is not None:
                roster.append(admitted)
                continue
            roster.append({'owner': site['owner'], 'regions': [region], 'unit': name,
                           'band': QUALITY[name], 'definition_sha256': definitions[name]['sha256'],
                           'suitability': 'EXACT_EXISTING_LOCAL_SOURCE_ROLE',
                           'physical_source_binding': cfg['inputs']['component'],
                           'historical_local_uniform_claim': False})
    existing_keys = {(r['owner'], r['regions'][0], r['unit']) for r in roster}
    roster.extend(r for r in admitted_rows if (r['owner'], r['regions'][0], r['unit']) not in existing_keys)
    need(all(r['regions'][0] in sites and sites[r['regions'][0]]['owner'] == r['owner'] for r in admitted_rows), 'Admitted roster scope does not belong to this scene')
    plans = []
    for region, site in sites.items():
        location = (site['owner'], tuple(site['xy']))
        old, now = original.get(location, Counter()), current.get(location, Counter())
        plans.append(plan_site(policy, site, caps[region], old, now-old, roster, definitions, sizes, admissions, {'scene': meta(raw['scene']), 'units': meta(raw['units'])}))
    violations = [row for row in plans if row['added_quality_violations']]
    output_bands = {**{r['unit']: r['band'] for r in admitted_rows}, **QUALITY}
    quality_evidence = {name: {'band': band, 'definition': definitions[name], 'nominal_soldiers': sizes[name],
                              'raw_source_block': blocks[name].decode('cp1252'),
                              'status': 'PROVISIONAL_CAMPAIGNS_QUALITY_BAND',
                              'physical_ordinary_role_not_same_as_basic_tier_admission': True}
                        for name, band in output_bands.items()}
    request = {'schema': 'dlva-tiered-garrison-assets-request/1', 'current_parent': cfg['inputs']['component'],
               'policy': cfg['inputs']['policy'], 'quality_evidence': quality_evidence,
               'exact_current_quality_conflict_rows': violations,
               'missing_role_rows': [r for r in plans if r['missing_exact_roster_bands']],
               'unresolved_original_quality_rows': [r for r in plans if r['unresolved_original_quality_bands']],
               'original_quality_requests_are_not_extra_company_allocations': True,
               'pending_Great_Lakes11': cfg['inputs']['lakes_admission'],
               'pending_northern156': cfg['inputs']['northern156_request'],
               'pending_bow_requests_must_not_be_called_basic_tier_qualified': True,
               'request': 'Return actual suitable BASIC regional/faction alternatives for exact level-one city rows, with current definition, true costs/size, physical graph and exact site allowlist. Do not use price or plain appearance as quality proof, transplant European peasant art worldwide, extend existing regional scopes or infer history from creator tokens. Existing TRAINED bow/javelin/spear admissions remain physical/ordinary-role evidence, not basic-tier placement approval. Preserve all art qualifications. Return TRAINED/ELITE suitable defensive-foot options separately for higher tiers/capitals when metadata supports them.',
               'placements': 0, 'native_tests': 0}
    summary = {'schema': 'dlva-tiered-garrison-current-audit/1',
               'class_level_counts': dict(Counter(r['authored_kind'] + ':' + r['authored_level'] for r in plans)),
               'settlements': len(plans), 'current_covered': 1222, 'current_military_gaps': 391,
               'original_unit_records_preserved_including_field_armies': sum(sum(x.values()) for x in original.values()),
               'current_added_companies': sum(r['current_added_company_count'] for r in plans),
               'quality_conflict_sites': len(violations),
               'quality_conflict_companies': sum(sum(x['companies'] for x in r['added_quality_violations']) for r in violations),
               'quality_conflicts_by_unit': dict(sum((Counter({x['unit']: x['companies'] for x in r['added_quality_violations']}) for r in violations), Counter())),
               'unknown_capital_sites': sum(r['capital_authority_hold'] for r in plans),
               'settlement_holding_actors_needing_capital_authority': sorted({r['owner'] for r in plans if r['capital_authority_hold']}),
               'missing_roster_sites': sum(bool(r['missing_exact_roster_bands']) for r in plans),
               'full_tiered_qualified_sites': sum(r['full_tiered_garrison_qualified'] for r in plans),
               'higher_tier_rows': [r for r in plans if r['tier'] > 1],
               'original_armies_changed': False, 'original_preservation': preservation,
               'role_and_budget_admission_holds': sum(r['role_and_budget_admission_hold'] for r in plans),
               'unresolved_original_quality_sites': sum(bool(r['unresolved_original_quality_bands']) for r in plans),
               'new_placements': 0, 'native_tests': 0,
               'old_coverage_or_physical_admissions_not_promoted_to_tier_compliance': True}
    joins = {'schema': 'dlva-capital-and-tier-metadata-joins/1', 'scene': meta(raw['scene']),
             'holding_actors': summary['settlement_holding_actors_needing_capital_authority'],
             'capital_assignments_received': json.loads(raw['capitals'])['assignments'],
             'first_listed_settlement_or_leader_location_used_as_capital': False,
             'native_classifications_authoritative_as_authored_not_historical_certificates': True,
             'authored_city_village_rows': 1610, 'dated_hierarchy_required_before_reclassifying_placeholders': True}
    outputs = {'TIER-AUDIT.json': encoded(summary), 'LOWER-BOUND-1613-PLAN.json': encoded(plans),
               'ASSETS-TIER-REQUEST.json': encoded(request), 'CAPITAL-AND-HIERARCHY-JOINS.json': encoded(joins),
               'CURRENT-EXACT-SITE-ROSTER.json': encoded(roster), 'UNIT-QUALITY-EVIDENCE.json': encoded(quality_evidence)}
    recheck_inputs(held)
    outputs['SOURCE-RECEIPT.json'] = encoded({'schema': 'dlva-tiered-garrison-source-receipt/1',
        'producer': meta(Path(__file__).read_bytes()), 'inputs': {str(p): meta(x) for p, x in held.items()},
        'outputs': {name: meta(buffer) for name, buffer in outputs.items()},
        'new_component': None, 'native_tests': 0, 'capital_authority_and_roster_holds_retained': True,
        'validated_tier_admission_receipts': json.loads(admissions.provenance),
        'capital_evidence_files_in_held_recheck_and_receipt': True})
    return outputs


def publish(directory, outputs):
    need(not directory.exists() and directory.parent.is_dir(), 'New output directory required')
    directory.mkdir()
    # Write and prove every data output before publishing a success-style receipt.
    for name, raw in outputs.items():
        if name == 'SOURCE-RECEIPT.json':
            continue
        with (directory / name).open('xb') as stream:
            need(stream.write(raw) == len(raw), 'Short output write')
        need((directory / name).read_bytes() == raw, 'Output readback differs')
    receipt = outputs['SOURCE-RECEIPT.json']
    pending = directory / 'SOURCE-RECEIPT.json.pending'
    with pending.open('xb') as stream:
        need(stream.write(receipt) == len(receipt), 'Short receipt write')
    need(pending.read_bytes() == receipt, 'Receipt readback differs')
    pending.rename(directory / 'SOURCE-RECEIPT.json')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--output-new', type=Path, required=True)
    args = parser.parse_args()
    outputs = produce(args.inputs.resolve())
    publish(args.output_new, outputs)
    print(outputs['TIER-AUDIT.json'].decode())

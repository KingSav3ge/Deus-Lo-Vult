#!/usr/bin/env python3
"""Build an isolated campaign-AI overlay. Python 3.9+, standard library only."""
import importlib.util
import argparse
import copy
import hashlib
import json
import math
import re
from pathlib import Path
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent

DATABASE_PROVIDERS = {
    'donor_1180_v1': ('Ascendance_AI/source/descr_campaign_ai_db_ex.xml',
                     (73965, '6305ae0f4c3cef435d151e04c51045b94991c9ee058a28249edd54c49141459a')),
    'standard_1180_v2': ('authoring/current-source36/data/descr_campaign_ai_db_ex.xml',
                       (1356144, 'a828919841cf17171ab001120a84720a107d050424c4f59d6a8f92e735ea10fe')),
}

# These are this pack's authoring archetypes, not native XML enum values.
# Only papal selects a different native template; the other styles share default.
STYLE_TEMPLATES = {style: 'default' for style in (
    'pragmatic', 'imperial', 'frontier', 'commercial', 'maritime', 'defensive', 'regional')}
STYLE_TEMPLATES['papal'] = 'papal_faction'
INTEGER_FIELDS = ('invasion_priority', 'max_existing_enemies', 'opening_turns', 'truce_turns')
RATIO_FIELDS = ('strength_required', 'peace_below')


def validate_authoring_fields(key, profile):
    style = profile.get('style')
    if not isinstance(style, str) or style not in STYLE_TEMPLATES:
        raise ValueError('Unknown authoring style: ' + str(key) + ' / ' + str(style))
    for field in INTEGER_FIELDS:
        value = profile.get(field)
        if not isinstance(value, int) or isinstance(value, bool):
            raise ValueError('Personality ' + field + ' must be an integer: ' + str(key))
    for field in RATIO_FIELDS:
        value = profile.get(field)
        if (not isinstance(value, (int, float)) or isinstance(value, bool)
                or (isinstance(value, float) and not math.isfinite(value))):
            raise ValueError('Personality ' + field + ' must be a finite number: ' + str(key))


def unique_json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate JSON key: ' + key)
        result[key] = value
    return result


def read_json_object(path, description):
    value = json.loads(path.read_text(encoding='utf-8-sig'), object_pairs_hook=unique_json_object)
    if not isinstance(value, dict):
        raise ValueError(description + ' must be a JSON object')
    return value


def validate_profile_references(profiles):
    """Resolve authoring references without changing profiles or native AI rules.

    Historical/descriptive metadata is retained as metadata. These checks do not
    establish engine support for new fields or introduce historical date gates.
    """
    if not isinstance(profiles, dict) or not profiles:
        raise ValueError('Personalities must be a nonempty JSON object')
    aliases, dated_profiles = {}, {}
    for key, profile in profiles.items():
        if not isinstance(profile, dict):
            raise ValueError('Invalid personality object: ' + str(key))
        validate_authoring_fields(key, profile)
        family = profile.get('family')
        if not isinstance(family, str) or family not in profiles:
            raise ValueError('Unknown personality family: ' + str(key) + ' / ' + str(family))
        base = profiles[family]
        if not isinstance(base, dict) or base.get('family') != family:
            raise ValueError('Family must resolve to its base profile: ' + str(family))
        era_from = profile.get('era_from', 1180)
        if not isinstance(era_from, int) or isinstance(era_from, bool):
            raise ValueError('era_from must be an integer authoring year: ' + str(key))
        phase = (family, era_from)
        if phase in dated_profiles:
            raise ValueError('Ambiguous family/year profiles: ' + dated_profiles[phase] + ' / ' + str(key))
        dated_profiles[phase] = key
        profile_aliases = profile.get('aliases')
        if not isinstance(profile_aliases, list):
            raise ValueError('Personality aliases must be a list: ' + str(key))
        for alias in profile_aliases:
            if not isinstance(alias, str) or not alias:
                raise ValueError('Personality alias must be a nonempty string: ' + str(key))
            if alias in aliases:
                raise ValueError('Ambiguous personality alias: ' + alias + ' / ' + str(aliases[alias]) + ' / ' + str(key))
            aliases[alias] = key
        for relation in ('rivals', 'partners'):
            targets = profile.get(relation)
            if not isinstance(targets, list):
                raise ValueError('Personality ' + relation + ' must be a list: ' + str(key))
            for target in targets:
                if not isinstance(target, str) or target not in profiles:
                    raise ValueError('Unknown ' + relation + ' family: ' + str(key) + ' / ' + str(target))
                target_profile = profiles[target]
                if not isinstance(target_profile, dict) or target_profile.get('family') != target:
                    raise ValueError(relation + ' must name a family, not an era variant: ' + str(key) + ' / ' + target)
    return aliases


def rule(parent, title, low=None, high=None, **attitude):
    parent.append(ET.Comment(' ' + title + ' '))
    entry = ET.SubElement(parent, 'decision_entry')
    if low:
        ET.SubElement(entry, 'min_entry', {k: str(v) for k, v in low.items()})
    if high:
        ET.SubElement(entry, 'max_entry', {k: str(v) for k, v in high.items()})
    ET.SubElement(entry, 'faction_attitude', {k: str(v) for k, v in attitude.items()})
    return entry

def exact(**kwargs):
    return kwargs, kwargs.copy()

def personality(root, key, p, assignments, profiles, rebel_faction='slave'):
    # Labels do not inherit: clone a complete native label, retain its defensive rules.
    template = STYLE_TEMPLATES[p['style']]
    label = copy.deepcopy(root.find(f"faction_ai_label[@name='{template}']"))
    label.set('name', 'asc_' + key)
    defence = label.find('defend_decisions')
    emergency = ET.Element('defend_decisions')
    rule(emergency, 'Seek peace when overall strength is inadequate; no forced diplomatic outcome.',
         dict(stance='AtWar'), dict(stance='AtWar', military_balance=p['peace_below']),
         defense='defend_deep', want_peace='true')
    rule(emergency, 'Several enemies and no spare strength: seek a negotiated exit.',
         dict(stance='AtWar', num_enemies='2'), dict(stance='AtWar', free_strength_balance='0.8'),
         defense='defend_deep', want_peace='true')
    for i, child in enumerate(list(emergency)):
        defence.insert(i, child)
    invasion = label.find('invasion_decisions')
    invasion.clear()
    stop = dict(invade='invade_none', invade_priority='0', can_force_invade='false')
    rule(invasion, 'Respect an existing alliance.', *exact(stance='Allied'), **stop)
    rule(invasion, 'Respect our protectorate.', *exact(is_protectorate='true'), **stop)
    rule(invasion, 'Respect a trusted ally protectorate.', *exact(trusted_ally_protectorate='true'), **stop)
    rule(invasion, 'Honour a papal cease-hostilities mission.', *exact(has_ceasehostilities='true'), **stop)
    rule(invasion, 'Respect a recent negotiated ceasefire (engine spelling is ceasfire).',
         dict(stance='Neutral', num_turns_ceasfire='0'),
         dict(stance='Neutral', num_turns_ceasfire=str(p['truce_turns'])), **stop)
    # Preserve the special papal protections found in the supplied Catholic template.
    for faction, profile_key in assignments.items():
        if not profile_key:
            continue
        if profiles[profile_key]['family'] == 'papal_states' and p['style'] != 'papal':
            rule(invasion, 'No elective invasion of the papacy while at peace.',
                 dict(target_faction=faction, stance='Neutral'),
                 dict(target_faction=faction, stance='Neutral'), **stop)
    # Rival and partner IDs are resolved to the actual campaign roster, never invented.
    for target, target_key in assignments.items():
        if target_key and profiles[target_key]['family'] in p['rivals']:
            rule(invasion, 'Historical rival preference; safety checks above still take precedence.',
                 dict(target_faction=target), dict(target_faction=target),
                 invade_priority='140', **{'continue':'true'})
        if target_key and profiles[target_key]['family'] in p['partners']:
            rule(invasion, 'Prefer diplomacy with a historical partner while neutral.',
                 dict(target_faction=target, stance='Neutral'),
                 dict(target_faction=target, stance='Neutral'),
                 want_ally='true', pts_alliance='150', **stop)
    rule(invasion, 'Do not advance into a materially stronger enemy.',
         dict(stance='AtWar'), dict(stance='AtWar', military_balance=p['peace_below']),
         want_peace='true', **stop)
    rule(invasion, 'Strong existing-war offensive.',
         dict(stance='AtWar', frontline_balance='2.0', military_balance='1.0'),
         dict(stance='AtWar'), invade='invade_immediate', invade_priority='800')
    rule(invasion, 'Prepare an existing-war offensive.',
         dict(stance='AtWar', frontline_balance='1.0'), dict(stance='AtWar'),
         invade='invade_buildup', invade_priority='650')
    rule(invasion, 'Existing-war opportunities without an immediate all-out attack.',
         *exact(stance='AtWar'), invade='invade_opportunistic', invade_priority='500')
    rule(invasion, 'Neutral distant factions are not elective land targets.',
         *exact(is_neighbour='false'), **stop)
    rule(invasion, 'Limited neighbouring rebel expansion, only with adequate strength.',
         dict(target_faction=rebel_faction, frontline_balance=str(p['strength_required']), military_balance='1.0'),
         dict(target_faction=rebel_faction, num_enemies=str(p['max_existing_enemies'])),
         invade='invade_buildup', invade_priority=str(p['invasion_priority']-40)) if rebel_faction in assignments else None
    rule(invasion, 'Consolidate during the opening turns.', high=dict(turn_number=str(p['opening_turns'])), **stop)
    rule(invasion, 'Avoid opening an additional front at the personality limit.',
         low=dict(num_enemies=str(p['max_existing_enemies']+1)), **stop)
    rule(invasion, 'Good relations favour agreement over elective conquest.',
         low=dict(faction_standing='0.25'), want_ally='true', **stop)
    rule(invasion, 'Directed expansion requires spare forces and production.',
         dict(frontline_balance=str(p['strength_required']), military_balance='1.0',
              production_balance='1.0', free_strength_balance='1.0'),
         dict(num_enemies=str(p['max_existing_enemies'])),
         invade='invade_buildup', invade_priority=str(p['invasion_priority']))
    rule(invasion, 'No suitable offensive: retain defensive posture.', **stop)
    root.append(label)

FACTION = re.compile(r'(?m)^([ \t]*faction[ \t]+)([A-Za-z0-9_]+)([^\r\n]*)')
AI = re.compile(r'(?m)^[ \t]*ai_label[ \t]+[^\r\n]*')

def build(strat_path, database_path, output, mapping_path=None, native_catalogue_path=None, database_input_epoch=None):
    raw = strat_path.read_bytes()
    # latin-1 round trip preserves every non-ASCII byte in existing campaign data.
    text = raw.decode('latin-1')
    newline = '\r\n' if b'\r\n' in raw else '\n'
    matches = list(FACTION.finditer(text))
    if not matches:
        raise ValueError('No campaign faction declarations found')
    roster = [m.group(2) for m in matches]
    roster_ids = set(roster)
    if len(roster) != len(roster_ids):
        raise ValueError('Duplicate campaign faction declarations')
    if native_catalogue_path is None and database_input_epoch is not None:
        raise ValueError('Database input epoch requires an explicit native faction catalogue')
    native_contract = None
    rebel_faction = 'slave'
    native_mapping = {}
    if native_catalogue_path is not None:
        if database_input_epoch not in ('donor_1180_v1', 'standard_1180_v2'):
            raise ValueError('Native v2 AI requires explicit database input epoch')
        catalogue_raw = Path(native_catalogue_path).read_bytes()
        if (len(catalogue_raw), hashlib.sha256(catalogue_raw).hexdigest()) != (109243, '20266ba0b8e97a9864c4020db0fa783cb3490bac76a46bc40b97ee215eea438e'):
            raise ValueError('Native faction catalogue authority differs')
        catalogue = read_json_object(Path(native_catalogue_path), 'Native faction catalogue')
        spec = importlib.util.spec_from_file_location('dlva_ai_native_ids', HERE.parent / 'tools/faction_ids_v2.py')
        ids = importlib.util.module_from_spec(spec); spec.loader.exec_module(ids)
        by_old, by_new, _, _ = ids.validate_catalogue(catalogue)
        if roster_ids != set(by_new):
            raise ValueError('Native v2 roster differs or contains mixed epochs')
        rebel_faction = by_old['slave']['native_id']
        native_mapping = catalogue['mapping']
        native_contract = dict(roster_epoch=catalogue['native_epoch_after'], database_input_epoch=database_input_epoch, output_epoch=catalogue['native_epoch_after'], catalogue_sha256=hashlib.sha256(catalogue_raw).hexdigest(),
                               catalogue_bytes=len(catalogue_raw), rebel_native_id=rebel_faction, native_admission=False)
    elif {'castile', 'novgorod', 'georgia'} <= roster_ids and {'independents', 'slave'} & roster_ids:
        raise ValueError('Migrated native roster requires --native-faction-catalogue and --database-input-epoch')
    profiles = read_json_object(HERE / 'personalities.json', 'Personalities')
    aliases = validate_profile_references(profiles)
    overrides = read_json_object(mapping_path, 'Mapping') if mapping_path else {}
    if native_contract is not None and set(overrides) != roster_ids - {rebel_faction}:
        raise ValueError('Native v2 requires complete explicit non-rebel actor-to-profile mapping')
    for faction, key in overrides.items():
        if faction not in roster:
            raise ValueError('Mapping faction absent from campaign: ' + faction)
        if not isinstance(key, str) or key not in profiles:
            raise ValueError('Unknown personality: ' + str(key))
    date = re.search(r'(?m)^[ \t]*start_date[ \t]+(\d+)', text)
    scenario_year = int(date.group(1)) if date else 1180
    assignments = {}
    for faction in roster:
        if faction in overrides:
            assignments[faction] = overrides[faction]
            continue
        base_key = aliases.get(faction)
        if not base_key:
            assignments[faction] = None
            continue
        candidates = [(v.get('era_from', 1180), k) for k, v in profiles.items()
                      if v['family'] == profiles[base_key]['family']
                      and v.get('era_from', 1180) <= scenario_year]
        assignments[faction] = max(candidates)[1] if candidates else base_key
    database_raw = database_path.read_bytes()
    database_sha256 = hashlib.sha256(database_raw).hexdigest()
    if native_contract is not None:
        provider, expected_pin = DATABASE_PROVIDERS[database_input_epoch]
        if (len(database_raw), database_sha256) != expected_pin:
            raise ValueError('AI database provider differs for ' + database_input_epoch + ': expected ' + provider)
    parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))
    root = ET.fromstring(database_raw, parser=parser)
    if native_contract is not None and database_input_epoch == 'donor_1180_v1':
        # Native target identities change once; profile labels and families do not.
        for element in root.iter():
            for attribute in ('target_faction', 'faction', 'Faction'):
                value = element.get(attribute)
                if value in native_mapping:
                    element.set(attribute, native_mapping[value])
    names = {e.get('name') for e in root.findall('faction_ai_label')}
    if not {'default', 'papal_faction', 'slave_faction'} <= names:
        raise ValueError('Base database lacks required native labels')
    # Remove only this pack's labels on rebuilding an already generated database.
    for label in list(root.findall('faction_ai_label')):
        if label.get('name', '').startswith('asc_'):
            root.remove(label)
    active = {f:k for f,k in assignments.items() if k}
    families = {profiles[k]['family'] for k in active.values()}
    available = {k for k,v in profiles.items() if v['family'] in families}
    for key in sorted(available):
        personality(root, key, profiles[key], assignments, profiles, rebel_faction)
    # Unknown factions keep their original labels. Missing labels fail rather than silently falling back.
    generated = {e.get('name') for e in root.findall('faction_ai_label')}
    chunks = [text[:matches[0].start()]]
    for i,m in enumerate(matches):
        end = matches[i+1].start() if i+1 < len(matches) else len(text)
        block = text[m.start():end]
        faction = m.group(2)
        old = AI.search(block)
        new_label = 'asc_'+active[faction] if faction in active else ('slave_faction' if faction==rebel_faction else None)
        if new_label:
            if old:
                block = block[:old.start()] + 'ai_label\t\t' + new_label + block[old.end():]
            else:
                pos = re.search(r'\r?\n', block)
                if not pos:
                    raise ValueError('Incomplete faction header: ' + faction)
                block = block[:pos.end()] + 'ai_label\t\t' + new_label + newline + block[pos.end():]
        else:
            if not old:
                raise ValueError('Unmapped faction without ai_label: '+faction+'; supply --mapping')
            old_label = old.group().split()[1]
            if old_label not in generated:
                raise ValueError('Unmapped faction uses undefined label: '+faction+' / '+old_label+'; supply --mapping')
        chunks.append(block)
    result = ''.join(chunks).encode('latin-1')
    # Disable the documented global force-peace/force-attack cheat override.
    toggle = root.find('use_cheat_overrides')
    if toggle is not None:
        toggle.set('bool', 'false')
    ET.indent(root, space='\t')
    output.mkdir(parents=True, exist_ok=True)
    db_out = output / 'data' / 'descr_campaign_ai_db_ex.xml'
    db_out.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(root).write(db_out, encoding='utf-8', xml_declaration=True)
    (output / 'descr_strat.txt').write_bytes(result)
    report = dict(campaign=str(strat_path), database=str(database_path), scenario_year=scenario_year,
                  available_personality_labels=['asc_'+k for k in sorted(available)],
                  campaign_sha256=hashlib.sha256(raw).hexdigest(),
                  database_sha256=database_sha256,
                  assignments={f: ('asc_'+k if k else ('slave_faction' if f==rebel_faction else 'unchanged')) for f,k in assignments.items()},
                  unmapped=[f for f,k in assignments.items() if not k and f!=rebel_faction],
                  note='Staged files only. Copy descr_strat.txt into the SAME source campaign folder; data XML into mod/data. Start a new campaign.')
    if native_contract is not None:
        report['native_identity_contract'] = native_contract
    (output / 'build_report.json').write_text(json.dumps(report,indent=2)+'\n')
    return report

if __name__ == '__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--strat', type=Path, required=True, help='Actual Ascendance descr_strat.txt')
    ap.add_argument('--database', type=Path, help='Explicit AI database; defaults to the declared epoch provider')
    ap.add_argument('--output', type=Path, required=True, help='Separate staging folder; sources are never overwritten')
    ap.add_argument('--mapping', type=Path, help='JSON object: actual faction ID -> personality key')
    ap.add_argument('--native-faction-catalogue', type=Path, help='Explicit verified v2 catalogue; requires full migrated roster and complete mapping')
    ap.add_argument('--database-input-epoch', choices=('donor_1180_v1', 'standard_1180_v2'), help='Required with native catalogue; prevents cascading an already migrated AI database')
    args=ap.parse_args()
    if args.database is None:
        provider, _ = DATABASE_PROVIDERS[args.database_input_epoch or 'donor_1180_v1']
        args.database = HERE.parent / provider
    # Refuse to stage over either source, including the source's parent folder.
    destinations=[args.output/'descr_strat.txt', args.output/'data'/'descr_campaign_ai_db_ex.xml']
    if any(d.resolve() in {args.strat.resolve(), args.database.resolve()} for d in destinations):
        ap.error('Output must be separate from source files')
    try:
        report=build(args.strat,args.database,args.output,args.mapping,args.native_faction_catalogue,args.database_input_epoch)
    except (ValueError, ET.ParseError, OSError) as e:
        ap.exit(1,str(e)+'\n')
    print(json.dumps(report,indent=2))

"""Resolve explicitly declared identity epochs only after catalogue validation.

This boundary check does not authenticate a catalogue or qualify engine renames.
Legacy tokens are import identities; research IDs never allocate native slots.
"""
import re

SCHEMA = 'dlva-native-faction-standard/2'
BEFORE = 'donor_1180_v1'
AFTER = 'standard_1180_v2'
IDENTIFIER = re.compile(r'[a-z][a-z0-9]*(?:_[a-z0-9]+)*\Z')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def identifier(value):
    require(type(value) is str and IDENTIFIER.fullmatch(value) is not None,
            'Invalid exact faction/research identifier')
    return value


def validate_catalogue(catalogue):
    """Reject silent dictionary collapse, partial/mixed epochs and slot allocation."""
    require(type(catalogue) is dict and catalogue.get('schema') == SCHEMA,
            'Known native catalogue schema required')
    require(catalogue.get('native_epoch_before') == BEFORE and
            catalogue.get('native_epoch_after') == AFTER,
            'Catalogue identity epochs differ')
    require(catalogue.get('legacy_aliases_import_only') is True and
            catalogue.get('native_identifiers_after_are_standard_ids') is True,
            'Catalogue import/standard identifier policy differs')
    rows = catalogue.get('factions')
    require(type(rows) is list and len(rows) == 93, 'Exactly93 native identity rows required')
    old, new, changed = {}, {}, {}
    for ordinal, row in enumerate(rows):
        require(type(row) is dict and type(row.get('slot_ordinal')) is int and
                row['slot_ordinal'] == ordinal, 'Native slot order/ordinal differs')
        legacy, native = identifier(row.get('legacy_native_id')), identifier(row.get('native_id'))
        require(legacy not in old and native not in new, 'Duplicate source or destination native identity')
        label = row.get('display_name')
        require(type(label) is str and label and label == label.strip() and
                not any(ord(c) < 32 or ord(c) == 127 for c in label), 'Invalid display label')
        old[legacy], new[native] = row, row
        if legacy != native:
            changed[legacy] = native
    mapping = catalogue.get('mapping')
    require(type(mapping) is dict and len(mapping) == len(changed) == 44 and mapping == changed,
            'Declared migration differs from complete93-row identity map')
    require(catalogue.get('pool_namespace') == 'research_pool_not_native_allocations',
            'Research pool cannot become native allocation')
    pool_rows = catalogue.get('pool_records')
    require(type(pool_rows) is list and len(pool_rows) == 526, 'Exactly526 research rows required')
    pool, research = {}, {}
    for row in pool_rows:
        require(type(row) is dict and row.get('native_slot') is None and 'native_slot' in row,
                'Research native slot allocation is prohibited')
        canonical, legacy = identifier(row.get('pool_id')), row.get('legacy_research_key')
        require(type(legacy) is str and legacy and legacy == legacy.strip(), 'Invalid research source key')
        require(canonical not in pool and legacy not in research, 'Duplicate research identity')
        pool[canonical], research[legacy] = row, row
    return old, new, pool, research


def native_id(value, catalogue, *, input_epoch):
    require(type(input_epoch) is str and input_epoch in (BEFORE, AFTER),
            'Explicit known input epoch required')
    identifier(value)
    old, new, _, _ = validate_catalogue(catalogue)
    table = old if input_epoch == BEFORE else new
    require(value in table, 'Unknown faction in declared epoch')
    return table[value]['native_id']


def display_name(value, catalogue, *, input_epoch):
    key = native_id(value, catalogue, input_epoch=input_epoch)
    return next(row['display_name'] for row in catalogue['factions'] if row['native_id'] == key)


def import_pool_id(value, catalogue, *, input_namespace):
    require(type(input_namespace) is str and input_namespace in ('pool', 'legacy_research'),
            'Explicit research namespace required')
    require(type(value) is str and value, 'Exact research identity required')
    _, _, pool, research = validate_catalogue(catalogue)
    table = pool if input_namespace == 'pool' else research
    require(value in table, 'Unknown research record in declared namespace')
    return table[value]['pool_id']

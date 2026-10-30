"""Independently reconcile registry CSV, JSON and workbook data; no game runtime."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from openpyxl import load_workbook
from build_registry_workbook import SHEETS, excel_value


def validate_release(release):
    manifest = json.loads((release/'manifest.json').read_text())
    datasets = {p.stem: json.loads(p.read_text()) for p in (release/'exports').glob('*.json')}
    master = datasets['master_registry']
    ids = {r['id'] for r in master}
    sources = {r['source_id'] for r in datasets['sources']}
    assert len(ids) == len(master) == manifest['statistics']['master_entries']
    assert len(sources) == len(datasets['sources'])
    for name,key in [('behaviour','phase_id'),('formations','event_id'),('dissolution','dissolution_id'),
                     ('relationships','relationship_id'),('territorial','territorial_reference_id'),
                     ('research_issues','issue_id'),('changes','change_id'),('existence_episodes','episode_id')]:
        values=[r[key] for r in datasets[name]]
        assert len(values)==len(set(values)), (name,'duplicate primary key')
    assert {r['ID'] for r in datasets['legacy_registry']} <= ids
    assert {f'DLVA-{n:04}' for n in range(1,352)} <= ids
    for name, rows in datasets.items():
        with (release/'exports'/f'{name}.csv').open(encoding='utf-8-sig', newline='') as f:
            reader = csv.DictReader(f)
            actual = list(reader)
            fields = reader.fieldnames
        assert len(actual) == len(rows), name
        for expected, received in zip(rows, actual):
            for key in fields:
                value = expected.get(key)
                if isinstance(value, (list, dict)):
                    assert json.loads(received[key]) == value, (name,key)
                else:
                    text = '' if value is None else str(value).lower() if isinstance(value,bool) else str(value)
                    assert received[key] == text, (name,key)
            assert set(expected.get('source_ids', [])) <= sources, name
            for key in ['entity_id','subject_id','object_id','forms_entity_id']:
                if expected.get(key):
                    assert expected[key] in ids, (name,key)
            for key in ['parent_ids','successor_ids','constituent_ids']:
                assert set(expected.get(key, [])) <= ids, (name,key)
    by_id = {r['id']:r for r in master}
    for date in manifest['research_snapshot_dates']:
        rows = datasets['snapshot_'+date]
        assert len(rows) == len(ids) and {r['entity_id'] for r in rows} == ids
        assert all(r['snapshot_date'] == date for r in rows)
    # No uncertain community origin may silently become a founding year/date.
    for n in range(352,365):
        row = by_id[f'DLVA-{n:04}']
        assert row['start_year'] is None and row['end_year'] is None
        assert row['emergence_date'] is None and row['historical_end_date'] is None
        assert row['record_scope'] in {'community_reference','archaeological_or_community_reference'}
    assert by_id['DLVA-0084']['start_year'] == 1395
    assert by_id['DLVA-0001']['end_year'] == 1620
    assert by_id['DLVA-0277']['start_year'] is None
    assert len(datasets['formations']) == len(datasets['legacy_formations']) == 33
    assert len({r['event_id'] for r in datasets['formations']}) == 33
    assert all(not r['full_entry_verified'] for r in datasets['coverage'])
    assert next(r for r in datasets['snapshot_1320-01-01'] if r['entity_id']=='DLVA-0113')['presence']=='not_yet'
    for r in datasets['formations']:
        if r['eligibility_date']:
            assert r['date_precision'].startswith('day'), r['event_id']
    bookpath = release/manifest['workbook']
    assert hashlib.sha256(bookpath.read_bytes()).hexdigest() == manifest['workbook_sha256']
    book = load_workbook(bookpath,read_only=False,data_only=False)
    assert book.sheetnames == ['Overview']+[title for title,_ in SHEETS]
    tables = 0
    for title,key in SHEETS:
        sheet = book[title]
        columns = [c.value for c in sheet[1]]
        rows = datasets[key]
        assert sheet.max_row == len(rows)+1, title
        assert len(sheet.tables) == 1 and sheet.freeze_panes == 'C2', title
        tables += len(sheet.tables)
        for actual,expected in zip(sheet.iter_rows(min_row=2),rows):
            for col,cell in zip(columns,actual):
                value = excel_value(expected.get(col))
                assert cell.value == (None if value=='' else value), (title,cell.coordinate)
                assert cell.data_type != 'f', (title,cell.coordinate)
    assert not book._external_links
    book.close()
    return dict(status='PASS',registry_version=manifest['release'],master_records=len(master),
                original_ids_retained=330,previous_020_ids_retained=351,
                snapshot_counts={d:len(datasets['snapshot_'+d]) for d in manifest['research_snapshot_dates']},
                sources=len(sources),workbook_sheets=len(SHEETS)+1,filter_tables=tables,
                csv_json_workbook_cells_reconciled=True,unknown_community_bounds_retained=True,
                formation_designs_retained=33,whole_entries_certified=0,
                historical_verification='partial_claim_review_only',runtime_tests='not_run_not_authorized_by_this_task')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--release',type=Path,required=True)
    args=parser.parse_args()
    result=validate_release(args.release)
    (args.release/'VALIDATION.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))

"""Write the research tables to a portable, formula-free Excel workbook."""
import json
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.utils import get_column_letter

SHEETS = [
    ('Master registry', 'master_registry'),
    *[(f'{y}-01-01', f'snapshot_{y}-01-01') for y in (1000, 1180, 1320, 1548)],
    ('Behaviour', 'behaviour'), ('Political episodes', 'existence_episodes'),
    ('Formations', 'formations'), ('Dissolution', 'dissolution'),
    ('Territorial reference', 'territorial'), ('Relationships', 'relationships'),
    ('Research coverage', 'coverage'), ('Research queue', 'research_issues'),
    ('Sources', 'sources'), ('Amendments', 'changes'), ('Field definitions', 'data_dictionary'),
    ('Legacy registry', 'legacy_registry'), ('Legacy formations', 'legacy_formations'),
]


def excel_value(value):
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False, separators=(',', ':'))
    return value


def write_workbook(path, datasets, stats, version, release_date):
    book = Workbook()
    overview = book.active
    overview.title = 'Overview'
    overview.append(['Deus Lo Vult: Ascendance — faction registry'])
    overview.append([f'Working release {version} — {release_date}'])
    overview.append(['Worldwide political history, 1000–1799; partial claim review.'])
    overview.append(['Measure', 'Records'])
    for label, key in [
        ('Master records', 'master_entries'), ('Preserved original IDs', 'legacy_entries'),
        ('Partially reviewed entries', 'partially_reviewed_entries'),
        ('Entirely inherited entries', 'unreviewed_entries'),
        ('Whole entries certified', 'fully_verified_entries'), ('Sources', 'sources'),
        ('Behavioural phases', 'behavioural_phases'), ('Formation designs', 'legacy_formation_events'),
        ('Territorial references', 'territorial_references'), ('Open research issues', 'open_research_issues'),
    ]:
        overview.append([label, stats[key]])
    for note in [
        'January 1 research snapshots: 1000, 1180, 1320, 1548. No playable bookmark is approved here.',
        'Summer 1180 is a separate editor fixture; reference links do not certify its government or borders.',
        'Presence, sovereignty, cultural ancestry and editor ownership are different claims.',
        'Unknown dates remain blank; archaeological periods are not state founding dates.',
        'No whole entry is certified. Blank behavior fields are unknown; legacy temperaments are unverified.',
        'Marajoara evidence in this batch was read as abstract/preview only; chronology remains open.',
        'See source-access.json, BATCH_REPORT.md and the Research queue for claim scope and remaining work.',
        'Prior workbook/legacy integration audit is preserved in integration-review.json; it is not a historical certificate.',
        'Lists use JSON in workbook/CSV cells; native arrays are retained in JSON exports.',
        'Overview counts are static values generated with the tables. No formulas or external links.',
    ]:
        overview.append([note])
    overview.column_dimensions['A'].width = 102
    overview.column_dimensions['B'].width = 18
    overview.freeze_panes = 'A5'
    for row in overview:
        for cell in row:
            cell.font = Font(name='Calibri', size=11, color='24364B')
            cell.alignment = Alignment(wrap_text=True, vertical='top')
        overview.row_dimensions[row[0].row].height = 32
    overview['A1'].font = Font(name='Calibri', size=16, bold=True, color='24364B')

    for index, (title, key) in enumerate(SHEETS, 1):
        rows = datasets[key]
        columns = list(dict.fromkeys(k for row in rows for k in row))
        sheet = book.create_sheet(title)
        sheet.append(columns)
        for row in rows:
            sheet.append([excel_value(row.get(k)) for k in columns])
        for cells in sheet:
            for cell in cells:
                # Source text is data even if its first character resembles a formula.
                if isinstance(cell.value, str):
                    cell.data_type = 's'
                cell.alignment = Alignment(wrap_text=True, vertical='top')
                cell.font = Font(name='Calibri', size=10)
            sheet.row_dimensions[cells[0].row].height = 52 if key.startswith('legacy_') else 72
        for cell in sheet[1]:
            cell.fill = PatternFill('solid', fgColor='24364B')
            cell.font = Font(name='Calibri', size=10, color='FFFFFF', bold=True)
        for ci, name in enumerate(columns, 1):
            width = 18 if 'year' in name or 'count' in name else 25 if name.endswith('_id') or name == 'id' else 44
            sheet.column_dimensions[get_column_letter(ci)].width = width
            if 'date' in name or name.startswith('period_'):
                for cell in list(sheet.columns)[ci-1][1:]:
                    cell.number_format = '@'
        table = Table(displayName=f'DLVA_Table_{index}', ref=f'A1:{get_column_letter(len(columns))}{len(rows)+1}')
        table.tableStyleInfo = TableStyleInfo(name='TableStyleMedium2', showRowStripes=True)
        sheet.add_table(table)
        sheet.freeze_panes = 'C2'
        sheet.sheet_view.showGridLines = False
    book.properties.title = f'DLVA faction registry {version}'
    book.properties.description = 'Source-backed research tables with explicit uncertainty; no automatic gameplay changes.'
    book.save(path)

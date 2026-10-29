# Ascendance V8 personality matrix

Open Ascendance_V8_Personality_Matrix.xlsx. Its ten sheets cover all 93 current campaign entries, 109 profile definitions, directed preferences, current region ownership, 33 sourced behaviour phases, registry links, 89 source records and validation. Equivalent CSV files are included. The first row and ID column are frozen; sheets have filters. Pairwise preferences use red for rivals, green for partners and grey for self.

V8 is the source of truth. Profile definitions and game files were not changed. All numbers are existing design settings, not historical measurements. Matrix edits do not update the game: edit personalities.json and rebuild to apply changes.

Historical phases are research records, not executable switches. The source calendar permits major content through 1780 and limited events through January 1, 1800, with a distant technical end date; it is not restricted to the earlier 1680 scope. Ownership is editor state, not proof of playable historical placement. Internal politics, emergence, ruler changes, named-region priorities and runtime phase switching still need implementation.

The archive was SHA256-verified. All IDs, labels, ownership counts, preference targets, exposed priority/frontline/truce settings and workbook row counts were checked. Game runtime remains untested. SOURCE_RECEIPT.json records source hashes.

Reproduce with Python 3.9+ and openpyxl: python create_matrix.py --source /path/to/extracted/ascendance-geography-factions-v8 --output /path/to/output

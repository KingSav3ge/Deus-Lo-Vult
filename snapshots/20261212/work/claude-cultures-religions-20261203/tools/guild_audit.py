"""Guild inventory: trees, who can build them, what they give, scoring triggers per guild.
usage: python guild_audit.py [DATA]"""
import re, sys, os, collections
D = sys.argv[1] if len(sys.argv) > 1 else r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
edb = open(os.path.join(D, 'export_descr_buildings.txt'), encoding='utf-8', errors='replace').read()
edg = open(os.path.join(D, 'export_descr_guilds.txt'), encoding='utf-8', errors='replace').read()
sm = open(os.path.join(D, 'descr_sm_factions.txt'), encoding='utf-8', errors='replace').read()
cultures = collections.Counter(re.findall(r'(?m)^\s*culture\s+(\S+)', sm))
guilds = {}
for b in re.split(r'(?m)^(?=Guild\s)', edg):
    m = re.match(r'Guild\s+(\S+)', b)
    if m: guilds[m.group(1)] = b
score = collections.Counter(re.findall(r'(?m)^\s*Guild\s+(\S+)\s+[soa]\s', edg))
for b in re.split(r'(?m)^(?=building\s)', edb):
    m = re.match(r'building\s+(\S+)', b)
    if not m or 'guild' not in m.group(1) and 'chapter' not in m.group(1): continue
    name = m.group(1); key = name.replace('guild_', '', 1)
    lv = re.findall(r'(?m)^\s{8}(\S+)\s+(?:city|castle)\s+requires\s+(.*)$', b)
    who = set(); extra = set()
    for _, req in lv:
        fm = re.search(r'factions\s*\{([^}]*)\}', req)
        if fm: who |= {x.strip() for x in fm.group(1).split(',') if x.strip()}
        extra |= set(re.findall(r'(?:hidden_resource|event_counter|resource|building_present_min_level|region_religion|major_event)\s+\S+(?:\s+\S+)?', req))
    caps = sorted(set(re.findall(r'(?m)^\s*([a-z_]+)\s+(?:bonus\s+)?-?\d', b.split('capability',1)[1] if 'capability' in b else '')))
    recr = sorted(set(re.findall(r'recruit_pool\s+"([^"]+)"', b)))
    missing = sorted(c for c in cultures if c not in who and 'all' not in who) if who & set(cultures) else ['(faction-gated)']
    g = guilds.get(key)
    print('== %s  levels=%d  edg=%s  score_lines=%d' % (name, len(lv), 'yes' if g else 'NO', score.get(key, 0)))
    print('   who: %s' % ', '.join(sorted(who)))
    print('   cultures without: %s' % ', '.join(missing))
    print('   extra reqs: %s' % '; '.join(sorted(extra)))
    print('   caps: %s' % ', '.join(caps))
    print('   units: %s' % ', '.join(recr))
print('cultures:', dict(cultures))

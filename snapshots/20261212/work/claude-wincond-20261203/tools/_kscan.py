import re, os
X = r"D:\DLVA-pack-extract-20261205"
SRC = {'van': X + r"\base0\data", 'teut': X + r"\teutonic\mods\teutonic\data", 'crus': X + r"\crusades\mods\crusades\data",
       'brit': X + r"\british_isles\mods\british_isles\data", 'amer': X + r"\americas\mods\americas\data"}
TR = 'AstronomerCheck Astronomy NaturalExplorer NaturalGuide Nomad Sport Conquistador PaganPriest Prestige InquisitorSuccess MesoPriestLevel NativePriestLevel DivineProtectionPagan Sacrifice ManagementStarter'.split()
AN = 'badianus_manuscript captive_poison_frog ceremonial_tomahawk codex copper_axe crystal_skull dream_catcher excalibur_relic gold_medallion hand_gun human_skull metal_widget obsidian_dagger peace_pipe sword_of_mohammed tlapitzalli wise_man'.split()
def rd(p): return open(p, encoding='latin-1').read()
for kind, f, names, kw in (('trait', 'export_descr_character_traits.txt', TR, 'Trait'), ('anc', 'export_descr_ancillaries.txt', AN, 'Ancillary')):
    for n in names:
        for k, d in SRC.items():
            t = rd(os.path.join(d, f))
            if re.search(r'(?m)^%s\s+%s\s*$' % (kw, n), t):
                trig = re.findall(r'(?ms)^Trigger\s+\S+.*?(?=^Trigger\s|\Z)', t)
                mine = [x for x in trig if re.search(r'\b(?:Trait|Ancillary|AcquireAncillary|Affects)\s+%s\b' % n, x)]
                fac = set()
                for x in mine: fac.update(re.findall(r'(?:FactionType|FactionCultureType|SettlementName|CultureType|FactionReligion|Religion)\s+(\w+)', x))
                print(kind, n, k, 'triggers', len(mine), 'refs', sorted(fac)[:8])
                break

"""Stage EBII terrain, vegetation, weather, water and lighting for DLVA (Ian approved bringing EBII assets in, 12-09).
Adapts EB's climate meanings to DLVA's: EB uses 'alpine' for beech forest and 'tropical' for floodland desert, DLVA uses
them for high mountains and jungle. usage: build_stage20_ebii.py"""
import os, shutil, json, hashlib, re
SRC = 'C:/Users/ian_c/Documents/DLVA/Sources/ebii/data'
LIVE = 'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data'
OUT = 'C:/Users/ian_c/Documents/DLVA/work/claude-harmonize-20261202/stage20'
D = OUT + '/data'
if os.path.exists(D): shutil.rmtree(D)
DIRS = ['terrain', 'vegetation', 'new_vegetation', 'globallighting', 'eb2_water']
FILES = ['weather_db.xml', 'descr_water.txt', 'descr_water_effects.txt', 'descr_water_types.txt', 'descr_water_interaction_effects.txt',
         'descr_battle_map_lighting_and_fog_control.txt', 'descr_aerial_map_ground_types.txt']
for d in DIRS: shutil.copytree(SRC + '/' + d, D + '/' + d)
for f in FILES: shutil.copy2(SRC + '/' + f, D + '/' + f)
# --- weather: DLVA tropical = humid jungle (EB's is floodland desert with arid patterns)
w = open(D + '/weather_db.xml', encoding='utf-8').read()
TROP_S = '''<climate id="tropical"> <!-- DLVA: jungle and rainforest (EB used this slot for floodland desert) -->
               <patterns>
                  <pattern id="clear" chance="0.35"></pattern>
                  <pattern id="cloudy" chance="0.3"></pattern>
                  <pattern id="rain" chance="0.25"></pattern>
                  <pattern id="storm" chance="0.12"></pattern>
                  <pattern id="light fog" chance="0.04"></pattern>
                  <pattern id="heavy fog" chance="0.02"></pattern>
               </patterns>
            </climate>'''
w, n1 = re.subn(r'<climate id="tropical"> <!-- = floodland_desert -->\s*<patterns>.*?</patterns>\s*</climate>', TROP_S, w, count=1, flags=re.S)
w, n2 = re.subn(r'<climate id="tropical" parent="mediterranean"></climate>\s*<!-- = floodland_desert -->\s*<patterns>.*?</patterns>', TROP_S, w, count=1, flags=re.S)
assert n1 == 1 and n2 == 1, (n1, n2)
open(D + '/weather_db.xml', 'w', encoding='utf-8').write(w)
# --- aerial textures: DLVA alpine = high mountains (use EB highland set, snowier); DLVA tropical = jungle (EB tropical textures)
a = open(D + '/descr_aerial_map_ground_types.txt', encoding='latin-1').read()
def block(name): return re.search(r'(?ms)^climate ' + name + r'\b[^\n]*\n\{.*?^\}', a).group(0)
hi = block('highland')
alp = hi.replace('climate highland', 'climate alpine\t;; DLVA: high mountains (EB highland textures; EB used this slot for beech forest)', 1)
alp = re.sub(r'(?m)^(\tforest_(dense|sparse)\s+\S+\s+)snow_thin\.tga', r'\1snow_thick.tga', alp)
trop = '''climate tropical\t;; DLVA: jungle and rainforest, from EB's tropical textures (EB used this slot for floodland desert)
{
	cultivated_low			common_Tropical_CulHigh.tga	common_Tropical_FerHigh_winter.tga
	cultivated_medium		common_Tropical_CulHigh.tga	common_Tropical_FerHigh_winter.tga
	cultivated_high			common_Tropical_CulHigh.tga	common_Tropical_FerHigh_winter.tga
	fertility_low			common_Tropical_FerHigh.tga	common_Tropical_FerHigh_winter.tga
	fertility_medium		common_Tropical_FerHigh.tga	common_Tropical_FerHigh_winter.tga
	fertility_high			common_Tropical_FerHigh.tga	common_Tropical_FerHigh_winter.tga
	forest_dense			common_Tropical_FerHigh.tga	common_Tropical_FerHigh_winter.tga
	forest_sparse			common_Tropical_FerHigh.tga	common_Tropical_FerHigh_winter.tga
	hills				texture1_hilly_D.tga
	mountains_high			texture1_hilly_d.tga		snow_mountain.tga
	mountains_low			texture1_hilly_D.tga
	swamp				unique_Tropical_Swamp.tga	unique_Tropical_Swamp_winter.tga
	beach				beach.tga
	scorched			scorched.tga
	impassable_land			impassable_land.tga
	impassable_sea			impassable_sea.tga
}'''
a = a.replace(block('alpine'), alp).replace(block('tropical'), trop)
open(D + '/descr_aerial_map_ground_types.txt', 'w', encoding='latin-1').write(a)
# --- texture names in the aerial file must exist (loose) or be vanilla pack names EB itself relies on
gt = {f.lower() for f in os.listdir(D + '/terrain/aerial_map/ground_types')}
VANILLA_OK = {'impassable_land.tga', 'impassable_sea.tga', 'temperate_grassland_farm.tga', 'west_farm.tga'}
miss = sorted({t.lower() for t in re.findall(r'\b[\w\-]+\.tga\b', re.sub(r';[^\n]*', '', a))} - gt - VANILLA_OK)
assert not miss, miss
# --- climates the live descr_climates uses for strat trees must exist after install
live_trees = set(re.findall(r'(\w+\.cas)', open(LIVE + '/descr_climates.txt', encoding='latin-1').read()))
have = {f.lower() for f in os.listdir(D + '/terrain/aerial_map/tree_models')} | {f.lower() for f in os.listdir(LIVE + '/terrain/aerial_map/tree_models')}
assert not {t for t in live_trees if t.lower() not in have}, live_trees
# --- BASE.json
base, stage = {}, {}
for root, _, fs in os.walk(D):
    for f in fs:
        p = os.path.join(root, f); rel = '/' + os.path.relpath(p, D).replace(os.sep, '/')
        lp = LIVE + rel
        base[rel] = hashlib.sha256(open(lp, 'rb').read()).hexdigest() if os.path.exists(lp) else None
        stage[rel] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
json.dump({'base': base, 'stage': stage}, open(OUT + '/BASE.json', 'w'), indent=1)
over = sorted(r for r, h in base.items() if h)
print('files', len(stage), 'new', len(stage) - len(over), 'replace live', len(over))
for r in over: print('  replaces', r)

# Adds modeldb texture/attachment entries for EDU unit/owner pairs that lack them (copies a culture-neighbour's entry).
# usage: fix_textures.py <modeldb in> <gaps.tsv> <modeldb out>
import sys,re
sys.path.insert(0,__file__.rsplit('/',1)[0]); from modeldb import add_faction,find_model,tex_sections
DON={'cilicia':['byzantine_empire','jerusalem','georgia'],'hejaz':['ayyubids','egypt','abbasids','moors'],
 'serbia':['byzantine_empire','bulgaria'],'teutonic_order':['holy_roman_empire','denmark'],'holy_roman_empire':['teutonic_order','denmark'],
 'norway':['denmark','scotland','sweden'],'slave':['byzantine_empire','kyiv','novgorod','denmark','mongols','aztecs','tlaxcalans','teutonic_order']}
EE=['kyiv','novgorod','russia','vladimir','moscow']
t=open(sys.argv[1],encoding='latin-1',newline='').read(); log=[]
for line in open(sys.argv[2]):
    u,model,f,_=line.rstrip('\n').split('\t')
    donors=DON.get(f,EE)
    t,r=add_faction(t,model,f,donors); log.append((u,model,f,r))
open(sys.argv[3],'w',encoding='latin-1',newline='').write(t)
for l in log: print('\t'.join(l))

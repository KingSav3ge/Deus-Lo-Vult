# Batch-3 local names. usage: gen_names_b3.py <live dlva_local_names.nut>  -> newnames.json
# Donor names by dictionary, then per-faction rules. Names marked (inv.) in comments are invented descriptive forms.
import sys,re,json,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from picks_b3 import PICKS,SPEC,OWN
nut=open(sys.argv[1],encoding='utf-8').read()
LN={m.group(1):dict(re.findall(r'"([^"]+)": "([^"]*)"',m.group(2))) for m in re.finditer(r'^    "(\w+)": \{(.*?)\},?$',nut,re.M)}
def split(v): return (v[:v.rindex(' (')],v[v.rindex('(')+1:-1]) if v.endswith(')') and ' (' in v else (v,v)
EXPL={  # dictionary -> local part (common name kept from donor)
 'estonians':{'EE_Peasants':'Talupojad','Baltic_Hunters':'Metsavahid','Baltic_Spearmen':'Odamehed','Baltic_Raiders':'Malevlased',
   'Woodsmen':'Metsamehed','Lit_Bodyguard':'Vanema Malev','Lithuanian_Cavalry':'Ratsamehed','Lithuanian_Axemen':'Kirvemehed',
   'Lithuanian_Archers':'Vibumehed','Lithuanian_Skirmishers':'Odaviskajad','EE_Peasant_Archers':'Kula Vibumehed',
   'EE_Town_Militia':'Linnuse Malev','EE_Spear_Militia':'Linnuse Odamehed','EE_Crossbow_Militia':'Linnuse Ammumehed','cog':'Laev'},
 'semigallians':{'EE_Peasants':'Zemnieki','Baltic_Hunters':'Mezsargi','Baltic_Spearmen':'Skepnieki','Woodsmen':'Meza Laudis',
   'Lit_Bodyguard':'Kunigaisa Druzina','Lithuanian_Cavalry':'Jatnieki','Lithuanian_Axemen':'Cirvjnieki','Baltic_Raiders':'Sirotaji',
   'Lithuanian_Archers':'Loku Saveji','EE_Town_Militia':'Pils Sargi','EE_Spear_Militia':'Pils Skepnieki','cog':'Kugis'},
 'prussians':{'Lithuanian_Cavalry':'Witings','Lit_Bodyguard':"Rikijs' Retinue",'Baltic_Hunters':'Sambian Forest Wardens','Woodsmen':'Galindian Woodsmen'},
 'manden':{'Sudanese_Javelinmen':'Mande Uplanders','Arab_Cavalry':'Mande Horsemen'},
}
ADJ={'prussians':'Prussian','perm':'Permian','mordvins':'Mordvin'}
SUB={'duklja':{'Gradska Straza':'Kotorska Straza','Gradska Konjica':'Kotorska Konjica','Gradski Samostrelci':'Kotorski Samostrelci',
               'Vladareva Garda':'Knezeva Druzina'},
 'damot':{'Soninke':'Damot','Zagwe':'Damot','Agaw':'Damot','Lasta':'Damot','Roha':'Damot','Habesha':'Damot'},
 'shewa':{'Zagwe Royal Retinue':"Sultan's Retinue","Zagwe King's Guard":"Sultan's Guard",'Zagwe':'Shewan','Koumbi':'Hadiya','Agaw':'Hadiya','Lasta':'Shewan','Roha':'Hadiya','Habesha':'Shewan'},
 'manden':{'Soninke':'Mande','Wagadu':'Manden','Koumbi':'Niani',"Kaya Maghan's":"Faama's"},
 'djenne':{'Soninke':'Marka','Wagadu':'Djenne','Koumbi':'Djenne',"Kaya Maghan's":"Djenne Lord's"}}
NEW={};miss={}
for f,(d,units) in PICKS.items():
    base=SPEC[f][1];m={}
    for u in units:
        dic=OWN[u][2];v=next((LN[x][dic] for x in [base]+d+['ghana','makuria','hejaz'] if dic in LN.get(x,{})),None)
        if not v: miss.setdefault(f,[]).append(u);continue
        loc,com=split(v)
        if dic in EXPL.get(f,{}): loc=EXPL[f][dic]
        elif f in ADJ and dic=='Dismounted_Lithuanian_Cavalry': loc=ADJ[f]+' Foot Archers'
        elif f in ADJ: loc=ADJ[f]+' '+re.sub(r'^(Lithuanian|Lithuania|Baltic) ','',com)
        else:
            for a,b in SUB.get(f,{}).items(): loc=loc.replace(a,b)
        m[dic]='%s (%s)'%(loc,com) if loc!=com else loc
    NEW[f]=m
print('no name:',miss)
json.dump(NEW,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'newnames.json'),'w'),indent=1,ensure_ascii=False)

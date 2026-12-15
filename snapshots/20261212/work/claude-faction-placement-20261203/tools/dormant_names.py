# Founding-general names (Mod Features' spec) + a period name pool for each dormant breakaway slot. usage: dormant_names.py DESCR_NAMES (in place)
import re,sys
p=sys.argv[1]; n=open(p,encoding='latin-1',newline='').read(); nnl='\r\n' if '\r\n' in n else '\n'
def pool_add(fac,sec,names):
    global n
    m=re.search(r'^faction:\s*'+fac+r'\s*$',n,re.M); assert m,fac
    e=re.search(r'^faction:',n[m.end():],re.M); end=m.end()+(e.start() if e else len(n)-m.end())
    body=n[m.end():end]; s=re.search(r'^\s*'+sec+r'\s*$',body,re.M); assert s,(fac,sec)
    have={x.strip() for x in body.split(nnl)}
    add=''.join('\t\t%s%s'%(x,nnl) for x in names if x not in have)
    if add: q=m.end()+s.end()+len(nnl); n=n[:q]+add+n[q:]
P={
 'usa':(['George','John','Thomas','Nathanael','Henry','Daniel','Benjamin','Horatio','Anthony','Israel'],['Washington','Adams','Jefferson','Greene','Knox','Morgan','Lincoln','Gates','Wayne','Putnam'],['Martha','Abigail','Dolley','Mary','Elizabeth']),
 'haiti':(['Toussaint','Jean-Jacques','Henri','Alexandre','Andre','Jean-Pierre','Francois','Louis'],['Louverture','Dessalines','Christophe','Petion','Rigaud','Boyer','Capois','Clervaux'],['Suzanne','Marie-Claire','Marie-Louise','Catherine','Sanite']),
 'mexico':(['Miguel','Jose','Agustin','Vicente','Ignacio','Juan','Guadalupe','Nicolas','Mariano','Manuel'],['Hidalgo','Morelos','Iturbide','Guerrero','Allende','Aldama','Victoria','Bravo','Matamoros','Abasolo'],['Josefa','Leona','Maria','Gertrudis','Ana']),
 'central_america':(['Francisco','Jose','Manuel','Pedro','Mariano','Juan','Gerardo','Dionisio'],['Morazan','Arce','del Valle','Molina','Delgado','Barrundia','Barrios','Herrera'],['Maria','Josefa','Dolores','Teresa']),
 'gran_colombia':(['Simon','Francisco','Antonio','Jose','Rafael','Manuel','Santiago','Pedro','Juan','Carlos'],['Bolivar','de Paula Santander','Sucre','Paez','Urdaneta','Marino','Arismendi','Narino','Cordova','Soublette'],['Manuela','Policarpa','Luisa','Josefa','Antonia']),
 'brazil':(['Pedro','Jose','Joaquim','Luis','Manuel','Francisco','Antonio','Joao'],['de Braganca','Bonifacio','de Lima e Silva','Ledo','Clemente Pereira','de Andrada','Cochrane','Barbacena'],['Leopoldina','Maria','Januaria','Paula','Francisca']),
 'new_spain':(['Antonio','Luis','Martin','Gaston','Juan','Diego','Francisco','Bernardo','Felix','Jose'],['de Mendoza','de Velasco','Enriquez','de Peralta','de Acuna','de Galvez','de Bucareli','Calleja','de Iturrigaray','de Revillagigedo'],['Maria','Catalina','Isabel','Ana','Juana']),
 'peru':(['Francisco','Diego','Hernando','Gonzalo','Pedro','Blasco','Andres','Juan','Manuel','Jose'],['Pizarro','de Almagro','de Soto','de Valdivia','Nunez Vela','de la Gasca','de Toledo','de Amat','de Abascal','de la Serna'],['Ines','Francisca','Maria','Isabel','Beatriz']),
 'north_america_colony':(['John','William','Thomas','Roger','Edward','Richard','Myles','Increase','Cotton','Samuel'],['Winthrop','Bradford','Dudley','Endecott','Standish','Williams','Mather','Calvert','Penn','Oglethorpe'],['Anne','Margaret','Priscilla','Mary','Elizabeth']),
 'west_indies_colony':(['Diego','Nicolas','Juan','Bartolome','Francisco','Rodrigo','Alonso','Pedro'],['Colon','de Ovando','Ponce de Leon','de las Casas','de Garay','de Bastidas','de Ojeda','Velazquez'],['Maria','Isabel','Juana','Leonor']),
 'new_granada':(['Gonzalo','Sebastian','Pedro','Hernan','Nicolas','Luis','Antonio','Juan'],['Jimenez','de Belalcazar','de Heredia','Perez','de Federman','de Lugo','de Quesada','de Borja'],['Ines','Maria','Catalina','Francisca']),
 'brazil_colony':(['Tome','Duarte','Mem','Martim','Estacio','Jeronimo','Salvador','Manuel'],['de Sousa','da Costa','de Sa','Afonso de Sousa','Coelho','de Albuquerque','Correia','da Nobrega'],['Catarina','Brites','Maria','Isabel']),
}
for f,(c,s,w) in P.items(): pool_add(f,'characters',c); pool_add(f,'surnames',s); pool_add(f,'women',w)
open(p,'w',encoding='latin-1',newline='').write(n); print('pools updated',len(P))

"""Provincial great offices (after EBII's Strategeia/RectorProvinciae, rebuilt as DLVA's own): province -> key city
display names (first one found on the live map wins). Matched on DISPLAY names: internal settlement ids are reused."""
P = [
 # British Isles
 ('Northumbria', ['York']), ('Wessex', ['Winchester']), ('Mercia', ['Lincoln', 'Chester']), ('Leinster', ['Dublin']), ('Munster', ['Cashel', 'Cork']), ('Lothian', ['Edinburgh', 'Perth']),
 # France
 ('Normandy', ['Rouen']), ('Aquitaine', ['Bordeaux', 'Poitiers']), ('Toulouse', ['Toulouse']), ('Brittany', ['Rennes', 'Nantes']), ('Burgundy', ['Dijon']), ('Champagne', ['Troyes', 'Reims']),
 ('Flanders', ['Bruges', 'Ghent']), ('Provence', ['Marseille', 'Aix']), ('Anjou', ['Angers']), ('Lyonnais', ['Lyon']),
 # Empire
 ('Saxony', ['Brunswick', 'Magdeburg', 'Goslar']), ('Bavaria', ['Regensburg', 'Munich']), ('Swabia', ['Ulm', 'Augsburg', 'Constance']), ('Franconia', ['Würzburg', 'Nuremberg', 'Bamberg']),
 ('Lotharingia', ['Metz', 'Nancy']), ('Lower Lorraine', ['Aachen', 'Liege']), ('Austria', ['Vienna', 'Linz']), ('Styria', ['Graz']), ('Rhineland', ['Mainz', 'Cologne']), ('Westphalia', ['Münster', 'Soest']),
 ('Brandenburg', ['Brandenburg an der Havel', 'Brandenburg']), ('Meissen', ['Meissen', 'Dresden']), ('Holstein', ['Hamburg', 'Kiel']), ('Moravia', ['Olomouc', 'Brno']), ('Silesia', ['Wroclaw', 'Breslau']),
 # Italy
 ('Lombardy', ['Milan']), ('Tuscany', ['Florence']), ('Apulia', ['Bari']), ('Calabria', ['Reggio', 'Cosenza']), ('Sicily', ['Palermo']), ('Campania', ['Naples', 'Salerno']), ('Romagna', ['Ravenna', 'Bologna']), ('Sardinia', ['Cagliari']), ('Friuli', ['Aquileia', 'Udine']),
 # Iberia
 ('Andalusia', ['Seville', 'Cordoba']), ('Granada', ['Granada']), ('Valencia', ['Valencia']), ('Murcia', ['Murcia']), ('Galicia', ['Santiago', 'Santiago de Compostela']), ('Extremadura', ['Badajoz']), ('Catalonia', ['Barcelona']), ('New Castile', ['Toledo']),
 # North and east
 ('Scania', ['Lund']), ('Zealand', ['Roskilde']), ('Uppland', ['Uppsala']), ('Gotaland', ['Skara', 'Linkoping']), ('Lesser Poland', ['Krakow', 'Kraków']), ('Greater Poland', ['Poznan', 'Gniezno']), ('Masovia', ['Plock', 'Płock']), ('Pomerania', ['Szczecin', 'Stettin', 'Kolobrzeg']),
 ('Transylvania', ['Alba Iulia', 'Gyulafehervar']), ('Slavonia', ['Zagreb']), ('Dalmatia', ['Split', 'Zadar']), ('Upper Hungary', ['Kassa', 'Kosice']),
 ('Kiev', ['Kiev']), ('Chernigov', ['Chernigov']), ('Galicia-Volhynia', ['Halych', 'Volodymyr']), ('Vladimir-Suzdal', ['Vladimir', 'Suzdal']), ('Smolensk', ['Smolensk']), ('Polotsk', ['Polotsk']), ('Ryazan', ['Ryazan']), ('Novgorod', ['Novgorod']), ('Pskov', ['Pskov']),
 # Byzantium and the Balkans
 ('Thrace', ['Adrianople', 'Edirne']), ('Macedonia', ['Thessalonica']), ('Hellas', ['Athens', 'Thebes']), ('Peloponnese', ['Corinth']), ('Crete', ['Candia']), ('Paphlagonia', ['Kastamonu', 'Sinope']), ('Thrakesion', ['Izmir', 'Smyrna']),
 ('Opsikion', ['Iznik', 'Nicaea']), ('Chaldia', ['Trebizond']), ('Cyprus', ['Nicosia', 'Limassol', 'Kyrenia']), ('Bulgaria', ['Tarnovo']), ('Raska', ['Ras']), ('Bosnia', ['Vrhbosna', 'Bobovac']), ('Epirus', ['Arta', 'Ioannina']), ('Albania', ['Durazzo', 'Dyrrachium']),
 # Anatolia and the Caucasus
 ('Cappadocia', ['Kayseri']), ('Sebasteia', ['Sivas']), ('Melitene', ['Malatya']), ('Armenia', ['Ani']), ('Kartli', ['Tbilisi']), ('Shirvan', ['Shemakha', 'Derbent']), ('Lycaonia', ['Konya']),
 # Levant and Mesopotamia
 ('Syria', ['Damascus']), ('Aleppo', ['Aleppo']), ('Antioch', ['Antioch']), ('Edessa', ['Edessa']), ('Tripoli', ['Tripoli']), ('Jazira', ['Mosul']), ('Iraq', ['Baghdad']), ('Basra', ['Basra']), ('Galilee', ['Acre']), ('Oultrejordain', ['Kerak', 'Karak']), ('Diyar Bakr', ['Amida', 'Diyarbakir']),
 # Egypt, Arabia, Africa
 ('Lower Egypt', ['Alexandria', 'Damietta']), ('Upper Egypt', ['Luxor', 'Qus', 'Aswan']), ('Hejaz', ['Mecca', 'Medina']), ('Yemen', ['Sanaa', 'Zabid', 'Aden']), ('Bahrain', ['Hajar', 'Bahrain']), ('Oman', ['Sohar', 'Muscat']),
 ('Ifriqiya', ['Tunis', 'Kairouan']), ('Tripolitania', ['Tripoli of the West', 'Tarabulus']), ('Fez', ['Fez']), ('Marrakesh', ['Marrakesh']), ('Tlemcen', ['Tlemcen']), ('Tafilalt', ['Sijilmasa']),
 ('Nubia', ['Dongola']), ('Tigray', ['Axum', 'Aksum']), ('Kanem', ['Njimi']), ('Songhai', ['Gao']),
 # Persia and beyond
 ('Azerbaijan', ['Tabriz']), ('Jibal', ['Hamadan', 'Isfahan']), ('Fars', ['Shiraz']), ('Kerman', ['Kerman']), ('Khorasan', ['Nishapur', 'Merv']), ('Herat', ['Herat']), ('Khwarazm', ['Gurganj', 'Kath', 'Urgench']), ('Transoxiana', ['Samarkand', 'Bukhara']), ('Tokharistan', ['Balkh']), ('Hormuz', ['Hormuz']),
]
WORD = {'latin': 'Duke', 'nordic': 'Jarl', 'central': 'Voivode', 'south_slav': 'Knez', 'rus': 'Knyaz', 'greek': 'Strategos', 'caucasus': 'Eristavi',
        'armenian': 'Ishkhan', 'nubian': 'Eparch', 'ethiopian': 'Ras', 'muslim': 'Wali', 'maghreb': 'Wali', 'turkic': 'Atabeg', 'steppe': 'Noyan',
        'baltic': 'Kunigas', 'sahel': 'Farba', 'african': 'Lord', 'mexica': 'Tlatoani', 'maya': 'Halach Uinic', 'andes': 'Apu', 'cacique': 'Cacique',
        'native': 'Sachem', 'mound': 'Great Sun'}

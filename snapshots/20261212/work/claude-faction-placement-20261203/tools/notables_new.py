"""1180 lords who had no character yet: (faction, first, surname, age, seat display name, why, cleric).
Ages marked ~ in NOTES are estimates (birth year unrecorded)."""
NEW = [
 # England / Angevin lands
 ('england', 'Hugh', 'de_Kevelioc', 33, 'Chester', 'Earl of Chester', 0),
 ('england', 'William', 'de_Mandeville', 40, 'Colchester', 'Earl of Essex, Count of Aumale', 0),
 ('england', 'William', 'Fitz_Robert', 64, 'Gloucester', 'Earl of Gloucester', 0),
 ('england', 'Roger', 'Bigod', 36, 'Norwich', 'Lord of Framlingham, heir to the earldom of Norfolk', 0),
 ('england', 'Hugh', 'de_Lacy', 45, 'Dublin', 'Lord of Meath, royal governor at Dublin 1177-81', 0),
 ('england', 'John', 'de_Courcy', 30, 'Carrickfergus', 'Conqueror of Ulster (1177)', 0),
 ('england', 'Hugh', 'du_Puiset', 55, 'Durham', 'Prince-bishop of Durham, Earl of Northumberland', 1),
 ('england', 'Aimar', 'of_Limoges', 45, 'Limoges', 'Viscount of Limoges', 0),
 ('england', 'William', 'Fitz_Ralph', 45, 'Rouen', 'Seneschal of Normandy from 1178', 0),
 # France
 ('france', 'Thibaut', 'of_Blois', 50, 'Chartres', 'Count of Blois and Chartres, seneschal of France', 0),
 ('france', 'Guillaume', 'of_Auvergne', 60, 'Clermont', 'Count of Auvergne', 0),
 ('france', 'Girard', 'of_Vienne', 38, 'Macon', 'Count of Macon and Vienne', 0),
 ('france', 'Guillaume', 'of_Champagne', 45, 'Reims', 'Archbishop-duke of Reims, uncle of Philip II', 1),
 # Holy Roman Empire
 ('holy_roman_empire', 'Philipp', 'von_Heinsberg', 50, 'Cologne', 'Archbishop of Cologne, Duke of Westphalia from 1180', 1),
 ('holy_roman_empire', 'Christian', 'von_Buch', 50, 'Mainz', 'Archbishop of Mainz, imperial chancellor and general', 1),
 ('holy_roman_empire', 'Ludwig', 'von_Thuringen', 29, 'Erfurt', 'Landgrave of Thuringia, Count Palatine of Saxony 1180', 0),
 ('holy_roman_empire', 'Otto', 'von_Meissen', 55, 'Meissen', 'Margrave of Meissen', 0),
 ('holy_roman_empire', 'Adolf', 'von_Schauenburg', 20, 'Segeberg', 'Count of Holstein', 0),
 ('holy_roman_empire', 'Simon', 'von_Lothringen', 40, 'Metz', 'Duke of Upper Lorraine', 0),
 ('holy_roman_empire', 'Heinrich', 'Borwin', 30, 'Rostock', 'Lord of Mecklenburg', 0),
 ('holy_roman_empire', 'Berthold', 'von_Zahringen', 55, 'Zurich', 'Duke of Zahringen, Rector of Burgundy, Vogt of Zurich', 0),
 ('holy_roman_empire', 'Floris', 'van_Holland', 39, 'Leiden', 'Count of Holland', 0),
 # Iberia, Italy
 ('castile', 'Martin', 'Perez_de_Siones', 45, 'Calatrava', 'Master of the Order of Calatrava', 0),
 ('sicily', 'Ruggero', 'of_Andria', 45, 'Bari', 'Count of Andria, master justiciar of Apulia', 0),
 # East
 ('byzantine_empire', 'Andronikos', 'Komnenos', 62, 'Sinope', "Manuel's cousin, exiled lord at Oinaion on the Pontic coast", 0),
 ('byzantine_empire', 'Ioannis', 'Vatatzes', 48, 'Philadelphia', 'Megas domestikos, doux of the Thrakesion', 0),
 ('poland', 'Boleslaw', 'the_Tall', 53, 'Wroclaw', 'Duke of Silesia', 0),
 ('poland', 'Leszek', 'of_Masovia', 18, 'Plock', 'Duke of Masovia', 0),
 ('poland', 'Sambor', 'of_Pomerelia', 30, 'Gdansk', 'Duke of Pomerelia', 0),
 ('norway', 'Harald', 'Maddadsson', 46, 'Kirkwall', 'Earl of Orkney and Caithness', 0),
 ('norway', 'Godred', 'Olafsson', 60, 'Rushen', 'King of Mann and the Isles', 0),
 ('scotland', 'Ragnall', 'mac_Somairle', 32, 'Dunadd', 'Lord of Argyll and Kintyre', 0),
 ('ryazan', 'Vladimir', 'Yurevich', 40, 'Murom', 'Prince of Murom', 0),
 # Levant, Islam, Caucasus
 ('jerusalem', 'Renaud', 'of_Sidon', 50, 'Sidon', 'Lord of Sidon', 0),
 ('ayyubids', 'Muhammad', 'ibn_Shirkuh', 40, 'Homs', 'Lord of Homs', 0),
 ('ayyubids', 'Hattan', 'ibn_Munqidh', 45, 'Zabid', "Saladin's governor of Zabid", 0),
 ('ayyubids', 'Uthman', 'az-Zanjili', 45, 'Aden', "Saladin's governor of Aden", 0),
 ('zengids_mosul', 'Gokbori', 'Muzaffar_ad-Din', 26, 'Edessa', 'Lord of Harran and Edessa', 0),
 ('georgia', 'Sargis', 'Mkhargrdzeli', 55, 'Ani', 'Governor of Ani', 0),
]
# existing characters newly seated: name -> seat display
EXTRA_SEATS = {('serbia', 'Miroslav Zavidovic'): ('Blagaj', 'Prince of Hum'),
               ('persians', 'Uthman Qizil_Arslan'): ('Tabriz', 'Atabeg of Azerbaijan for his brother'),
               ('cumans', 'Gzak Burnovich'): ('Sugrov', 'Khan of the Donets Cumans'),
               ('cumans', 'Kobyak Karlievich'): ('Oleshye', 'Khan of the Dnieper (Lukomorye) Cumans')}
DROP_SEATS = {'Robert of_Dreux'}   # Chartres belongs to Thibaut of Blois; Robert keeps his place, no title
ESTIMATED_AGE = {'Fitz_Ralph', 'Perez_de_Siones', 'of_Andria', 'ibn_Shirkuh', 'ibn_Munqidh', 'az-Zanjili',
                 'Mkhargrdzeli', 'Yurevich', 'Olafsson', 'of_Limoges', 'de_Lacy', 'of_Sidon'}
# office-holders with no seat: start beside the capital, no settlement title
NOSEAT = [
 ('england', 'Humphrey', 'de_Bohun', 36, None, 'Constable of England (d. 1181)', 0),
 ('england', 'John', 'Marshal', 35, None, 'Marshal of England, elder brother of William', 0),
 ('france', 'Raoul', 'of_Clermont', 45, None, 'Constable of France (1174-91)', 0),
 ('jerusalem', 'Amalric', 'of_Lusignan', 35, None, 'Constable of Jerusalem from c. 1181', 0),
 ('jerusalem', 'Gerard', 'of_Ridefort', 40, None, 'Marshal of Jerusalem', 0),
 ('poland', 'Mikolaj', 'of_Krakow', 50, None, 'Voivode (palatine) of Krakow', 0),
]
ESTIMATED_AGE |= {'de_Bohun', 'Marshal', 'of_Clermont', 'of_Ridefort', 'of_Krakow'}
OFFICE_CSV = r'C:/Users/ian_c/Documents/DLVA/work/claude-titles-20261207/stage-offices/OFFICE-NAMES.csv'
# one holder per office per faction; generals only (no ruler/heir); no admirals: the campaign has no admiral characters
OFFICES = {
 ('england', 'Humphrey de_Bohun'): 'commander', ('england', 'John Marshal'): 'marshal',
 ('france', 'Raoul of_Clermont'): 'commander',
 ('holy_roman_empire', 'Christian von_Buch'): 'commander',
 ('sicily', 'Ruggero of_Andria'): 'commander',
 ('byzantine_empire', 'Ioannis Vatatzes'): 'commander',
 ('jerusalem', 'Amalric of_Lusignan'): 'commander', ('jerusalem', 'Gerard of_Ridefort'): 'marshal',
 ('ayyubids', 'Taqi_ad-Din'): 'commander',
 ('denmark', 'Esbern Snare'): 'commander',
 ('sweden', 'Birger Brosa'): 'commander',
 ('poland', 'Mikolaj of_Krakow'): 'commander',
 ('castile', 'Diego Lopez_de_Haro'): 'commander',
 ('cumans', 'Gzak Burnovich'): 'commander',
}
